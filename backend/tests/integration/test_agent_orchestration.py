from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event

import pytest
from agent_fixtures import assembly
from sqlalchemy import select

from app.agent.boundary import PersistentTestSimulation
from app.agent.errors import AgentError
from app.agent.monitor import Monitor
from app.agent.scheduler import Scheduler
from app.db.models import OrderRow, RunRow
from app.db.session import transaction


@pytest.fixture
def setup():
    setup = assembly()
    try:
        yield setup
    finally:
        setup.boundary.close()


def test_buy_real_risk_broker_and_duplicate(setup):
    result = setup.agent.cycle()
    assert result["status"] == "EXECUTED", result
    assert setup.agent.broker.reconcile(setup.identity)["ok"]
    assert setup.agent.cycle()["status"] == "SKIPPED"
    with transaction(setup.agent.broker.engine) as session:
        assert len(session.scalars(select(OrderRow)).all()) == 1
        assert len(session.scalars(select(RunRow)).all()) == 1


def test_hold_cash_no_order(setup):
    setup.llm.action = "HOLD_CASH"
    result = setup.agent.cycle()
    assert result["status"] == "NO_ORDER", result
    assert setup.agent.broker.inspect(setup.identity)["portfolio"]["cash"] == "50000"


@pytest.mark.parametrize("control", ["STOPPED", "PAUSED"])
@pytest.mark.parametrize("phase", ["forecast", "llm", "market"])
def test_control_during_work_invalidates(setup, control, phase):
    entered, release = Event(), Event()

    def hook():
        entered.set()
        assert release.wait(5)

    if phase == "market":
        old = setup.market.acquire

        def acquire():
            hook()
            return old()

        setup.market.acquire = acquire
    else:
        getattr(setup, phase).hook = hook
    with ThreadPoolExecutor() as pool:
        future = pool.submit(setup.agent.cycle)
        assert entered.wait(5)
        setup.agent.controls.change(control)
        if control == "STOPPED":
            setup.agent.controls.change("RUNNING")
        assert setup.agent.cycle()["reason"] == "CYCLE_ACTIVE"
        release.set()
        result = future.result(5)
    assert result["status"] == "CANCELLED", result
    assert setup.agent.broker.inspect(setup.identity)["position_id"] is None


@pytest.mark.parametrize(
    "duration,age,rules_age,expected",
    [
        (10, 0, 0, "EXECUTED"),
        (10.01, 0, 0, "FAILED"),
        (0.1, 31, 0, "FAILED"),
        (0.1, 0, 86401, "FAILED"),
    ],
)
def test_execution_limits(setup, duration, age, rules_age, expected):
    setup.market.duration, setup.market.age, setup.market.rules_age = (
        duration,
        age,
        rules_age,
    )
    assert setup.agent.cycle()["status"] == expected


@pytest.mark.parametrize(
    "price,expected",
    [("57500", "EXECUTED"), ("65000", "EXECUTED"), ("50000", "REJECTED")],
)
def test_protection_and_daily_block(setup, price, expected):
    assert setup.agent.cycle()["status"] == "EXECUTED"
    setup.market.price = price
    result = Monitor(setup.agent).tick()
    assert result["status"] == expected, result
    assert setup.llm.calls == 1 and setup.forecast.calls == 1


def test_pause_observes_stop_does_not(setup):
    assert setup.agent.cycle()["status"] == "EXECUTED"
    setup.agent.controls.change("PAUSED")
    setup.market.price = "57500"
    assert Monitor(setup.agent).tick()["status"] == "VALUED"
    assert setup.agent.broker.inspect(setup.identity)["position_id"] is not None
    setup.agent.controls.change("STOPPED")
    assert Monitor(setup.agent).tick()["status"] == "STOPPED"


@pytest.mark.parametrize(
    "minute,expected", [(4, "WAITING"), (5, "EXECUTED"), (6, "EXECUTED")]
)
def test_scheduler_boundary(setup, minute, expected):
    setup.clock.at = setup.clock.at.replace(hour=0, minute=minute)
    scheduler = Scheduler(setup.agent)
    assert scheduler.tick()["status"] == expected
    assert scheduler.tick()["status"] == "WAITING"


def test_reopen_stopped_position_preserved(setup):
    assert setup.agent.cycle()["status"] == "EXECUTED"
    original = setup.agent.broker.inspect(setup.identity)
    generation = setup.agent.controls.read()["generation"]
    setup.boundary.close()
    boundary = PersistentTestSimulation.reopen(setup.boundary.simulation_id)
    try:
        from app.agent.orchestrator import Orchestrator

        recovered = Orchestrator(boundary, setup.identity, setup.agent.dependencies)
        assert recovered.startup()["ok"]
        assert recovered.controls.read()["state"]["status"] == "STOPPED"
        assert recovered.controls.read()["generation"] > generation
        assert (
            recovered.broker.inspect(setup.identity)["portfolio"]
            == original["portfolio"]
        )
    finally:
        boundary.close()


def test_arbitrary_database_rejected():
    from uuid import uuid4

    with pytest.raises(AgentError):
        PersistentTestSimulation.reopen(uuid4())


def test_monitor_never_runs_on_stopped(setup):
    setup.agent.controls.change("STOPPED")
    setup.market.quote = lambda: pytest.fail("must not acquire")
    assert Monitor(setup.agent).tick()["status"] == "STOPPED"


def test_missing_dependency_pauses_without_order(setup):
    setup.market.fail = True
    assert setup.agent.cycle()["status"] == "FAILED"
    assert setup.agent.controls.read()["state"]["status"] == "PAUSED"
    assert setup.agent.broker.inspect(setup.identity)["position_id"] is None


def test_long_gap_processes_latest_only(setup):
    setup.clock.advance(3 * 86400)
    setup.llm.action = "HOLD_CASH"
    scheduler = Scheduler(setup.agent)
    assert scheduler.tick()["status"] == "NO_ORDER"
    with transaction(setup.agent.broker.engine) as session:
        runs = session.scalars(select(RunRow)).all()
        assert len(runs) == 1
        assert runs[0].candle_date == setup.clock.at.date() - timedelta(days=1)
