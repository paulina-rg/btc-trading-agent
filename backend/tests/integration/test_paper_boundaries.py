"""Regression tests for operation binding and rejected protective evidence."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from paper_fixtures import MIDNIGHT, NOW, context
from sqlalchemy import event, select
from test_paper_broker import buy, changed, observation, reserve

from app.db.financial import BrokerDaily
from app.db.session import transaction
from app.trading.boundary import controlled_simulation
from app.trading.contracts import SignalRequest
from app.trading.errors import SimulationError

D = Decimal


def test_same_identifier_cannot_change_operation():
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), context()
        broker.initialize(ctx.identity, MIDNIGHT)
        req = observation(broker, ctx)
        assert broker.value(req)["status"] == "VALUED"
        with pytest.raises(SimulationError, match="IDEMPOTENCY_CONFLICT"):
            broker.protect(req)


@pytest.mark.parametrize("limit", ["maximum", "step", "minimum"])
def test_sell_cannot_be_partial_or_leave_dust(limit):
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), context()
        broker.initialize(ctx.identity, MIDNIGHT)
        broker.set_status(ctx.identity, "RUNNING", NOW)
        buy(broker, ctx)
        req = observation(broker, ctx, "64832.4")
        changes = {
            "maximum": dict(max_quantity="0.1"),
            "step": dict(quantity_step="0.001"),
            "minimum": dict(min_quantity="1"),
        }[limit]
        req = changed(req, constraints=changed(req.constraints, **changes))
        assert broker.protect(req)["status"] == "REJECTED"
        assert D(broker.inspect(ctx.identity)["portfolio"]["quantity_btc"]) == D(
            "0.20576"
        )
        assert broker.reconcile(ctx.identity)["ok"]


@pytest.mark.parametrize("action", ["SELL", "HOLD_POSITION"])
def test_no_short_or_empty_position_sell(action):
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), context(action=action)
        broker.initialize(ctx.identity, MIDNIGHT)
        broker.set_status(ctx.identity, "RUNNING", NOW)
        _, result = buy(broker, ctx)
        assert result["status"] == "REJECTED"
        assert broker.reconcile(ctx.identity)["ok"]


def test_exit_costs_can_activate_lock_after_confirmed_sale():
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), context()
        broker.initialize(ctx.identity, MIDNIGHT)
        broker.set_status(ctx.identity, "RUNNING", NOW)
        buy(broker, ctx)
        result = broker.protect(observation(broker, ctx, "55180"))
        assert result["status"] == "EXECUTED"
        assert result["daily"]["locked"]
        assert D(result["realized_pnl"]) < -1000
        assert broker.reconcile(ctx.identity)["ok"]


@pytest.mark.parametrize(
    "failure_table",
    ["broker_receipts", "broker_positions", "broker_daily", "equity_snapshots"],
)
def test_failed_exit_keeps_entry_and_protection(failure_table):
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), context()
        broker.initialize(ctx.identity, MIDNIGHT)
        broker.set_status(ctx.identity, "RUNNING", NOW)
        buy(broker, ctx)
        req = observation(broker, ctx, "64832.4")
        before = broker.inspect(ctx.identity)

        def fail(conn, cursor, statement, params, execution_context, many):
            text = statement.lower()
            if text.startswith("update " + failure_table) or text.startswith(
                "insert into " + failure_table
            ):
                raise RuntimeError("injected exit failure")

        event.listen(broker.engine, "before_cursor_execute", fail)
        with pytest.raises(RuntimeError, match="injected exit"):
            broker.protect(req)
        event.remove(broker.engine, "before_cursor_execute", fail)
        assert broker.inspect(ctx.identity) == before
        assert broker.protect(req)["status"] == "EXECUTED"


@pytest.mark.parametrize("invalid", ["old", "future", "stale", "mexc"])
def test_invalid_protection_observation_does_not_create_lock(invalid):
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), context()
        broker.initialize(ctx.identity, MIDNIGHT)
        broker.set_status(ctx.identity, "RUNNING", NOW)
        buy(broker, ctx)
        req = observation(broker, ctx, "50000")
        if invalid == "old":
            req = changed(req, observed_at=NOW - timedelta(seconds=1))
        elif invalid == "future":
            req = changed(req, observed_at=NOW + timedelta(seconds=2))
        elif invalid == "stale":
            req = changed(req, effective_at=NOW + timedelta(seconds=100))
        else:
            req = changed(req, quote=changed(req.quote, source="MEXC_TICKER"))
        before = broker.inspect(ctx.identity)["portfolio"]
        assert broker.protect(req)["status"] == "REJECTED"
        assert broker.inspect(ctx.identity)["portfolio"] == before
        with transaction(broker.engine) as session:
            assert not session.scalar(select(BrokerDaily)).evidence["locked"]


def test_reference_adapter_is_not_persisted_as_llm_response():
    with controlled_simulation() as boundary:
        ctx = context()
        identity = changed(ctx.identity, strategy="LSTM_REFERENCE")
        ctx = changed(
            ctx,
            identity=identity,
            # 014.1: a reference BUY must meet BOTH strict frozen conditions.
            prediction=changed(ctx.prediction, predicted_return=0.001),
            snapshot=changed(ctx.snapshot, sma20="59999"),
            portfolio=changed(ctx.portfolio, strategy=identity.strategy),
            daily=changed(ctx.daily, identity=identity),
        )
        broker = boundary.broker()
        broker.initialize(identity, MIDNIGHT)
        broker.set_status(identity, "RUNNING", NOW)
        req = SignalRequest(
            request_id=uuid4(),
            context=ctx,
            run_id=reserve(broker, ctx),
            origin="REFERENCE_ADAPTER",
        )
        assert broker.signal(req)["status"] == "EXECUTED"
        from app.db.models import DecisionRow

        with transaction(broker.engine) as session:
            assert session.scalar(select(DecisionRow)).llm_proposal is None


def test_two_distinct_buy_requests_open_one_position():
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), context()
        broker.initialize(ctx.identity, MIDNIGHT)
        broker.set_status(ctx.identity, "RUNNING", NOW)
        run_id = reserve(broker, ctx)
        requests = [
            SignalRequest(
                request_id=uuid4(), context=ctx, run_id=run_id, origin="LLM_PROPOSAL"
            )
            for _ in range(2)
        ]
        workers = [boundary.broker(), boundary.broker()]
        gate = Barrier(2)

        def execute(i):
            gate.wait(timeout=10)
            return workers[i].signal(requests[i])

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(execute, range(2)))
        assert sorted(r["status"] for r in results) == ["EXECUTED", "REJECTED"]
        assert broker.reconcile(ctx.identity)["ok"]
