import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event

import pytest
from agent_fixtures import assembly
from sqlalchemy import select

from app.agent.monitor import Monitor
from app.agent.scheduler import Scheduler
from app.db.agent import AgentEvidence
from app.db.models import OrderRow
from app.db.session import ROOT, transaction


@pytest.fixture
def setup():
    setup = assembly()
    try:
        yield setup
    finally:
        setup.boundary.close()


@pytest.mark.parametrize("action", ["SELL", "HOLD_POSITION"])
def test_next_day_held_position_and_midnight_reference(setup, action):
    assert setup.agent.cycle()["status"] == "EXECUTED"
    setup.clock.advance(86400)
    setup.llm.action = action
    result = setup.agent.cycle()
    assert result["status"] == ("EXECUTED" if action == "SELL" else "NO_ORDER"), result
    assert setup.agent.broker.reconcile(setup.identity)["ok"]


def test_two_scheduler_triggers_one_reservation(setup):
    barrier = Barrier(2)

    def tick():
        barrier.wait()
        return Scheduler(setup.agent).tick()

    with ThreadPoolExecutor() as pool:
        results = list(pool.map(lambda _: tick(), range(2)))
    assert sum(r["status"] == "EXECUTED" for r in results) == 1
    assert setup.llm.calls == 1


def test_stop_immediately_before_financial_transaction(setup):
    dispatch = setup.agent.broker.dispatch_controlled

    def stopped(*args, **kwargs):
        setup.agent.controls.change("STOPPED")
        setup.agent.controls.change("RUNNING")
        return dispatch(*args, **kwargs)

    setup.agent.broker.dispatch_controlled = stopped
    assert setup.agent.cycle()["status"] == "CANCELLED"
    assert setup.agent.broker.inspect(setup.identity)["position_id"] is None


def test_monitor_closes_during_llm_invalidates_signal(setup):
    assert setup.agent.cycle()["status"] == "EXECUTED"
    setup.clock.advance(86400)
    # Seed the verified current previous close before a monitor acquires it.
    acquisition = setup.market.acquire()
    from app.db.repositories import MarketRepository

    with transaction(setup.agent.broker.engine) as session:
        for candle in acquisition.candles:
            MarketRepository(session).put_candle(candle)
    setup.market.price = "65000"
    setup.llm.action = "SELL"
    setup.llm.hook = lambda: Monitor(setup.agent).tick()
    result = setup.agent.cycle()
    assert result["status"] == "CANCELLED", result
    assert setup.agent.broker.inspect(setup.identity)["position_id"] is None
    assert setup.agent.broker.reconcile(setup.identity)["ok"]


def test_concurrent_protectors_close_once(setup):
    assert setup.agent.cycle()["status"] == "EXECUTED"
    setup.market.price = "65000"
    barrier = Barrier(2)

    def protect():
        barrier.wait()
        return Monitor(setup.agent).tick()

    with ThreadPoolExecutor() as pool:
        results = list(pool.map(lambda _: protect(), range(2)))
    assert sum(r["status"] == "EXECUTED" for r in results) == 1
    assert setup.agent.broker.reconcile(setup.identity)["ok"]


@pytest.mark.parametrize(
    "scenario", ["committed", "uncommitted", "locked", "inconsistent"]
)
def test_real_process_recovery(scenario):
    environment = {
        **os.environ,
        "PYTHONPATH": str(ROOT / "backend") + os.pathsep + str(ROOT / "backend/tests"),
    }
    worker = ROOT / "backend/tests/agent_process_worker.py"
    command = [sys.executable, str(worker), "create", scenario]
    created = subprocess.run(
        command, env=environment, capture_output=True, text=True, timeout=30, check=True
    )
    simulation_id = json.loads(created.stdout)["simulation_id"]
    restored = subprocess.run(
        [sys.executable, str(worker), "restore", simulation_id],
        env=environment,
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    result = json.loads(restored.stdout)
    assert result["control"]["state"]["status"] == "STOPPED"
    assert result["pending"] == 0
    if scenario == "locked":
        assert any(day["locked"] for day in result["daily"])
    assert result["recovery"]["ok"] == (scenario != "inconsistent")
    if scenario != "inconsistent":
        assert result["portfolio"]["cash"] != "1"
        assert result["portfolio"]["quantity_btc"] != "0"


@pytest.mark.parametrize("failure", ["market", "json", "unavailable", "rate", "banned"])
def test_academic_failure_categories(setup, failure):
    from app.llm.errors import Failure as LF
    from app.llm.errors import LLMError
    from app.market.errors import Failure as MF
    from app.market.errors import MarketError

    errors = {
        "market": MarketError(MF.TIMEOUT),
        "json": LLMError(LF.JSON),
        "unavailable": LLMError(LF.UNAVAILABLE),
        "rate": MarketError(MF.RATE_LIMIT, retry_after=60),
        "banned": MarketError(MF.BANNED),
    }

    def fail(*args):
        raise errors[failure]

    if failure in ("json", "unavailable"):
        setup.llm.propose = fail
    else:
        setup.market.acquire = fail
    result = setup.agent.cycle()
    assert result["status"] == "FAILED"
    assert setup.agent.controls.read()["state"]["status"] == "PAUSED"
    with transaction(setup.agent.broker.engine) as session:
        assert session.scalar(select(OrderRow)) is None
        assert (
            session.scalar(
                select(AgentEvidence).where(AgentEvidence.code == result["reason"])
            )
            is not None
        )
    if failure == "banned":
        from app.agent.errors import AgentError

        with pytest.raises(AgentError):
            setup.agent.controls.change("RUNNING")


def test_cancelable_scheduler_wait(setup):
    setup.agent.controls.change("STOPPED")
    scheduler = Scheduler(setup.agent)
    scheduler.start()
    assert scheduler.stop(timeout=1)


def test_no_worker_released_during_blocked_service(setup):
    entered, release = Event(), Event()

    def block():
        entered.set()
        assert release.wait(5)

    setup.llm.hook = block
    with ThreadPoolExecutor() as pool:
        future = pool.submit(setup.agent.cycle)
        assert entered.wait(5)
        setup.agent.shutdown()
        assert setup.agent.guard.locked()
        assert setup.agent.controls.read()["state"]["status"] == "STOPPED"
        release.set()
        assert future.result(5)["status"] == "CANCELLED"


def test_evidence_failure_after_commit_preserves_confirmed_result(setup):
    original = setup.agent._event

    def fail_final(code, *args, **kwargs):
        if code == "CYCLE_FINISHED":
            raise OSError("synthetic audit write failure")
        return original(code, *args, **kwargs)

    setup.agent._event = fail_final
    result = setup.agent.cycle()
    assert result["status"] == "EXECUTED"
    assert result["evidence_finalization"] == "FAILED"
    assert setup.agent.broker.reconcile(setup.identity)["ok"]
    assert setup.agent.cycle()["status"] == "SKIPPED"


def test_daily_financial_block_is_not_a_dependency_pause(setup):
    assert setup.agent.cycle()["status"] == "EXECUTED"
    setup.market.price = "50000"
    assert Monitor(setup.agent).tick()["status"] == "REJECTED"
    assert setup.agent.cycle()["reason"] == "DAILY_LOCKED"
    assert setup.agent.controls.read()["state"]["status"] == "RUNNING"
    assert setup.llm.calls == 1
