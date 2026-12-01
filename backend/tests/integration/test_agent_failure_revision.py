"""015.A.1 provider restrictions and generation races, entirely controlled."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta
from threading import Event

import pytest
from agent_fixtures import assembly
from sqlalchemy import select

from app.agent.boundary import PersistentTestSimulation
from app.agent.errors import AgentError
from app.agent.failures import handle_failure
from app.agent.monitor import Monitor
from app.agent.orchestrator import Orchestrator
from app.db.agent import AgentControl, AgentEvidence
from app.db.models import RunRow
from app.db.session import transaction
from app.market.errors import Failure, MarketError


@pytest.fixture
def setup():
    fixture = assembly()
    try:
        yield fixture
    finally:
        fixture.boundary.close()


def fail(error):
    def unavailable():
        raise error

    return unavailable


@pytest.mark.parametrize("stage", ["quote", "rules"])
@pytest.mark.parametrize(
    "category,retry",
    [(Failure.BANNED, None), (Failure.RATE_LIMIT, 120), (Failure.RATE_LIMIT, None)],
)
def test_monitor_provider_failure_blocks_all_acquisition(setup, stage, category, retry):
    assert setup.agent.cycle()["status"] == "EXECUTED"
    setattr(setup.market, stage, fail(MarketError(category, retry_after=retry)))
    result = Monitor(setup.agent).tick()
    assert result == {"status": "FAILED", "reason": "MARKET_RATE_LIMITED"}
    state = setup.agent.controls.read()
    assert state["state"]["status"] == "PAUSED"
    assert state["cooldown"]["review_required"] == (retry is None)
    if retry is not None:
        until = datetime.fromisoformat(state["cooldown"]["until"])
        assert until == setup.clock.at + timedelta(seconds=retry)

    def forbidden():
        pytest.fail("provider restriction must precede every acquisition")

    setup.market.acquire = setup.market.quote = setup.market.rules = forbidden
    assert Monitor(setup.agent).tick()["status"] == "REJECTED"
    assert setup.agent.cycle()["status"] == "CANCELLED"
    with pytest.raises(AgentError):
        setup.agent.controls.change("RUNNING")
    assert setup.llm.calls == setup.forecast.calls == 1
    assert setup.agent.broker.inspect(setup.identity)["position_id"] is not None


@pytest.mark.parametrize(
    "category,retry", [(Failure.BANNED, None), (Failure.RATE_LIMIT, 120)]
)
def test_cycle_restriction_blocks_monitor_and_survives_reopen(setup, category, retry):
    assert setup.agent.cycle()["status"] == "EXECUTED"
    setup.market.quote = fail(MarketError(category, retry_after=retry))
    # Reuse current generation through the same common handler as acquisition.
    generation = setup.agent.controls.read()["generation"]
    result = handle_failure(
        setup.agent.controls,
        MarketError(category, retry_after=retry),
        generation,
        source="CYCLE",
    )
    assert result["reason"] == "MARKET_RATE_LIMITED"
    expected = setup.agent.controls.read()["cooldown"]
    setup.boundary.close()
    boundary = PersistentTestSimulation.reopen(setup.boundary.simulation_id)
    try:
        recovered = Orchestrator(boundary, setup.identity, setup.agent.dependencies)
        assert recovered.startup()["ok"]
        assert recovered.controls.read()["state"]["status"] == "STOPPED"
        assert recovered.controls.read()["cooldown"] == expected
        with pytest.raises(AgentError):
            recovered.controls.change("RUNNING")
        if retry:
            setup.clock.advance(retry)
            recovered.controls.change("RUNNING")
        else:
            setup.clock.advance(86400)
            with pytest.raises(AgentError):
                recovered.controls.change("RUNNING")
    finally:
        boundary.close()


def test_cooldowns_compose_as_utc_instants_without_shortening(setup):
    controls = setup.agent.controls
    controls.market_failure(MarketError(Failure.RATE_LIMIT, retry_after=300))
    until = setup.clock.at + timedelta(seconds=300)
    # Equivalent instant with offset whose string sorts differently from UTC.
    from datetime import timezone

    with transaction(setup.agent.broker.engine) as session:
        row = session.get(AgentControl, setup.identity.portfolio_id)
        row.cooldown = {
            "review_required": False,
            "until": until.astimezone(timezone(timedelta(hours=-6))).isoformat(),
        }
    controls.market_failure(MarketError(Failure.RATE_LIMIT, retry_after=10))
    assert datetime.fromisoformat(controls.read()["cooldown"]["until"]) == until
    controls.change("PAUSED")
    with pytest.raises(AgentError, match="MARKET_COOLDOWN"):
        controls.change("RUNNING")
    controls.market_failure(MarketError(Failure.BANNED))
    controls.market_failure(MarketError(Failure.RATE_LIMIT, retry_after=1))
    controls.market_failure(MarketError(Failure.CONNECTIVITY))
    assert controls.read()["cooldown"]["review_required"] is True
    assert datetime.fromisoformat(controls.read()["cooldown"]["until"]) == until


@pytest.mark.parametrize(
    "category,classification",
    [
        (Failure.CONNECTIVITY, "EXTERNAL_FAILURE"),
        (Failure.STALE, "STALE_DATA"),
        (Failure.STRUCTURE, "INVALID_DATA"),
    ],
)
def test_monitor_categories_are_recorded_and_pause_current_work(
    setup, category, classification
):
    assert setup.agent.cycle()["status"] == "EXECUTED"
    setup.market.quote = fail(MarketError(category))
    result = Monitor(setup.agent).tick()
    assert result["reason"] == MarketError(category).event_code
    assert setup.agent.controls.read()["state"]["status"] == "PAUSED"
    with transaction(setup.agent.broker.engine) as session:
        records = session.scalars(
            select(AgentEvidence).where(AgentEvidence.code == result["reason"])
        ).all()
        assert records[-1].payload["category"] == classification
        assert records[-1].payload["market_or_llm_category"] == category.value


@pytest.mark.parametrize("stage", ["acquire", "quote", "rules"])
def test_every_cycle_market_call_has_shared_failure_handling(setup, stage):
    setattr(setup.market, stage, fail(MarketError(Failure.BANNED)))
    assert setup.agent.cycle()["reason"] == "MARKET_RATE_LIMITED"
    assert setup.agent.controls.read()["cooldown"]["review_required"]
    assert setup.agent.broker.inspect(setup.identity)["position_id"] is None


@pytest.mark.parametrize(
    "stop,start", [("STOPPED", False), ("STOPPED", True), ("PAUSED", True)]
)
@pytest.mark.parametrize("stage", ["llm", "acquire", "monitor"])
def test_late_failure_never_pauses_new_generation(setup, stop, start, stage):
    if stage == "monitor":
        assert setup.agent.cycle()["status"] == "EXECUTED"
    entered, release = Event(), Event()

    def old_work(*args):
        entered.set()
        assert release.wait(5)
        raise OSError("synthetic old-generation failure; never log external text")

    if stage == "llm":
        setup.llm.hook = old_work
    elif stage == "acquire":
        setup.market.acquire = old_work
    else:
        setup.market.quote = old_work
    guard = Monitor(setup.agent) if stage == "monitor" else setup.agent
    work = guard.tick if stage == "monitor" else guard.cycle
    with ThreadPoolExecutor() as pool:
        future = pool.submit(work)
        assert entered.wait(5)
        setup.agent.controls.change(stop)
        if start:
            setup.agent.controls.change("RUNNING")
        generation = setup.agent.controls.read()["generation"]
        assert guard.guard.locked()
        release.set()
        assert future.result(5)["status"] == "CANCELLED"
    state = setup.agent.controls.read()
    assert state["state"]["status"] == ("RUNNING" if start else stop)
    assert state["generation"] == generation
    with transaction(setup.agent.broker.engine) as session:
        records = session.scalars(
            select(AgentEvidence).where(AgentEvidence.generation < generation)
        ).all()
        assert any(
            row.payload.get("stale") and row.payload["category"] == "EXTERNAL_FAILURE"
            for row in records
        )
        assert all(row.status != "FAILED" for row in session.scalars(select(RunRow)))


@pytest.mark.parametrize(
    "category,retry", [(Failure.BANNED, None), (Failure.RATE_LIMIT, 120)]
)
@pytest.mark.parametrize("source", ["CYCLE", "MONITOR"])
def test_late_provider_restriction_is_not_discarded(setup, category, retry, source):
    generation = setup.agent.controls.read()["generation"]
    setup.agent.controls.change("STOPPED")
    setup.agent.controls.change("RUNNING")
    result = handle_failure(
        setup.agent.controls,
        MarketError(category, retry_after=retry),
        generation,
        source=source,
    )
    assert result["status"] == "CANCELLED"
    assert setup.agent.controls.read()["state"]["status"] == "PAUSED"
    assert setup.agent.controls.read()["cooldown"]
    with pytest.raises(AgentError):
        setup.agent.controls.change("RUNNING")


def test_auto_pause_transaction_cannot_overwrite_subsequent_stop_start(setup):
    controls = setup.agent.controls
    original = controls._transition
    entered, release, control_attempted = Event(), Event(), Event()

    def transition(session, account, portfolio, control, status, reason):
        if reason == "DEPENDENCY_FAILURE":
            entered.set()
            assert release.wait(5)
        return original(session, account, portfolio, control, status, reason)

    controls._transition = transition

    def restart():
        control_attempted.set()
        controls.change("STOPPED")
        controls.change("RUNNING")

    generation = controls.read()["generation"]
    with ThreadPoolExecutor() as pool:
        failure = pool.submit(
            handle_failure, controls, OSError(), generation, source="CYCLE"
        )
        assert entered.wait(5)
        restart_future = pool.submit(restart)
        assert control_attempted.wait(5)
        release.set()
        assert failure.result(5)["status"] == "FAILED"
        restart_future.result(5)
    assert controls.read()["state"]["status"] == "RUNNING"


def test_pause_start_discards_late_valid_response(setup):
    entered, release = Event(), Event()

    def blocked():
        entered.set()
        assert release.wait(5)

    setup.llm.hook = blocked
    with ThreadPoolExecutor() as pool:
        future = pool.submit(setup.agent.cycle)
        assert entered.wait(5)
        setup.agent.controls.change("PAUSED")
        setup.agent.controls.change("RUNNING")
        release.set()
        assert future.result(5)["status"] == "CANCELLED"
    assert setup.agent.controls.read()["state"]["status"] == "RUNNING"
    assert setup.agent.broker.inspect(setup.identity)["position_id"] is None


@pytest.mark.parametrize("inconsistent", [False, True])
def test_old_integrity_failure_requires_current_persistent_inconsistency(
    setup, inconsistent
):
    from sqlalchemy import text

    assert setup.agent.cycle()["status"] == "EXECUTED"
    generation = setup.agent.controls.read()["generation"]
    setup.agent.controls.change("STOPPED")
    setup.agent.controls.change("RUNNING")
    if inconsistent:
        with transaction(setup.agent.broker.engine) as session:
            session.execute(text("UPDATE portfolios SET cash='1'"))
    result = handle_failure(
        setup.agent.controls,
        AgentError("RECONCILIATION_FAILED"),
        generation,
        source="CYCLE",
    )
    assert result["status"] == "CANCELLED"
    current = setup.agent.controls.read()
    assert current["state"]["status"] == ("PAUSED" if inconsistent else "RUNNING")
    assert bool(current["recovery_error"]) == inconsistent


@pytest.mark.parametrize("scenario", ["banned", "rate", "history"])
def test_separate_process_preserves_restrictions_and_authenticated_history(scenario):
    import json
    import os
    import subprocess
    import sys

    from app.db.session import ROOT

    environment = os.environ | {
        "PYTHONPATH": os.pathsep.join(
            (str(ROOT / "backend"), str(ROOT / "backend/tests"))
        )
    }
    worker = ROOT / "backend/tests/agent_revision_process.py"
    interpreter = [sys.executable] + (
        ["-" + "O" * sys.flags.optimize] if sys.flags.optimize else []
    )
    created = subprocess.run(
        [*interpreter, str(worker), "create", scenario],
        env=environment,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    a = json.loads(created.stdout)
    restored = subprocess.run(
        [*interpreter, str(worker), "restore", a["simulation_id"]],
        env=environment,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    b = json.loads(restored.stdout)
    assert a["python_optimization"] == b["python_optimization"] == sys.flags.optimize
    assert b["http_status"] == 200
    assert b["control"]["state"]["status"] == "STOPPED"
    assert b["control"]["cooldown"] == a["cooldown"]
    assert b["items"] == a["items"]
    assert b["reconciliation"]["ok"]
    if scenario == "history":
        assert len(b["items"]) == 2
    else:
        assert b["start"] in ("START_BLOCKED", "MARKET_COOLDOWN")


def test_stop_start_before_failure_transaction_marks_attempt_obsolete(
    setup, monkeypatch
):
    import app.agent.failures as failures

    original = failures.transaction
    entered, release = Event(), Event()

    @contextmanager
    def delayed(engine):
        entered.set()
        assert release.wait(5)
        with original(engine) as session:
            yield session

    monkeypatch.setattr(failures, "transaction", delayed)
    generation = setup.agent.controls.read()["generation"]
    with ThreadPoolExecutor() as pool:
        future = pool.submit(
            handle_failure, setup.agent.controls, OSError(), generation, source="CYCLE"
        )
        assert entered.wait(5)
        setup.agent.controls.change("STOPPED")
        setup.agent.controls.change("RUNNING")
        release.set()
        assert future.result(5)["status"] == "CANCELLED"
    assert setup.agent.controls.read()["state"]["status"] == "RUNNING"
