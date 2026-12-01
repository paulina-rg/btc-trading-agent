from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event
from uuid import uuid4

import pytest
from agent_fixtures import assembly
from sqlalchemy import select

from app.agent.config import AgentPolicy, load_config
from app.agent.errors import AgentError
from app.agent.monitor import Monitor
from app.db.models import OrderRow
from app.db.session import transaction


@pytest.fixture
def setup():
    fixture = assembly()
    try:
        yield fixture
    finally:
        fixture.boundary.close()


@pytest.mark.parametrize(
    "key,value",
    [
        ("real_market_execution", True),
        ("real_llm_execution", True),
        ("autonomous_live_activation", True),
        ("daily_concurrency", True),
        ("paper_increment", 0.000001),
        ("monitor_seconds", 60.0),
        ("llm_fallback", 0),
        ("unknown", "x"),
    ],
)
def test_configuration_fail_closed(key, value):
    with pytest.raises(ValueError):
        AgentPolicy.model_validate(load_config().model_dump() | {key: value})


@pytest.mark.parametrize("problem", ["snapshot", "open", "stale", "future", "gap"])
def test_invalid_market_before_prediction(setup, problem):
    original = setup.market.acquire

    def invalid():
        data = original()
        if problem == "snapshot":
            data.snapshot = type(data.snapshot).model_validate(
                data.snapshot.model_dump() | {"sma20": "1"}
            )
        elif problem == "open":
            data.candles = data.candles[:-1]
        elif problem == "stale":
            data.candles = tuple(
                type(c).model_validate(
                    c.model_dump()
                    | {
                        "open_time": c.open_time - timedelta(days=1),
                        "close_time": c.close_time - timedelta(days=1),
                        "candle_date": c.candle_date - timedelta(days=1),
                    }
                )
                for c in data.candles
            )
        elif problem == "gap":
            data.candles = data.candles[:10] + data.candles[11:]
        else:
            data.cutoff += timedelta(seconds=1)
        return data

    setup.market.acquire = invalid
    assert setup.agent.cycle()["status"] == "FAILED"
    assert setup.forecast.calls == 0
    assert setup.agent.broker.inspect(setup.identity)["position_id"] is None


@pytest.mark.parametrize(
    "field,value",
    [
        ("model_version", "unapproved"),
        ("predicted_return", float("nan")),
        ("observed_candle_date", "2020-01-01"),
        ("target_date", "2030-01-01"),
    ],
)
def test_bad_forecast_never_calls_llm(setup, field, value):
    original = setup.forecast.predict

    def invalid(snapshot):
        return original(snapshot).model_copy(update={field: value})

    setup.forecast.predict = invalid
    assert setup.agent.cycle()["status"] == "FAILED"
    assert setup.llm.calls == 0


@pytest.mark.parametrize("age,expected", [(30, "EXECUTED"), (30.001, "REJECTED")])
def test_protective_quote_thirty_seconds(setup, age, expected):
    assert setup.agent.cycle()["status"] == "EXECUTED"
    setup.clock.advance(60)
    setup.market.price, setup.market.age = "65000", age
    assert Monitor(setup.agent).tick()["status"] == expected


def test_freshness_rechecked_before_commit_rolls_back(setup):
    # Advance injected clock after broker computes movement but before adapter returns.
    finalize = setup.agent.broker._finalize_signal

    def expire(*args):
        finalize(*args)
        setup.clock.advance(31)

    setup.agent.broker._finalize_signal = expire
    assert setup.agent.cycle()["status"] == "FAILED"
    with transaction(setup.agent.broker.engine) as session:
        assert session.scalar(select(OrderRow)) is None
    assert setup.agent.broker.inspect(setup.identity)["position_id"] is None


def test_two_gate_requests_share_guard_and_consumption(setup):
    from datetime import UTC, datetime

    from app.db.repositories import RunRepository
    from app.llm.context import DecisionContext
    from app.schemas.agent import AgentRun
    from app.schemas.portfolio import Portfolio

    data = setup.market.acquire()
    portfolio = Portfolio.model_validate(
        setup.agent.broker.inspect(setup.identity)["portfolio"]
    )
    ctx = DecisionContext(
        data.snapshot, setup.forecast.predict(data.snapshot), portfolio, setup.clock.at
    )
    run_id = uuid4()
    with transaction(setup.agent.broker.engine) as session:
        RunRepository(session).reserve(
            AgentRun(
                run_id=run_id,
                session_id=setup.identity.session_id,
                portfolio_id=setup.identity.portfolio_id,
                mode="LIVE_PAPER",
                symbol="BTCUSDT",
                candle_date=data.snapshot.candle_date,
                status="IN_PROGRESS",
                started_at=datetime.now(UTC),
            )
        )
    token = setup.agent.gate.prepare(
        ctx, run_id, setup.agent.controls.read()["generation"]
    )
    entered, release = Event(), Event()

    def block():
        entered.set()
        assert release.wait(5)

    setup.llm.hook = block
    with ThreadPoolExecutor() as pool:
        future = pool.submit(setup.agent.gate.propose, token)
        assert entered.wait(5)
        with pytest.raises(AgentError, match="PROPOSAL_BUSY"):
            setup.agent.gate.propose(token)
        setup.agent.controls.change("STOPPED")
        release.set()
        with pytest.raises(AgentError, match="CONTROL_INVALIDATED"):
            future.result(5)
    with pytest.raises(AgentError, match="CONTEXT_UNAVAILABLE"):
        setup.agent.gate.propose(token)


def test_broker_rejects_unmanaged_dispatch(setup):
    from paper_fixtures import context

    from app.trading.contracts import SignalRequest

    with pytest.raises(AgentError, match="CONTROL_PERMIT_MISSING"):
        setup.agent.broker.signal(
            SignalRequest(
                request_id=uuid4(),
                run_id=uuid4(),
                origin="LLM_PROPOSAL",
                context=context(),
            )
        )


def test_persistent_boundary_exclusive_lease(setup):
    from app.agent.boundary import PersistentTestSimulation

    with pytest.raises(AgentError):
        PersistentTestSimulation.reopen(setup.boundary.simulation_id)
