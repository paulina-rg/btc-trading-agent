"""014.1 regressions: reference integrity, causal phases, NO_ORDER and OHLC clock."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from paper_fixtures import MIDNIGHT, NOW, context
from sqlalchemy import event, select
from test_paper_broker import buy, changed, observation, reserve
from test_paper_extended import obs_at, replay

from app.db.financial import BrokerReceipt
from app.db.models import DecisionRow, OrderRow, RunRow
from app.db.session import transaction
from app.trading.boundary import controlled_simulation
from app.trading.contracts import SignalRequest
from app.trading.errors import SimulationError

D = Decimal


def reference(ctx, forecast, sma, action):
    identity = changed(ctx.identity, strategy="LSTM_REFERENCE")
    return changed(
        ctx,
        identity=identity,
        portfolio=changed(ctx.portfolio, strategy=identity.strategy),
        daily=changed(ctx.daily, identity=identity),
        prediction=changed(ctx.prediction, predicted_return=forecast),
        snapshot=changed(ctx.snapshot, sma20=sma),
        proposal=changed(ctx.proposal, action=action),
    )


def request(broker, ctx, origin="LLM_PROPOSAL"):
    return SignalRequest(
        request_id=uuid4(), context=ctx, run_id=reserve(broker, ctx), origin=origin
    )


def start(broker, ctx):
    broker.initialize(
        ctx.identity,
        ctx.effective_at.replace(hour=0, minute=0, second=0, microsecond=0),
    )
    broker.set_status(ctx.identity, "RUNNING", ctx.effective_at)


@pytest.mark.parametrize(
    "forecast,sma,long",
    [
        (0.0005, "59999", False),
        (0.0006, "60000", False),
        (0.0005, "60000", False),
        (0.0006, "59999", True),
    ],
)
@pytest.mark.parametrize("action", ["BUY", "SELL", "HOLD_CASH", "HOLD_POSITION"])
def test_reference_strict_rule_without_btc(forecast, sma, long, action):
    with controlled_simulation() as boundary:
        broker = boundary.broker()
        ctx = reference(context(), forecast, sma, action)
        start(broker, ctx)
        result = broker.signal(request(broker, ctx, "REFERENCE_ADAPTER"))
        expected = "BUY" if long else "HOLD_CASH"
        if action != expected:
            assert result["reason"] == "REFERENCE_ACTION_MISMATCH"
        else:
            assert result["status"] == ("EXECUTED" if long else "NO_ORDER")
        with transaction(broker.engine) as s:
            assert s.scalar(select(DecisionRow)).llm_proposal is None
        assert broker.reconcile(ctx.identity)["ok"]


@pytest.mark.parametrize(
    "forecast,sma,long", [(0.0005, "60000", False), (0.0006, "59999", True)]
)
@pytest.mark.parametrize("action", ["BUY", "SELL", "HOLD_CASH", "HOLD_POSITION"])
def test_reference_uses_persisted_position(forecast, sma, long, action):
    with controlled_simulation() as boundary:
        broker = boundary.broker()
        ctx = reference(replay(), 0.001, "59999", "BUY")
        start(broker, ctx)
        assert (
            broker.signal(request(broker, ctx, "REFERENCE_ADAPTER"))["status"]
            == "EXECUTED"
        )
        tomorrow = ctx.effective_at.replace(hour=0) + timedelta(days=1)
        broker.value(obs_at(broker, ctx, tomorrow))
        held = reference(
            replay(at=ctx.effective_at + timedelta(days=1)), forecast, sma, action
        )
        # The supplied context still says zero BTC; broker must use persisted BTC.
        assert held.portfolio.quantity_btc == 0
        r = broker.signal(request(broker, held, "REFERENCE_ADAPTER"))
        expected = "HOLD_POSITION" if long else "SELL"
        if action != expected:
            assert r["reason"] == "REFERENCE_ACTION_MISMATCH"
        else:
            assert r["status"] == ("NO_ORDER" if long else "EXECUTED")
        assert broker.reconcile(ctx.identity)["ok"]


def test_llm_discrepancy_is_still_admissible():
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = context()
        start(broker, ctx)
        assert broker.signal(request(broker, ctx))["status"] == "EXECUTED"


@pytest.mark.parametrize(
    "offset,reason",
    [
        (-30, "QUOTE_PRECEDES_DECISION"),
        (-61, "STALE_EXECUTION_QUOTE"),
        (1, "FUTURE_PRICE"),
        (0, "EXECUTION_PHASE_UNVERIFIED"),
    ],
)
def test_execution_quote_causality(offset, reason):
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = context()
        ctx = changed(
            ctx,
            decision_at=NOW,
            quote=changed(ctx.quote, acquired_at=NOW + timedelta(seconds=offset)),
        )
        start(broker, ctx)
        r = broker.signal(request(broker, ctx))
        assert r["status"] == "REJECTED" and r["reason"] == reason
        assert D(broker.inspect(ctx.identity)["portfolio"]["quantity_btc"]) == 0


@pytest.mark.parametrize("historical", [False, True])
def test_backend_phases_allow_causal_equal_timestamp_and_recover(historical):
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = (
            replay(at=NOW.replace(hour=0) - timedelta(days=10))
            if historical
            else context()
        )
        ctx = changed(ctx, decision_at=ctx.effective_at)
        start(broker, ctx)
        raw = request(broker, changed(ctx, quote=None))
        phase = broker.stage_decision(raw)
        quote_request = b.broker().bind_execution(phase, ctx.quote)
        # Phase has no future OHLC, only the separately ingested execution quote.
        assert (
            quote_request.context.candle.close_time <= quote_request.context.decision_at
        )
        original_generated = ctx.prediction.generated_at
        r = b.broker().signal(quote_request)
        assert r["status"] == "EXECUTED"
        assert quote_request.context.prediction.generated_at == original_generated
        assert b.broker().signal(quote_request) == r
        assert broker.reconcile(ctx.identity)["ok"]


def test_caller_cannot_assert_execution_phase():
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = changed(context(), decision_at=NOW)
        start(broker, ctx)
        raw = request(broker, ctx)
        with pytest.raises(SimulationError, match="EXCLUDE_QUOTE"):
            broker.stage_decision(raw)
        assert (
            broker.signal(changed(raw, execution_phase_id=uuid4()))["reason"]
            == "EXECUTION_PHASE_UNVERIFIED"
        )


@pytest.mark.parametrize("change", ["STOP", "VALUE", "QUOTE"])
def test_phase_is_invalidated_by_persisted_changes(change):
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = changed(context(), decision_at=NOW)
        start(broker, ctx)
        phase = broker.stage_decision(request(broker, changed(ctx, quote=None)))
        raw = broker.bind_execution(phase, ctx.quote)
        if change == "STOP":
            broker.set_status(ctx.identity, "STOPPED", NOW)
        elif change == "VALUE":
            broker.value(observation(broker, ctx, seconds=0))
        else:
            raw = changed(
                raw,
                context=changed(
                    raw.context, quote=changed(ctx.quote, reference_price="61000")
                ),
            )
        result = broker.signal(raw)
        assert result["status"] == "REJECTED"
        assert result["reason"] == (
            "EXECUTION_PHASE_CONTEXT_MISMATCH"
            if change == "QUOTE"
            else "EXECUTION_PHASE_INVALIDATED"
        )


@pytest.mark.parametrize("with_quote", [False, True])
def test_hold_cash_no_order_roundtrip_and_no_movement(with_quote):
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = context(action="HOLD_CASH")
        if not with_quote:
            ctx = changed(ctx, quote=None)
        start(broker, ctx)
        req = request(broker, ctx)
        r = broker.signal(req)
        assert r["status"] == "NO_ORDER" and r["risk"]["result"] == "NOT_APPLICABLE"
        assert r["risk"]["authorized_quantity"] is None
        before = broker.inspect(ctx.identity)
        assert b.broker().signal(req) == r and broker.inspect(ctx.identity) == before
        with transaction(broker.engine) as s:
            assert list(s.scalars(select(OrderRow))) == []
            d = s.scalar(select(DecisionRow))
            assert d.result.value == "NO_ORDER"
            assert s.scalar(select(RunRow)).status.value == "COMPLETED"
            receipt = s.scalar(select(BrokerReceipt))
            assert receipt.side is None
            assert (
                receipt.quantity == receipt.realized_pnl == 0
                and receipt.order_id is None
            )
        assert before["reconciliation"]["ok"]


@pytest.mark.parametrize("status", ["STOPPED", "PAUSED"])
def test_hold_respects_controls(status):
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = context(action="HOLD_CASH")
        start(broker, ctx)
        broker.set_status(ctx.identity, status, NOW)
        assert broker.signal(request(broker, ctx))["reason"] == "AGENT_NOT_RUNNING"


def held_context(broker, ctx, action="HOLD_POSITION"):
    buy(broker, ctx)
    midnight = ctx.effective_at.replace(hour=0) + timedelta(days=1)
    broker.value(obs_at(broker, ctx, midnight))
    return replay(at=ctx.effective_at + timedelta(days=1), action=action)


def test_hold_position_preserves_protection_and_records_intent():
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = replay()
        start(broker, ctx)
        held = held_context(broker, ctx)
        before = broker.inspect(ctx.identity)
        held = changed(held, quote=changed(held.quote, reference_price="57628.8"))
        r = broker.signal(request(broker, held))
        assert (
            r["status"] == "NO_ORDER" and r["protective_intent"]["condition_detected"]
        )
        after = broker.inspect(ctx.identity)
        assert before["protection"] == after["protection"]
        for f in ("quantity_btc", "cash", "average_entry_price"):
            assert before["portfolio"][f] == after["portfolio"][f]
        assert D(after["reconciliation"]["realized_pnl"]) == 0
        assert after["reconciliation"]["ok"]


@pytest.mark.parametrize(
    "invalid", ["missing_quote", "daily_lock", "incompatible", "bad_context"]
)
def test_invalid_held_hold_remains_rejected(invalid):
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = replay()
        start(broker, ctx)
        held = held_context(broker, ctx)
        if invalid == "missing_quote":
            held = changed(held, quote=None)
        elif invalid == "daily_lock":
            held = changed(held, quote=changed(held.quote, reference_price="50000"))
        elif invalid == "incompatible":
            held = changed(held, proposal=changed(held.proposal, action="HOLD_CASH"))
        else:
            held = changed(
                held,
                snapshot=changed(
                    held.snapshot,
                    candle_date=held.snapshot.candle_date - timedelta(days=1),
                ),
            )
        assert broker.signal(request(broker, held))["status"] == "REJECTED"


def interval(broker, ctx, high="65000", low="59000", op="60000"):
    beginning = ctx.effective_at.replace(hour=0) + timedelta(days=1)
    end = beginning + timedelta(days=1)
    candle = changed(
        ctx.candle,
        candle_date=beginning.date(),
        open_time=beginning,
        close_time=end,
        open=op,
        high=high,
        low=low,
        close="60000",
    )
    return obs_at(broker, ctx, end, candle=candle)


def test_live_ohlc_is_not_an_executable_fill():
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = context()
        start(broker, ctx)
        buy(broker, ctx)
        assert (
            broker.protect(interval(broker, ctx))["reason"]
            == "OHLC_EXECUTION_REQUIRES_REPLAY"
        )
        assert (
            broker.protect(observation(broker, ctx, "64832.4"))["status"] == "EXECUTED"
        )


@pytest.mark.parametrize("future_value", [False, True])
def test_old_interval_cannot_be_refreshed_after_clock_advances(future_value):
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = replay()
        start(broker, ctx)
        buy(broker, ctx)
        req = interval(broker, ctx)
        end = req.effective_at
        broker.value(obs_at(broker, ctx, end))
        if future_value:
            later = end + timedelta(hours=1)
            broker.value(obs_at(broker, ctx, later))
            req = changed(
                req,
                effective_at=later,
                observed_at=later,
                quote=changed(req.quote, acquired_at=later),
            )
        r = b.broker().protect(req)
        assert r["status"] == ("REJECTED" if future_value else "EXECUTED")
        if future_value:
            assert r["reason"] == "HISTORICAL_INTERVAL_SUPERSEDED"


def test_processed_no_hit_interval_recovers_and_cannot_repeat_new_event():
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = replay()
        start(broker, ctx)
        buy(broker, ctx)
        req = interval(broker, ctx, high="61000")
        result = broker.protect(req)
        assert result["reason"] == "NO_PROTECTIVE_CONDITION"
        recovered = b.broker()
        assert recovered.protect(req) == result
        assert (
            recovered.protect(changed(req, request_id=uuid4()))["reason"]
            == "INTERVAL_ALREADY_PROCESSED"
        )
        assert recovered.reconcile(ctx.identity)["ok"]


@pytest.mark.parametrize(
    "alteration", ["quote_close", "prior_value", "future", "control"]
)
def test_interval_requires_matching_financial_phase(alteration):
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = replay()
        start(broker, ctx)
        buy(broker, ctx)
        req = interval(broker, ctx)
        if alteration == "quote_close":
            req = changed(req, quote=changed(req.quote, reference_price="61000"))
        elif alteration == "prior_value":
            broker.value(obs_at(broker, ctx, req.effective_at, "61000"))
        elif alteration == "future":
            req = changed(req, effective_at=req.effective_at - timedelta(seconds=1))
        else:
            broker.set_status(
                ctx.identity, "RUNNING", req.candle.open_time + timedelta(hours=1)
            )
        assert broker.protect(req)["status"] == "REJECTED"


@pytest.mark.parametrize("kind", ["hold", "interval"])
def test_concurrent_new_paths_are_idempotent(kind):
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = context(action="HOLD_CASH") if kind == "hold" else replay()
        start(broker, ctx)
        if kind == "interval":
            buy(broker, ctx)
        req = request(broker, ctx) if kind == "hold" else interval(broker, ctx)
        workers = [b.broker(), b.broker()]
        gate = Barrier(2)

        def execute(i):
            gate.wait(timeout=10)
            return workers[i].signal(req) if kind == "hold" else workers[i].protect(req)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(execute, range(2)))
        assert results[0] == results[1]
        assert broker.reconcile(ctx.identity)["ok"]


@pytest.mark.parametrize(
    "table", ["decisions", "broker_receipts", "broker_clocks", "equity_snapshots"]
)
def test_no_order_and_cursor_roll_back_on_write_failure(table):
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = context(action="HOLD_CASH")
        start(broker, ctx)
        req = request(broker, ctx)
        before = broker.inspect(ctx.identity)

        def fail(conn, cursor, statement, params, execution_context, many):
            if statement.lower().startswith(
                ("insert into " + table, "update " + table)
            ):
                raise RuntimeError("injected no order failure")

        event.listen(broker.engine, "before_cursor_execute", fail)
        with pytest.raises(RuntimeError, match="injected"):
            broker.signal(req)
        event.remove(broker.engine, "before_cursor_execute", fail)
        assert broker.inspect(ctx.identity) == before
        assert broker.signal(req)["status"] == "NO_ORDER"


def test_temporal_corruption_blocks_without_repair():
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = replay()
        start(broker, ctx)
        buy(broker, ctx)
        with broker.engine.begin() as c:
            c.exec_driver_sql(
                "UPDATE broker_clocks SET processed_interval_end = ?",
                (ctx.effective_at.isoformat(),),
            )
        assert not b.broker().reconcile(ctx.identity)["ok"]


def test_distinct_events_cannot_consume_same_no_hit_interval():
    with controlled_simulation() as b:
        broker = b.broker()
        ctx = replay()
        start(broker, ctx)
        buy(broker, ctx)
        first = interval(broker, ctx, high="61000")
        requests = [first, changed(first, request_id=uuid4())]
        workers = [b.broker(), b.broker()]
        gate = Barrier(2)

        def execute(i):
            gate.wait(timeout=10)
            return workers[i].protect(requests[i])

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(execute, range(2)))
        assert {r["reason"] for r in results} == {
            "NO_PROTECTIVE_CONDITION",
            "INTERVAL_ALREADY_PROCESSED",
        }
        assert b.broker().reconcile(ctx.identity)["ok"]


@pytest.mark.parametrize("change", ["STOP", "VALUE"])
def test_committed_change_on_other_connection_invalidates_staged_execution(change):
    from threading import Event

    with controlled_simulation() as b:
        broker = b.broker()
        ctx = changed(context(), decision_at=NOW)
        start(broker, ctx)
        phase = broker.stage_decision(request(broker, changed(ctx, quote=None)))
        req = broker.bind_execution(phase, ctx.quote)
        changer, executor = b.broker(), b.broker()
        committed = Event()

        def mutate():
            if change == "STOP":
                changer.set_status(ctx.identity, "STOPPED", NOW)
            else:
                changer.value(observation(changer, ctx, seconds=0))
            committed.set()

        def execute():
            if not committed.wait(timeout=10):
                raise RuntimeError("commit synchronization timed out")
            return executor.signal(req)

        with ThreadPoolExecutor(max_workers=2) as pool:
            mutation = pool.submit(mutate)
            execution = pool.submit(execute)
            mutation.result()
            result = execution.result()
        assert result["reason"] == "EXECUTION_PHASE_INVALIDATED"
        assert D(broker.inspect(ctx.identity)["portfolio"]["quantity_btc"]) == 0


@pytest.mark.parametrize("field", ["quantity", "result"])
def test_no_order_receipt_corruption_is_detected(field):
    import json

    with controlled_simulation() as b:
        broker = b.broker()
        ctx = context(action="HOLD_CASH")
        start(broker, ctx)
        result = broker.signal(request(broker, ctx))
        assert result["status"] == "NO_ORDER"
        with broker.engine.begin() as c:
            if field == "quantity":
                c.exec_driver_sql("UPDATE broker_receipts SET quantity = '1'")
            else:
                result["risk"] = {**result["risk"], "authorized_quantity": "1"}
                c.exec_driver_sql(
                    "UPDATE broker_receipts SET result = ?", (json.dumps(result),)
                )
        assert not b.broker().reconcile(ctx.identity)["ok"]


def test_migration_seeds_conservative_clock_without_changing_old_finances():
    from alembic import command
    from alembic.config import Config

    from app.db.session import ROOT

    with controlled_simulation() as b:
        broker = b.broker()
        ctx = context()
        start(broker, ctx)
        with broker.engine.connect() as c:
            cfg = Config(str(ROOT / "backend/alembic.ini"))
            cfg.attributes["connection"] = c
            command.downgrade(cfg, "b01400000001")
            before = c.exec_driver_sql("SELECT * FROM portfolios").all()
            c.rollback()
            command.upgrade(cfg, "head")
            command.check(cfg)
            assert c.exec_driver_sql("SELECT * FROM portfolios").all() == before
            assert c.exec_driver_sql("PRAGMA integrity_check").scalar() == "ok"
            assert c.exec_driver_sql("PRAGMA foreign_key_check").all() == []
        assert broker.reconcile(ctx.identity)["ok"]


@pytest.mark.parametrize(
    "forecast,sma",
    [(0.0005, "60000"), (0.0005, "59999"), (0.0006, "60000"), (0.0006, "59999")],
)
def test_reference_predicate_matches_frozen_llm_context_without_editing_it(
    forecast, sma
):
    from app.forecasting.config import MODEL_VERSION
    from app.llm.context import DecisionContext
    from app.trading.signals import reference_action

    ctx = reference(context(), forecast, sma, "BUY")
    prediction = changed(ctx.prediction, model_version=MODEL_VERSION)
    frozen = DecisionContext(
        ctx.snapshot,
        prediction,
        changed(ctx.portfolio, updated_at=MIDNIGHT),
        ctx.decision_at,
    )
    assert (reference_action(prediction, ctx.snapshot, ctx.portfolio) == "BUY") == (
        frozen.reference()["signal"] == "LONG"
    )
