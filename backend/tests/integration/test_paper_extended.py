"""Replay clocks, OHLC conventions, boundaries, migrations and actual races."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import Barrier
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from paper_fixtures import MIDNIGHT, NOW, context
from sqlalchemy import event, select
from test_paper_broker import buy, changed, observation, reserve

from app.db.financial import BrokerDaily, BrokerPosition
from app.db.session import ROOT, transaction
from app.risk.config import load_policy
from app.risk.daily import start_day
from app.risk.types import ReplayTiming
from app.trading.boundary import controlled_simulation
from app.trading.contracts import SignalRequest
from app.trading.errors import SimulationError

D = Decimal


def replay(scenario="OFFICIAL", at=NOW - timedelta(days=10), action="BUY"):
    ctx = context(scenario, action)
    midnight = at.replace(hour=0, minute=0, second=0, microsecond=0)
    day = (midnight - timedelta(days=1)).date()
    identity = changed(ctx.identity, mode="HISTORICAL_REPLAY")
    return changed(
        ctx,
        identity=identity,
        portfolio=changed(ctx.portfolio, mode=identity.mode, updated_at=at),
        state=changed(ctx.state, mode=identity.mode, changed_at=midnight),
        effective_at=at,
        decision_at=at - timedelta(microseconds=1),
        candle=changed(
            ctx.candle,
            candle_date=day,
            open_time=midnight - timedelta(days=1),
            close_time=midnight,
        ),
        snapshot=changed(ctx.snapshot, candle_date=day),
        prediction=changed(
            ctx.prediction, observed_candle_date=day, target_date=at.date()
        ),
        proposal=changed(ctx.proposal, candle_date=day),
        quote=changed(ctx.quote, acquired_at=at),
        constraints=changed(ctx.constraints, acquired_at=at),
        daily=start_day(
            identity,
            "50000",
            midnight,
            "synthetic initial capital",
            load_policy(),
        ),
        replay_timing=ReplayTiming(
            data_cutoff=midnight, processed_at=datetime.now(UTC)
        ),
    )


def obs_at(broker, ctx, at, price="60000", **updates):
    req = observation(broker, ctx, price)
    return changed(
        req,
        effective_at=at,
        observed_at=at,
        quote=changed(req.quote, acquired_at=at),
        **updates,
    )


@pytest.mark.parametrize("scenario", ["OFFICIAL", "SENSITIVITY"])
@pytest.mark.parametrize("price", ["59000", "60000", "62000"])
def test_signal_sell_and_successive_position_cycles(scenario, price):
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), replay(scenario)
        midnight = ctx.effective_at.replace(hour=0)
        broker.initialize(ctx.identity, midnight)
        broker.set_status(ctx.identity, "RUNNING", ctx.effective_at)
        _, entry = buy(broker, ctx)
        next_midnight = midnight + timedelta(days=1)
        broker.value(obs_at(broker, ctx, next_midnight))
        sell = replay(scenario, at=ctx.effective_at + timedelta(days=1), action="SELL")
        sell = changed(sell, quote=changed(sell.quote, reference_price=price))
        req = SignalRequest(
            request_id=uuid4(),
            context=sell,
            run_id=reserve(broker, sell),
            origin="LLM_PROPOSAL",
        )
        result = broker.signal(req)
        assert result["status"] == "EXECUTED"
        q = D("0.205760") if scenario == "OFFICIAL" else D("0.200897")
        f = D(0) if scenario == "OFFICIAL" else D("0.0005")
        expected = q * D(price) * D("0.9995") * (1 - f) - D(entry["movement"]["flow"])
        assert D(result["realized_pnl"]) == expected
        assert (expected > 0) == (price == "62000")
        again = replay(scenario, at=ctx.effective_at + timedelta(days=2))
        _, result2 = buy(broker, again)
        assert result2["status"] == "EXECUTED"
        assert broker.reconcile(ctx.identity)["ok"]


@pytest.mark.parametrize(
    "op,high,low,origin,reference",
    [
        ("57000", "66000", "56000", "STOP_LOSS", "57000"),
        ("66000", "67000", "56000", "TAKE_PROFIT", "66000"),
        ("60000", "65000", "57000", "STOP_LOSS", "57628.8"),
        ("60000", "65000", "59000", "TAKE_PROFIT", "64832.4"),
        ("60000", "61000", "59000", None, None),
    ],
)
def test_full_ohlc_protective_conventions(op, high, low, origin, reference):
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), replay()
        broker.initialize(ctx.identity, ctx.effective_at.replace(hour=0))
        broker.set_status(ctx.identity, "RUNNING", ctx.effective_at)
        buy(broker, ctx)
        start = ctx.effective_at.replace(hour=0) + timedelta(days=1)
        end = start + timedelta(days=1)
        candle = changed(
            ctx.candle,
            candle_date=start.date(),
            open_time=start,
            close_time=end,
            open=op,
            high=high,
            low=low,
            close="60000",
        )
        req = obs_at(broker, ctx, end, candle=candle)
        result = broker.protect(req)
        if origin:
            assert result["status"] == "EXECUTED" and result["origin"] == origin
            assert D(result["movement"]["reference"]) == D(reference)
            assert D(result["movement"]["price"]) == D(reference) * D("0.9995")
        else:
            assert result["reason"] == "NO_PROTECTIVE_CONDITION"
        assert broker.reconcile(ctx.identity)["ok"]


def test_partial_ohlc_interval_rejected():
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), replay()
        broker.initialize(ctx.identity, ctx.effective_at.replace(hour=0))
        broker.set_status(ctx.identity, "RUNNING", ctx.effective_at)
        buy(broker, ctx)
        end = ctx.effective_at.replace(hour=0) + timedelta(days=1)
        candle = changed(
            ctx.candle,
            candle_date=ctx.effective_at.date(),
            open_time=ctx.effective_at.replace(hour=0),
            close_time=end,
            low="57000",
        )
        result = broker.protect(obs_at(broker, ctx, end, candle=candle))
        assert result["reason"] == "INCOMPLETE_POSITION_INTERVAL"


def test_missing_midnight_reference_and_exact_boundary_observation():
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), replay()
        broker.initialize(ctx.identity, ctx.effective_at.replace(hour=0))
        broker.set_status(ctx.identity, "RUNNING", ctx.effective_at)
        buy(broker, ctx)
        tomorrow = ctx.effective_at.replace(hour=0) + timedelta(days=1)
        assert (
            broker.value(obs_at(broker, ctx, tomorrow + timedelta(seconds=1)))["reason"]
            == "DAILY_REFERENCE_UNVERIFIED"
        )
        assert broker.value(obs_at(broker, ctx, tomorrow))["status"] == "VALUED"
        assert (
            broker.value(obs_at(broker, ctx, tomorrow + timedelta(seconds=2)))["status"]
            == "VALUED"
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("portfolio_id", UUID(int=99)),
        ("session_id", UUID(int=99)),
        ("scenario", "SENSITIVITY"),
        ("strategy", "LSTM_REFERENCE"),
        ("policy_hash", "0" * 64),
    ],
)
def test_cross_context_rejected(field, value):
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), context()
        broker.initialize(ctx.identity, MIDNIGHT)
        wrong = changed(ctx.identity, **{field: value})
        with pytest.raises(SimulationError, match="CONTEXT_MISMATCH"):
            broker.inspect(wrong)


@pytest.mark.parametrize(
    "mutation", ["missing", "quantity", "entry", "policy", "snapshot", "daily"]
)
def test_corruption_is_not_silently_repaired(mutation):
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), context()
        broker.initialize(ctx.identity, MIDNIGHT)
        broker.set_status(ctx.identity, "RUNNING", NOW)
        buy(broker, ctx)
        with transaction(broker.engine) as session:
            # Deliberate privileged tampering, outside supported application writes.
            from app.db.financial import _BROKER_WRITE

            session.info["broker_write"] = _BROKER_WRITE
            pos = session.scalar(select(BrokerPosition))
            if mutation == "missing":
                session.delete(pos)
            elif mutation in ("quantity", "entry", "policy"):
                data = dict(pos.protection)
                if mutation == "quantity":
                    data["quantity"] = "0.1"
                elif mutation == "entry":
                    data["entry_price"] = "60000"
                else:
                    data["identity"] = {**data["identity"], "policy_hash": "0" * 64}
                pos.protection = data
            elif mutation == "snapshot":
                from app.db.models import SnapshotRow

                row = session.scalar(select(SnapshotRow))
                row.equity = D(1)
            else:
                row = session.scalar(select(BrokerDaily))
                row.evidence = {**row.evidence, "loss": "100"}
        assert not boundary.broker().reconcile(ctx.identity)["ok"]


def test_signal_and_protection_race_has_one_close():
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), replay()
        broker.initialize(ctx.identity, ctx.effective_at.replace(hour=0))
        broker.set_status(ctx.identity, "RUNNING", ctx.effective_at)
        buy(broker, ctx)
        tomorrow = ctx.effective_at.replace(hour=0) + timedelta(days=1)
        broker.value(obs_at(broker, ctx, tomorrow))
        sell = replay(at=ctx.effective_at + timedelta(days=1), action="SELL")
        sell = changed(sell, quote=changed(sell.quote, reference_price="64832.4"))
        signal = SignalRequest(
            request_id=uuid4(),
            context=sell,
            run_id=reserve(broker, sell),
            origin="LLM_PROPOSAL",
        )
        protective = obs_at(broker, ctx, sell.effective_at, "64832.4")
        workers = [boundary.broker(), boundary.broker()]
        gate = Barrier(2)

        def execute(i):
            gate.wait(timeout=10)
            return (
                workers[i].signal(signal) if i == 0 else workers[i].protect(protective)
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(execute, range(2)))
        assert sorted(r["status"] for r in results) == ["EXECUTED", "REJECTED"]
        assert broker.reconcile(ctx.identity)["ok"]


def test_outer_transaction_can_catch_failure_without_partial_writes():
    with controlled_simulation() as boundary:
        broker, ctx = boundary.broker(), context()
        broker.initialize(ctx.identity, MIDNIGHT)
        broker.set_status(ctx.identity, "RUNNING", NOW)
        req = SignalRequest(
            request_id=uuid4(),
            context=ctx,
            run_id=reserve(broker, ctx),
            origin="LLM_PROPOSAL",
        )

        def fail(conn, cursor, statement, params, execution_context, many):
            if statement.lower().startswith("insert into broker_positions"):
                raise RuntimeError("injected")

        event.listen(broker.engine, "before_cursor_execute", fail)
        with transaction(broker.engine) as session:
            with pytest.raises(RuntimeError, match="injected"):
                broker._dispatch(session, req, protective=False, valuation=False)
        event.remove(broker.engine, "before_cursor_execute", fail)
        assert D(broker.inspect(ctx.identity)["portfolio"]["cash"]) == 50000
        assert broker.reconcile(ctx.identity)["ok"]


def test_migration_preserves_old_data_and_roundtrip():
    with controlled_simulation() as boundary:
        with boundary.engine.connect() as connection:
            cfg = Config(str(ROOT / "backend/alembic.ini"))
            cfg.attributes["connection"] = connection
            command.downgrade(cfg, "e958db89272a")
            connection.exec_driver_sql(
                "INSERT INTO sessions(session_id,mode,created_at,label) "
                "VALUES (?,?,?,?)",
                (
                    str(uuid4()),
                    "LIVE_PAPER",
                    "2026-11-20T00:00:00.000000Z",
                    "old synthetic record",
                ),
            )
            connection.commit()
            before = connection.exec_driver_sql("SELECT * FROM sessions").all()
            connection.rollback()
            command.upgrade(cfg, "head")
            command.check(cfg)
            assert connection.exec_driver_sql("SELECT * FROM sessions").all() == before
            assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == []
            connection.rollback()
            command.downgrade(cfg, "e958db89272a")
            command.upgrade(cfg, "head")
            assert connection.exec_driver_sql("PRAGMA integrity_check").scalar() == "ok"
