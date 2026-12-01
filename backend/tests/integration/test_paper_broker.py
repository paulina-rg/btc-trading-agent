"""Controlled SQLite simulations only; independent exact financial expectations."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from decimal import Context, Decimal, localcontext
from threading import Barrier
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from paper_fixtures import MIDNIGHT, NOW, context
from sqlalchemy import event, select

from app.db.financial import BrokerReceipt
from app.db.models import OrderRow, RunRow
from app.db.repositories import ContextConflict, ContextRepository, RunRepository
from app.db.session import ROOT, transaction
from app.schemas.agent import AgentRun
from app.trading.boundary import ControlledSimulation, controlled_simulation
from app.trading.contracts import ObservationRequest, SignalRequest
from app.trading.errors import SimulationError

D = Decimal


def changed(model, **updates):
    return type(model).model_validate(model.model_dump() | updates)


def reserve(broker, ctx):
    run = AgentRun(
        run_id=uuid4(),
        session_id=ctx.identity.session_id,
        portfolio_id=ctx.identity.portfolio_id,
        symbol="BTCUSDT",
        mode=ctx.identity.mode,
        candle_date=ctx.candle.candle_date,
        status="IN_PROGRESS",
        started_at=datetime.now(UTC),
        simulated_at=ctx.effective_at
        if ctx.identity.mode == "HISTORICAL_REPLAY"
        else None,
    )
    with transaction(broker.engine) as session:
        RunRepository(session).reserve(run)
    return run.run_id


@pytest.fixture
def setup():
    with controlled_simulation() as boundary:
        broker = boundary.broker()
        ctx = context()
        broker.initialize(ctx.identity, MIDNIGHT)
        broker.set_status(ctx.identity, "RUNNING", NOW)
        yield boundary, broker, ctx


def buy(broker, ctx):
    req = SignalRequest(
        request_id=uuid4(),
        context=ctx,
        run_id=reserve(broker, ctx),
        origin="LLM_PROPOSAL",
    )
    return req, broker.signal(req)


def observation(broker, ctx, price="60000", seconds=1, **updates):
    state = broker.inspect(ctx.identity)
    at = NOW + timedelta(seconds=seconds)
    req = ObservationRequest(
        request_id=uuid4(),
        identity=ctx.identity,
        quote=changed(ctx.quote, reference_price=price, acquired_at=at),
        effective_at=at,
        observed_at=at,
        scope=ctx.evidence_scope,
        constraints=ctx.constraints,
        position_id=state["position_id"],
    )
    return changed(req, **updates)


@pytest.mark.parametrize(
    "scenario,quantity,cash,fee",
    [
        ("OFFICIAL", "0.205760", "37648.2272", "0"),
        ("SENSITIVITY", "0.200897", "37934.123166545", "6.029923455"),
    ],
)
def test_exact_buy_and_protective_sell(scenario, quantity, cash, fee):
    with controlled_simulation() as boundary:
        broker = boundary.broker()
        ctx = context(scenario)
        p = broker.initialize(ctx.identity, MIDNIGHT)
        assert p.cash == p.equity == D(50000)
        broker.set_status(ctx.identity, "RUNNING", NOW)
        req, result = buy(broker, ctx)
        assert result["status"] == "EXECUTED"
        assert D(result["cash"]) == D(cash)
        assert D(result["movement"]["quantity"]) == D(quantity)
        assert D(result["movement"]["price"]) == D("60030")
        assert D(result["movement"]["commission"]) == D(fee)
        assert broker.signal(req) == result
        state = broker.inspect(ctx.identity)
        assert D(state["protection"]["stop_price"]) == D("57628.8")
        assert D(state["protection"]["target_price"]) == D("64832.4")
        exit_req = observation(broker, ctx, "64832.4")
        exit_result = broker.protect(exit_req)
        assert exit_result["status"] == "EXECUTED"
        expected_pnl = (
            D("981.471866688") if scenario == "OFFICIAL" else D("945.7364508408657")
        )
        assert D(exit_result["realized_pnl"]) == expected_pnl
        assert D(exit_result["cash"]) == D(50000) + expected_pnl
        assert broker.protect(exit_req) == exit_result
        report = broker.reconcile(ctx.identity)
        assert report["ok"] and D(report["realized_pnl"]) == expected_pnl
        with transaction(broker.engine) as session:
            assert len(list(session.scalars(select(OrderRow)))) == 1
            assert len(list(session.scalars(select(RunRow)))) == 1
            assert len(list(session.scalars(select(BrokerReceipt)))) == 2


@pytest.mark.parametrize("status", ["STOPPED", "PAUSED"])
def test_stopped_and_paused_rejection_is_persistent(setup, status):
    boundary, broker, ctx = setup
    broker.set_status(ctx.identity, status, NOW)
    req, result = buy(broker, ctx)
    assert {k: v for k, v in result.items() if k != "temporal"} == dict(
        status="REJECTED", reason="AGENT_NOT_RUNNING"
    )
    broker.set_status(ctx.identity, "RUNNING", NOW)
    assert boundary.broker().signal(req) == result
    assert broker.inspect(ctx.identity)["portfolio"]["cash"] == "50000"


def test_reinitialize_and_legacy_write_are_rejected(setup):
    _, broker, ctx = setup
    with pytest.raises(SimulationError, match="ALREADY_INITIALIZED"):
        broker.initialize(ctx.identity, MIDNIGHT)
    with transaction(broker.engine) as session:
        p = ContextRepository(session).get_portfolio(ctx.identity.portfolio_id)
        with pytest.raises(ContextConflict, match="BROKER_MANAGED_PORTFOLIO"):
            ContextRepository(session).save_portfolio(p, ctx.identity.session_id)


def test_boundary_rejects_arbitrary_database_and_plan(setup):
    _, broker, ctx = setup
    with pytest.raises(SimulationError, match="UNAUTHORIZED_DATABASE"):
        ControlledSimulation(True, ROOT / "data/runtime")
    from app.risk.engine import assess

    with pytest.raises(ValueError):
        broker.signal(assess(ctx, broker.policy).plan)


def test_request_conflict_and_restart(setup):
    boundary, broker, ctx = setup
    req, result = buy(broker, ctx)
    broker.close()
    recovered = boundary.broker()
    assert recovered.signal(req) == result
    assert recovered.reconcile(ctx.identity)["ok"]
    other = changed(
        req, context=changed(ctx, quote=changed(ctx.quote, reference_price="61000"))
    )
    with pytest.raises(SimulationError, match="IDEMPOTENCY_CONFLICT"):
        recovered.signal(other)


@pytest.mark.parametrize(
    "price,origin,pnl",
    [
        ("57628.8", "STOP_LOSS", "-499.999762944"),
        ("64832.4", "TAKE_PROFIT", "981.471866688"),
        ("55000", "STOP_LOSS", "-1040.6312"),
    ],
)
def test_point_levels_and_gap(setup, price, origin, pnl):
    _, broker, ctx = setup
    buy(broker, ctx)
    result = broker.protect(observation(broker, ctx, price))
    # A large adverse gap first locks the day and therefore blocks even SL.
    if price == "55000":
        assert result["status"] == "REJECTED"
        assert result["reason"] == "DAILY_LOSS_LIMIT"
    else:
        assert result["status"] == "EXECUTED" and result["origin"] == origin
        assert D(result["realized_pnl"]) == D(pnl)


@pytest.mark.parametrize("seconds", [-1, 0])
def test_preopening_and_equal_observation_do_not_exit(setup, seconds):
    _, broker, ctx = setup
    buy(broker, ctx)
    req = observation(
        broker, ctx, "57628.8", seconds=1, observed_at=NOW + timedelta(seconds=seconds)
    )
    result = broker.protect(req)
    assert result["reason"] == "OBSERVATION_NOT_AFTER_OPEN"
    assert broker.inspect(ctx.identity)["position_id"] is not None


@pytest.mark.parametrize("status", ["STOPPED", "PAUSED"])
def test_blocked_protection_retains_diagnostic_evidence(setup, status):
    _, broker, ctx = setup
    buy(broker, ctx)
    broker.set_status(ctx.identity, status, NOW)
    result = broker.protect(observation(broker, ctx, "57628.8"))
    assert result["status"] == "REJECTED"
    assert result["detection"]["condition_detected"]
    assert not result["detection"]["authorized"]


def test_daily_lock_survives_restart_and_recovery(setup):
    boundary, broker, ctx = setup
    buy(broker, ctx)
    result = broker.value(observation(broker, ctx, "50000"))
    assert result["daily"]["locked"]
    recovered = boundary.broker()
    result = recovered.value(observation(recovered, ctx, "60000", seconds=2))
    assert result["daily"]["locked"]
    result = recovered.protect(observation(recovered, ctx, "64832.4", seconds=3))
    assert result["status"] == "REJECTED" and result["reason"] == "DAILY_LOSS_LIMIT"


def test_valuation_does_not_realize_pnl(setup):
    _, broker, ctx = setup
    buy(broker, ctx)
    before = broker.inspect(ctx.identity)
    result = broker.value(observation(broker, ctx, "62000"))
    after = broker.inspect(ctx.identity)
    assert result["status"] == "VALUED"
    for field in ("cash", "quantity_btc", "average_entry_price"):
        assert before["portfolio"][field] == after["portfolio"][field]
    assert before["protection"] == after["protection"]
    assert D(broker.reconcile(ctx.identity)["realized_pnl"]) == 0


@pytest.mark.parametrize(
    "alteration,reason",
    [
        ("real", "QUOTE_PROVENANCE_MISMATCH"),
        ("mexc", "OPERATIONAL_FRESHNESS_UNAPPROVED"),
        ("future", "FUTURE_PRICE"),
        ("stale", "STALE_EXECUTION_QUOTE"),
        ("minimum", "MINIMUM_ORDER_NOT_MET"),
    ],
)
def test_invalid_price_or_market_rules(setup, alteration, reason):
    _, broker, ctx = setup
    if alteration == "real":
        ctx = changed(ctx, evidence_scope="REAL_MARKET")
    elif alteration == "mexc":
        ctx = changed(ctx, quote=changed(ctx.quote, source="MEXC_TICKER"))
    elif alteration == "future":
        ctx = changed(
            ctx, quote=changed(ctx.quote, acquired_at=NOW + timedelta(seconds=1))
        )
    elif alteration == "stale":
        ctx = changed(
            ctx, quote=changed(ctx.quote, acquired_at=NOW - timedelta(seconds=61))
        )
    elif alteration == "minimum":
        ctx = changed(ctx, constraints=changed(ctx.constraints, min_quantity="1"))
    _, result = buy(broker, ctx)
    assert {k: v for k, v in result.items() if k != "temporal"} == dict(
        status="REJECTED", reason=reason
    )
    assert broker.inspect(ctx.identity)["portfolio"]["quantity_btc"] == "0"


@pytest.mark.parametrize(
    "table,column,value",
    [
        ("portfolios", "cash", "1"),
        ("broker_positions", "entry_total_cost", "1"),
    ],
)
def test_reconciliation_blocks_corrupt_state(setup, table, column, value):
    boundary, broker, ctx = setup
    buy(broker, ctx)
    with broker.engine.begin() as connection:
        connection.exec_driver_sql(f"UPDATE {table} SET {column} = ?", (value,))
    recovered = boundary.broker()
    assert not recovered.reconcile(ctx.identity)["ok"]
    result = recovered.protect(observation(recovered, ctx, "64832.4"))
    assert result["reason"] == "RECONCILIATION_FAILED"


@pytest.mark.parametrize(
    "table",
    [
        "paper_orders",
        "broker_receipts",
        "portfolios",
        "broker_positions",
        "broker_daily",
        "equity_snapshots",
        "decisions",
        "agent_runs",
    ],
)
def test_write_failure_rolls_back_all_financial_changes(setup, table):
    _, broker, ctx = setup
    req = SignalRequest(
        request_id=uuid4(),
        context=ctx,
        run_id=reserve(broker, ctx),
        origin="LLM_PROPOSAL",
    )

    def fail(conn, cursor, statement, params, execution_context, many):
        text = statement.lower()
        if text.startswith("insert into " + table) or text.startswith(
            "update " + table
        ):
            raise RuntimeError("injected write failure")

    event.listen(broker.engine, "before_cursor_execute", fail)
    with pytest.raises(RuntimeError, match="injected"):
        broker.signal(req)
    event.remove(broker.engine, "before_cursor_execute", fail)
    p = broker.inspect(ctx.identity)["portfolio"]
    assert D(p["cash"]) == 50000 and D(p["quantity_btc"]) == 0
    assert broker.reconcile(ctx.identity)["ok"]
    assert broker.signal(req)["status"] == "EXECUTED"


def test_concurrent_identical_buy_recovers_one_receipt(setup):
    boundary, broker, ctx = setup
    req = SignalRequest(
        request_id=uuid4(),
        context=ctx,
        run_id=reserve(broker, ctx),
        origin="LLM_PROPOSAL",
    )
    workers = [boundary.broker(), boundary.broker()]
    barrier = Barrier(2)

    def execute(worker):
        barrier.wait(timeout=10)
        return worker.signal(req)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(execute, workers))
    assert results[0] == results[1] and results[0]["status"] == "EXECUTED"
    assert broker.reconcile(ctx.identity)["ok"]


def test_concurrent_protective_events_close_once(setup):
    boundary, broker, ctx = setup
    buy(broker, ctx)
    requests = [observation(broker, ctx, "64832.4") for _ in range(2)]
    workers = [boundary.broker(), boundary.broker()]
    barrier = Barrier(2)

    def execute(pair):
        worker, request = pair
        barrier.wait(timeout=10)
        return worker.protect(request)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(execute, zip(workers, requests, strict=True)))
    assert sorted(r["status"] for r in results) == ["EXECUTED", "REJECTED"]
    assert broker.reconcile(ctx.identity)["ok"]


def test_ambient_decimal_context_does_not_change_accounting(setup):
    _, broker, ctx = setup
    with localcontext(Context(prec=4)):
        _, result = buy(broker, ctx)
    assert result["status"] == "EXECUTED"
    assert D(result["cash"]) == D("37648.2272")


def test_integrity_and_alembic_check(setup):
    boundary, _, _ = setup
    with boundary.engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA integrity_check").scalar() == "ok"
        assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == []
        connection.rollback()
        cfg = Config(str(ROOT / "backend/alembic.ini"))
        cfg.attributes["connection"] = connection
        command.check(cfg)
