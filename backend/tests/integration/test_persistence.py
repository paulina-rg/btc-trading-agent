"""Solo datos sintéticos; todas las bases son temporales reales en disco."""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, localcontext
from pathlib import Path
from threading import Barrier
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import event, inspect, select, text
from sqlalchemy.exc import IntegrityError, OperationalError

from app.db.base import Base
from app.db.finalization import finalize
from app.db.models import ExecutionSession, PortfolioRow, RunRow
from app.db.repositories import (
    CandleConflict,
    ContextConflict,
    ContextRepository,
    DuplicateCycle,
    EvidenceRepository,
    MarketRepository,
    RunRepository,
    SessionRecord,
    values,
)
from app.db.session import ROOT, DatabaseSettings, make_engine, transaction
from app.db.types import ExactDecimal, FiniteFloat, UTCInstant, UUIDText
from app.schemas.agent import AgentRun, AgentState
from app.schemas.common import ExecutionMode
from app.schemas.decision import AgentDecision
from app.schemas.events import ErrorEvent
from app.schemas.market import MarketCandle
from app.schemas.portfolio import EquitySnapshot, Portfolio
from app.schemas.prediction import Prediction
from app.schemas.trading import PaperOrder

NOW = datetime(2025, 1, 3, 12, 0, 0, 123456, tzinfo=UTC)
DAY = date(2025, 1, 1)


def configuration():
    return Config(str(ROOT / "backend/alembic.ini"))


@pytest.fixture
def database(tmp_path, monkeypatch):
    path = tmp_path / "synthetic.sqlite3"
    monkeypatch.setenv("SQLITE_PATH", str(path))
    command.upgrade(configuration(), "head")
    engine = make_engine(DatabaseSettings(sqlite_path=path))
    yield engine
    engine.dispose()


def portfolio(identity=None, mode="LIVE_PAPER"):
    return Portfolio(
        portfolio_id=identity or uuid4(),
        mode=mode,
        strategy="LLM_AGENT",
        base_currency="BTC",
        quote_currency="USDT",
        initial_capital="50000",
        cash="50000",
        quantity_btc="0",
        equity="50000",
        updated_at=NOW,
    )


def bought(account):
    return Portfolio.model_validate(
        account.model_dump()
        | {
            "cash": "49900",
            "quantity_btc": "1",
            "equity": None,
            "valuation_price": None,
            "average_entry_price": "100",
        }
    )


def seed(engine, mode="LIVE_PAPER"):
    context = SessionRecord(uuid4(), ExecutionMode(mode), NOW, "synthetic")
    account = portfolio(mode=mode)
    with transaction(engine) as session:
        repository = ContextRepository(session)
        repository.create_session(context)
        repository.save_portfolio(account, context.session_id)
        MarketRepository(session).put_candle(candle())
    return context, account


def candle():
    return MarketCandle(
        symbol="BTCUSDT",
        interval="1d",
        candle_date=DAY,
        open_time=datetime(2025, 1, 1, tzinfo=UTC),
        close_time=datetime(2025, 1, 2, tzinfo=UTC),
        open="100",
        high="110",
        low="90",
        close="105",
        volume_base="2",
    )


def run(context, account, day=DAY):
    return AgentRun(
        run_id=uuid4(),
        session_id=context.session_id,
        portfolio_id=account.portfolio_id,
        symbol="BTCUSDT",
        mode=account.mode,
        candle_date=day,
        status="IN_PROGRESS",
        started_at=NOW,
        simulated_at=NOW if account.mode == "HISTORICAL_REPLAY" else None,
    )


def completion(attempt, result="NO_ORDER"):
    decision_id, order_id = uuid4(), uuid4()
    executed = result == "EXECUTED"
    rejected = result == "REJECTED"
    decision = AgentDecision(
        decision_id=decision_id,
        run_id=attempt.run_id,
        portfolio_id=attempt.portfolio_id,
        candle_date=DAY,
        mode=attempt.mode,
        action="BUY" if executed or rejected else "HOLD_CASH",
        risk={
            "result": "APPROVED"
            if executed
            else "REJECTED"
            if rejected
            else "NOT_APPLICABLE",
            "authorized_quantity": "1" if executed else None,
            "detail": "synthetic rejection" if rejected else None,
            "validated_at": NOW,
        },
        llm_proposal={
            "action": "BUY" if executed or rejected else "HOLD_CASH",
            "symbol": "BTCUSDT",
            "candle_date": DAY,
            "reason": "synthetic",
        },
        result=result,
        order_id=order_id if executed else None,
        decided_at=NOW,
        recorded_at=NOW,
    )
    finished = AgentRun.model_validate(
        attempt.model_dump()
        | {
            "status": "COMPLETED",
            "decision_id": decision_id,
            "finished_at": NOW,
            "candle_date": DAY,
        }
    )
    order = (
        None
        if not executed
        else PaperOrder(
            order_id=order_id,
            decision_id=decision_id,
            portfolio_id=attempt.portfolio_id,
            symbol="BTCUSDT",
            side="BUY",
            quantity_btc="1",
            execution_price="100",
            gross_amount="100",
            commission="0",
            executed_at=NOW,
            candle_date=DAY,
            mode=attempt.mode,
        )
    )
    return finished, decision, order


@pytest.mark.parametrize(
    "number,expected",
    [
        ("1.000", "1"),
        ("0.000", "0"),
        ("-0", "0"),
        ("1E+3", "1000"),
        ("0.0000100", "0.00001"),
        (
            "123456789012345678901234567890.123456789012345678900",
            "123456789012345678901234567890.1234567890123456789",
        ),
        (None, None),
    ],
)
def test_decimal_canonical_without_context_rounding(database, number, expected):
    codec = ExactDecimal()
    with localcontext() as context:
        context.prec = 3
        encoded = codec.process_bind_param(number, None)
    assert encoded == expected
    assert codec.process_result_value(encoded, None) == (
        None if number is None else Decimal(number)
    )
    if number is not None:
        with transaction(database) as session:
            session.execute(text("CREATE TABLE exact_probe (amount TEXT)"))
            session.execute(
                text("INSERT INTO exact_probe VALUES (:v)").bindparams(
                    __import__("sqlalchemy").bindparam("v", type_=ExactDecimal())
                ),
                {"v": number},
            )
            assert (
                session.execute(text("SELECT amount FROM exact_probe")).scalar()
                == expected
            )


@pytest.mark.parametrize(
    "bad",
    [
        float("nan"),
        float("inf"),
        1.1,
        True,
        "NaN",
        "Infinity",
        Decimal("-Infinity"),
        object(),
    ],
)
def test_invalid_decimal(bad):
    with pytest.raises((ValueError, TypeError)):
        ExactDecimal().process_bind_param(bad, None)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf"), True])
def test_invalid_float(bad):
    with pytest.raises(ValueError):
        FiniteFloat().process_bind_param(bad, None)


def test_type_codecs():
    identity = uuid4()
    codec = UUIDText()
    assert codec.process_bind_param(identity, None) == str(identity)
    assert codec.process_result_value(str(identity), None) == identity
    instant = UTCInstant()
    assert (
        instant.process_result_value(instant.process_bind_param(NOW, None), None) == NOW
    )
    assert instant.process_bind_param(NOW, None).endswith(".123456+00:00")
    with pytest.raises(ValueError):
        instant.process_bind_param(NOW.replace(tzinfo=None), None)


def test_configuration_and_import_without_database(tmp_path, monkeypatch):
    monkeypatch.delenv("SQLITE_PATH", raising=False)
    monkeypatch.chdir(tmp_path)
    assert DatabaseSettings().path == ROOT / "data/runtime/agent.sqlite3"
    path = tmp_path / "not-created.sqlite3"
    environment = os.environ.copy() | {
        "SQLITE_PATH": str(path),
        "PYTHONPATH": str(ROOT / "backend"),
    }
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import app.db.models, app.db.session; "
            "import app.db.repositories, app.db.finalization",
        ],
        env=environment,
        check=True,
        cwd=tmp_path,
    )
    assert not path.exists()
    assert DatabaseSettings(sqlite_path=path).path == path


def test_migrations_and_pragmas(database):
    command.upgrade(configuration(), "head")
    command.check(configuration())
    command.current(configuration(), check_heads=True)
    assert set(inspect(database).get_table_names()) == set(Base.metadata.tables) | {
        "alembic_version"
    }
    with database.connect() as first, database.connect() as second:
        for connection in (first, second):
            assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
            assert connection.exec_driver_sql("PRAGMA busy_timeout").scalar() == 5000
            assert connection.exec_driver_sql("PRAGMA synchronous").scalar() == 2
            assert (
                connection.exec_driver_sql("PRAGMA journal_mode").scalar() == "delete"
            )
            assert connection.exec_driver_sql("PRAGMA integrity_check").scalar() == "ok"
            assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == []
            connection.rollback()
    command.downgrade(configuration(), "base")
    assert inspect(database).get_table_names() == ["alembic_version"]
    command.upgrade(configuration(), "head")
    command.check(configuration())


def test_candle_and_prediction_roundtrip(database):
    item = candle()
    prediction = Prediction(
        prediction_id=uuid4(),
        symbol="BTCUSDT",
        observed_candle_date=DAY,
        target_date=DAY + timedelta(days=1),
        predicted_return=0.01,
        model_version="synthetic-v1",
        generated_at=NOW,
        seed_predictions={"seed_101": 0.1, "seed_202": 0.2, "seed_303": 0.3},
    )
    with transaction(database) as session:
        repo = MarketRepository(session)
        assert repo.put_candle(item)
        assert not repo.put_candle(item)
        with pytest.raises(CandleConflict):
            repo.put_candle(
                MarketCandle.model_validate(item.model_dump() | {"close": "106"})
            )
        repo.save_prediction(prediction)
        assert repo.candles() == [item]
        assert repo.predictions() == [prediction]
        assert repo.get_prediction(prediction.prediction_id) == prediction


@pytest.mark.parametrize(
    "kind", ["session_mode", "run_session", "prediction", "snapshot", "event"]
)
def test_incompatible_or_missing_references(database, kind):
    context, account = seed(database)
    with pytest.raises((ContextConflict, IntegrityError)):
        with transaction(database) as session:
            if kind == "session_mode":
                ContextRepository(session).save_portfolio(
                    portfolio(mode="HISTORICAL_REPLAY"), context.session_id
                )
            elif kind == "run_session":
                item = run(context, account)
                session.add(
                    RunRow(**(values(item, ("decision_id",)) | {"session_id": uuid4()}))
                )
                session.flush()
            elif kind == "prediction":
                MarketRepository(session).save_prediction(
                    Prediction(
                        prediction_id=uuid4(),
                        symbol="BTCUSDT",
                        observed_candle_date=DAY + timedelta(days=10),
                        target_date=DAY + timedelta(days=11),
                        predicted_return=0.1,
                        model_version="synthetic",
                        generated_at=NOW,
                    )
                )
            elif kind == "snapshot":
                EvidenceRepository(session).save_snapshot(
                    EquitySnapshot(
                        equity_snapshot_id=uuid4(),
                        portfolio_id=uuid4(),
                        mode="LIVE_PAPER",
                        valued_at=NOW,
                        recorded_at=NOW,
                        cash="1",
                        quantity_btc="0",
                        equity="1",
                    )
                )
            else:
                EvidenceRepository(session).save_event(
                    ErrorEvent(
                        event_id=uuid4(),
                        code="INTERNAL_FAILURE",
                        severity="ERROR",
                        component="synthetic",
                        message="safe synthetic failure",
                        timestamp=NOW,
                        run_id=uuid4(),
                    )
                )


@pytest.mark.parametrize("day", [DAY, None])
def test_real_concurrent_reservations(database, day):
    context, account = seed(database)
    barrier = Barrier(2)

    def reserve():
        barrier.wait(timeout=5)
        try:
            with transaction(database) as session:
                RunRepository(session).reserve(run(context, account, day))
            return "reserved"
        except DuplicateCycle:
            return "duplicate"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: reserve(), range(2)))
    assert sorted(outcomes) == ["duplicate", "reserved"]
    with transaction(database) as session:
        assert len(RunRepository(session).pending_reconciliation()) == 1


@pytest.mark.parametrize("status", ["FAILED", "CANCELLED"])
def test_retry_keeps_previous_attempt(database, status):
    context, account = seed(database)
    first = run(context, account)
    with transaction(database) as session:
        repo = RunRepository(session)
        repo.reserve(first)
        repo.finish_attempt(
            AgentRun.model_validate(
                first.model_dump() | {"status": status, "finished_at": NOW}
            )
        )
        repo.reserve(run(context, account))
        assert len(repo.history(account.portfolio_id)) == 2


@pytest.mark.parametrize("result", ["NO_ORDER", "REJECTED", "EXECUTED"])
def test_completion_and_restart(database, result):
    context, account = seed(database)
    attempt = run(context, account)
    state = AgentState(
        status="PAUSED",
        mode="LIVE_PAPER",
        session_id=context.session_id,
        portfolio_id=account.portfolio_id,
        changed_at=NOW,
    )
    snapshot = EquitySnapshot(
        equity_snapshot_id=uuid4(),
        portfolio_id=account.portfolio_id,
        mode=account.mode,
        valued_at=NOW,
        recorded_at=NOW,
        cash="50000",
        quantity_btc="0",
        equity="50000",
    )
    error = ErrorEvent(
        event_id=uuid4(),
        code="BACKEND_RESTARTED",
        severity="INFO",
        component="synthetic",
        message="synthetic event",
        timestamp=NOW,
    )
    with transaction(database) as session:
        ContextRepository(session).save_state(state)
        MarketRepository(session).put_candle(candle())
        EvidenceRepository(session).save_event(error)
        RunRepository(session).reserve(attempt)
    finished, decision, order = completion(attempt, result)
    if result == "EXECUTED":
        account = bought(account)
        snapshot = EquitySnapshot.model_validate(
            snapshot.model_dump()
            | {
                field: getattr(account, field)
                for field in ("cash", "quantity_btc", "valuation_price", "equity")
            }
        )
    finalize(database, finished, decision, order, account, snapshot)
    with pytest.raises(ContextConflict):
        finalize(database, finished, decision, order, account, snapshot)
    path = Path(database.url.database)
    database.dispose()
    reopened = make_engine(DatabaseSettings(sqlite_path=path))
    try:
        with transaction(reopened) as session:
            contexts, evidence = ContextRepository(session), EvidenceRepository(session)
            assert contexts.get_session(context.session_id) == context
            assert contexts.get_portfolio(account.portfolio_id) == account
            assert contexts.get_state() == state
            assert MarketRepository(session).candles() == [candle()]
            assert evidence.get_decision(decision.decision_id) == decision
            assert evidence.decisions(account.portfolio_id) == [decision]
            assert evidence.orders(account.portfolio_id) == (
                [] if order is None else [order]
            )
            assert evidence.snapshots(account.portfolio_id) == [snapshot]
            assert evidence.events() == [error]
            assert RunRepository(session).get(attempt.run_id) == finished
            with pytest.raises(DuplicateCycle):
                RunRepository(session).reserve(run(context, account))
    finally:
        reopened.dispose()


@pytest.mark.parametrize(
    "failure_table", ["paper_orders", "portfolios", "equity_snapshots", "agent_runs"]
)
def test_induced_failure_rolls_back_every_write(database, failure_table):
    context, account = seed(database)
    attempt = run(context, account)
    with transaction(database) as session:
        RunRepository(session).reserve(attempt)
    finished, decision, order = completion(attempt, "EXECUTED")
    updated = Portfolio.model_validate(
        account.model_dump() | {"cash": "49900", "quantity_btc": "1", "equity": None}
    )
    snapshot = EquitySnapshot(
        equity_snapshot_id=uuid4(),
        portfolio_id=account.portfolio_id,
        mode=account.mode,
        valued_at=NOW,
        recorded_at=NOW,
        cash="49900",
        quantity_btc="1",
    )

    def fail(connection, cursor, statement, parameters, context, many):
        if statement.startswith(
            (f"INSERT INTO {failure_table}", f"UPDATE {failure_table}")
        ):
            raise RuntimeError("induced synthetic write failure")

    event.listen(database, "before_cursor_execute", fail)
    try:
        with pytest.raises(RuntimeError, match="induced"):
            finalize(database, finished, decision, order, updated, snapshot)
    finally:
        event.remove(database, "before_cursor_execute", fail)
    with transaction(database) as session:
        evidence = EvidenceRepository(session)
        assert evidence.decisions(account.portfolio_id) == []
        assert evidence.orders(account.portfolio_id) == []
        assert evidence.snapshots(account.portfolio_id) == []
        assert ContextRepository(session).get_portfolio(account.portfolio_id) == account
        assert RunRepository(session).get(attempt.run_id) == attempt


@pytest.mark.parametrize(
    "mismatch",
    [
        "quantity",
        "side",
        "portfolio",
        "date",
        "missing_order",
        "decision",
        "prediction",
    ],
)
def test_finalization_rejects_incompatible_evidence(database, mismatch):
    context, account = seed(database)
    attempt = run(context, account)
    with transaction(database) as session:
        RunRepository(session).reserve(attempt)
    finished, decision, order = completion(attempt, "EXECUTED")
    if mismatch in ("quantity", "side", "portfolio", "date"):
        change = {
            "quantity": {"quantity_btc": "2"},
            "side": {"side": "SELL"},
            "portfolio": {"portfolio_id": uuid4()},
            "date": {"candle_date": DAY + timedelta(days=1)},
        }[mismatch]
        order = PaperOrder.model_validate(order.model_dump() | change)
    elif mismatch == "missing_order":
        order = None
    elif mismatch == "decision":
        decision = AgentDecision.model_validate(
            decision.model_dump() | {"portfolio_id": uuid4()}
        )
    else:
        decision = AgentDecision.model_validate(
            decision.model_dump() | {"prediction_id": uuid4()}
        )
    with pytest.raises(ContextConflict):
        finalize(database, finished, decision, order, bought(account))
    with transaction(database) as session:
        assert EvidenceRepository(session).decisions(account.portfolio_id) == []


def test_isolation_between_portfolios_sessions_and_modes(database):
    first_context, first = seed(database)
    second_context, second = seed(database, "HISTORICAL_REPLAY")
    third = portfolio()
    with transaction(database) as session:
        ContextRepository(session).save_portfolio(third, first_context.session_id)
        for context, account in (
            (first_context, first),
            (second_context, second),
            (first_context, third),
        ):
            RunRepository(session).reserve(run(context, account))
        assert len(RunRepository(session).pending_reconciliation()) == 3


def test_savepoint_and_transactional_ddl(database):
    with pytest.raises(RuntimeError):
        with transaction(database) as session:
            session.execute(text("CREATE TABLE rolled_back (id INTEGER)"))
            raise RuntimeError("rollback")
    assert "rolled_back" not in inspect(database).get_table_names()
    with pytest.raises(RuntimeError):
        with transaction(database) as session:
            with session.begin_nested():
                ContextRepository(session).create_session(
                    SessionRecord(uuid4(), ExecutionMode.LIVE_PAPER, NOW)
                )
            raise RuntimeError("outer rollback after savepoint release")
    with transaction(database) as session:
        assert session.scalars(select(ExecutionSession)).all() == []


def test_nonduplicate_integrity_error_is_not_misclassified(database):
    context, account = seed(database)
    attempt = run(context, account)
    invalid = AgentRun.model_validate(attempt.model_dump() | {"portfolio_id": uuid4()})
    with pytest.raises(IntegrityError):
        with transaction(database) as session:
            RunRepository(session).reserve(invalid)


def test_pending_reconciliation_survives_restart(database):
    context, account = seed(database)
    attempt = run(context, account, None)
    with transaction(database) as session:
        RunRepository(session).reserve(attempt)
    database.dispose()
    reopened = make_engine(DatabaseSettings(sqlite_path=Path(database.url.database)))
    try:
        with transaction(reopened) as session:
            assert RunRepository(session).pending_reconciliation() == [attempt]
            with pytest.raises(DuplicateCycle):
                RunRepository(session).reserve(run(context, account))
        with transaction(reopened) as session:
            assert RunRepository(session).get(attempt.run_id) == attempt
    finally:
        reopened.dispose()


@pytest.mark.parametrize("result", ["NO_ORDER", "REJECTED"])
def test_nonexecuted_decision_rejects_order(database, result):
    context, account = seed(database)
    attempt = run(context, account)
    with transaction(database) as session:
        RunRepository(session).reserve(attempt)
    finished, decision, _ = completion(attempt, result)
    _, _, unrelated_order = completion(attempt, "EXECUTED")
    with pytest.raises(ContextConflict):
        finalize(database, finished, decision, unrelated_order)


@pytest.mark.parametrize(
    "table,fields",
    [
        ("portfolios", "session_id"),
        ("agent_runs", "portfolio_id"),
        ("decisions", "run_id"),
        ("decisions", "portfolio_id"),
        ("paper_orders", "decision_id"),
        ("paper_orders", "portfolio_id"),
        ("equity_snapshots", "portfolio_id"),
        ("error_events", "session_id"),
        ("error_events", "run_id"),
        ("error_events", "decision_id"),
        ("error_events", "order_id"),
    ],
)
def test_sqlite_foreign_keys_reject_missing_references(database, table, fields):
    context, account = seed(database)
    attempt = run(context, account)
    with transaction(database) as session:
        RunRepository(session).reserve(attempt)
    finished, decision, order = completion(attempt, "EXECUTED")
    snapshot = EquitySnapshot(
        equity_snapshot_id=uuid4(),
        portfolio_id=account.portfolio_id,
        mode=account.mode,
        valued_at=NOW,
        recorded_at=NOW,
        cash="49900",
        quantity_btc="1",
        equity=None,
    )
    finalize(database, finished, decision, order, bought(account), snapshot)
    event_record = ErrorEvent(
        event_id=uuid4(),
        code="INTERNAL_FAILURE",
        severity="ERROR",
        component="synthetic",
        message="safe",
        timestamp=NOW,
        session_id=context.session_id,
        portfolio_id=account.portfolio_id,
        run_id=attempt.run_id,
        decision_id=decision.decision_id,
        order_id=order.order_id,
    )
    with transaction(database) as session:
        EvidenceRepository(session).save_event(event_record)
    # Identificadores SQL provienen exclusivamente de esta lista estática de prueba.
    with pytest.raises(IntegrityError):
        with database.begin() as connection:
            connection.exec_driver_sql(
                f"UPDATE {table} SET {fields} = ?", (str(uuid4()),)
            )


def test_sqlite_mode_and_evidence_uniqueness(database):
    context, account = seed(database)
    with pytest.raises(IntegrityError):
        with transaction(database) as session:
            session.add(
                PortfolioRow(
                    **(
                        values(portfolio(mode="HISTORICAL_REPLAY"))
                        | {"session_id": context.session_id}
                    )
                )
            )
            session.flush()
    attempt = run(context, account)
    with transaction(database) as session:
        RunRepository(session).reserve(attempt)
    finished, decision, order = completion(attempt, "EXECUTED")
    finalize(database, finished, decision, order, bought(account))
    with pytest.raises(IntegrityError):
        with database.begin() as connection:
            connection.exec_driver_sql(
                "INSERT INTO decisions SELECT ?, run_id, portfolio_id, candle_date, "
                "mode, prediction_id, llm_proposal, action, risk, result, decided_at, "
                "recorded_at FROM decisions",
                (str(uuid4()),),
            )
    with pytest.raises(IntegrityError):
        with database.begin() as connection:
            connection.exec_driver_sql(
                "INSERT INTO paper_orders SELECT ?, decision_id, portfolio_id, symbol, "
                "side, quantity_btc, execution_price, gross_amount, commission, "
                "slippage_cost, executed_at, candle_date, mode FROM paper_orders",
                (str(uuid4()),),
            )


def test_read_histories_have_stable_uuid_tiebreakers(database):
    context, account = seed(database)
    identifiers = [UUID(int=3), UUID(int=1), UUID(int=2)]
    with transaction(database) as session:
        for identity in identifiers:
            EvidenceRepository(session).save_event(
                ErrorEvent(
                    event_id=identity,
                    code="INTERNAL_FAILURE",
                    severity="INFO",
                    component="synthetic",
                    message="safe",
                    timestamp=NOW,
                )
            )
            EvidenceRepository(session).save_snapshot(
                EquitySnapshot(
                    equity_snapshot_id=identity,
                    portfolio_id=account.portfolio_id,
                    mode=account.mode,
                    valued_at=NOW,
                    recorded_at=NOW,
                    cash="50000",
                    quantity_btc="0",
                    equity="50000",
                )
            )
        assert [
            item.event_id for item in EvidenceRepository(session).events()
        ] == sorted(identifiers)
        assert [
            item.equity_snapshot_id
            for item in EvidenceRepository(session).snapshots(account.portfolio_id)
        ] == sorted(identifiers)


def test_bounded_lock_timeout(database):
    competing = make_engine(
        DatabaseSettings(
            sqlite_path=Path(database.url.database), sqlite_busy_timeout_ms=25
        )
    )
    try:
        with database.begin():
            with pytest.raises(OperationalError, match="locked"):
                with competing.begin():
                    pass
    finally:
        competing.dispose()


def test_prediction_context_and_nested_recovery(database):
    context, account = seed(database)
    prediction = Prediction(
        prediction_id=uuid4(),
        symbol="BTCUSDT",
        observed_candle_date=DAY,
        target_date=DAY + timedelta(days=1),
        predicted_return=-0.02,
        model_version="synthetic",
        generated_at=NOW,
        inference_ms=7,
        seed_predictions={"seed_101": 0.1, "seed_202": None, "seed_303": -0.1},
    )
    attempt = run(context, account)
    with transaction(database) as session:
        MarketRepository(session).save_prediction(prediction)
        RunRepository(session).reserve(attempt)
    finished, decision, order = completion(attempt, "EXECUTED")
    decision = AgentDecision.model_validate(
        decision.model_dump() | {"prediction_id": prediction.prediction_id}
    )
    finalize(database, finished, decision, order, bought(account))
    database.dispose()
    with transaction(database) as session:
        assert (
            MarketRepository(session).get_prediction(prediction.prediction_id)
            == prediction
        )
        assert (
            EvidenceRepository(session).get_decision(decision.decision_id) == decision
        )


def test_completion_collision_after_unknown_candle_rolls_back(database):
    context, account = seed(database)
    attempt = run(context, account)
    with transaction(database) as session:
        RunRepository(session).reserve(attempt)
    finalize(database, *completion(attempt))
    retry = run(context, account, None)
    with transaction(database) as session:
        RunRepository(session).reserve(retry)
    finished, decision, order = completion(retry, "EXECUTED")
    finished = AgentRun.model_validate(finished.model_dump() | {"candle_date": DAY})
    with pytest.raises(IntegrityError):
        finalize(database, finished, decision, order, bought(account))
    with transaction(database) as session:
        assert len(EvidenceRepository(session).decisions(account.portfolio_id)) == 1
        assert EvidenceRepository(session).orders(account.portfolio_id) == []
        assert RunRepository(session).get(retry.run_id) == retry


def test_concurrent_completion_commits_once(database):
    context, account = seed(database)
    attempt = run(context, account)
    with transaction(database) as session:
        RunRepository(session).reserve(attempt)
    finished, decision, order = completion(attempt, "EXECUTED")
    barrier = Barrier(2)

    def finish():
        barrier.wait(timeout=5)
        try:
            finalize(database, finished, decision, order, bought(account))
            return "completed"
        except ContextConflict:
            return "conflict"

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: finish(), range(2))) == [
            "completed",
            "conflict",
        ]
    with transaction(database) as session:
        assert len(EvidenceRepository(session).orders(account.portfolio_id)) == 1


def test_different_dates_still_exclude_active_portfolio(database):
    context, account = seed(database)
    with transaction(database) as session:
        RunRepository(session).reserve(run(context, account))
        with pytest.raises(DuplicateCycle):
            RunRepository(session).reserve(
                run(context, account, DAY + timedelta(days=1))
            )


def test_exact_orm_money_and_optional_values(database):
    item = MarketCandle.model_validate(
        candle().model_dump()
        | {
            "volume_base": "123456789012345678901234567890.1234567890123456789012345",
            "volume_quote": "0",
        }
    )
    with transaction(database) as session:
        MarketRepository(session).put_candle(item)
    database.dispose()
    with transaction(database) as session, localcontext() as context:
        context.prec = 2
        restored = MarketRepository(session).candles()[0]
        assert restored == item
        assert isinstance(restored.volume_base, Decimal)


def test_benchmark_without_llm_and_replay_clocks(database):
    context, account = seed(database, "HISTORICAL_REPLAY")
    attempt = run(context, account)
    with transaction(database) as session:
        RunRepository(session).reserve(attempt)
    finished, decision, order = completion(attempt)
    decision = AgentDecision.model_validate(
        decision.model_dump()
        | {"llm_proposal": None, "decided_at": NOW + timedelta(days=100)}
    )
    finalize(database, finished, decision, order, account)
    with transaction(database) as session:
        assert (
            EvidenceRepository(session).get_decision(decision.decision_id) == decision
        )


def test_missing_candle_cannot_complete(database):
    context, account = seed(database)
    attempt = run(context, account, DAY + timedelta(days=1))
    with transaction(database) as session:
        RunRepository(session).reserve(attempt)
    finished, decision, _ = completion(attempt)
    finished = AgentRun.model_validate(
        finished.model_dump() | {"candle_date": attempt.candle_date}
    )
    decision = AgentDecision.model_validate(
        decision.model_dump()
        | {"candle_date": attempt.candle_date, "llm_proposal": None}
    )
    with pytest.raises(ContextConflict, match="market_candles"):
        finalize(database, finished, decision)


def test_no_automatic_rows_and_initial_state(database):
    with transaction(database) as session:
        assert ContextRepository(session).get_state() is None
        assert session.scalars(select(ExecutionSession)).all() == []
        assert session.scalars(select(PortfolioRow)).all() == []


def test_nested_finalization_failure_can_be_caught_safely(database):
    from app.db.finalization import finalize_in_session

    context, account = seed(database)
    attempt = run(context, account)
    with transaction(database) as session:
        RunRepository(session).reserve(attempt)
    finished, decision, order = completion(attempt, "EXECUTED")

    def fail(connection, cursor, statement, parameters, context, many):
        if statement.startswith("INSERT INTO paper_orders"):
            raise RuntimeError("synthetic failure")

    event.listen(database, "before_cursor_execute", fail)
    try:
        with transaction(database) as session:
            with pytest.raises(RuntimeError):
                finalize_in_session(session, finished, decision, order, bought(account))
            assert EvidenceRepository(session).decisions(account.portfolio_id) == []
            assert RunRepository(session).get(attempt.run_id) == attempt
    finally:
        event.remove(database, "before_cursor_execute", fail)


def terminal(attempt, status, with_decision=True):
    finished, decision, _ = completion(attempt)
    decision = AgentDecision.model_validate(
        decision.model_dump()
        | {"result": status, "action": None, "risk": None, "llm_proposal": None}
    )
    finished = AgentRun.model_validate(
        finished.model_dump()
        | {
            "status": status,
            "decision_id": decision.decision_id if with_decision else None,
            "candle_date": attempt.candle_date,
        }
    )
    return finished, decision if with_decision else None


def reserve_attempt(database, context, account, day=DAY):
    attempt = run(context, account, day)
    with transaction(database) as session:
        RunRepository(session).reserve(attempt)
    return attempt


@pytest.mark.parametrize(
    "side,quantity,accepted",
    [
        ("BUY", "1", False),
        ("BUY", "0", False),
        ("BUY", "2", True),
        ("SELL", "1", False),
        ("SELL", "2", False),
        ("SELL", "0", True),
    ],
)
def test_execution_requires_directional_position_update(
    database, side, quantity, accepted
):
    context, original = seed(database)
    account = bought(original)
    with transaction(database) as session:
        ContextRepository(session).save_portfolio(account, context.session_id)
    attempt = reserve_attempt(database, context, account)
    finished, decision, order = completion(attempt, "EXECUTED")
    decision = AgentDecision.model_validate(
        decision.model_dump() | {"action": side, "llm_proposal": None}
    )
    order = PaperOrder.model_validate(order.model_dump() | {"side": side})
    updated = Portfolio.model_validate(
        account.model_dump()
        | {
            "quantity_btc": quantity,
            "cash": "50000" if quantity == "0" else "49800",
            "equity": "50000" if quantity == "0" else None,
            "average_entry_price": None if quantity == "0" else "100",
        }
    )
    if accepted:
        finalize(database, finished, decision, order, updated)
    else:
        with pytest.raises(ContextConflict, match="Position change"):
            finalize(database, finished, decision, order, updated)
    with transaction(database) as session:
        assert ContextRepository(session).get_portfolio(account.portfolio_id) == (
            updated if accepted else account
        )
        assert len(EvidenceRepository(session).orders(account.portfolio_id)) == int(
            accepted
        )


def test_execution_without_portfolio_is_rejected(database):
    context, account = seed(database)
    attempt = reserve_attempt(database, context, account)
    with pytest.raises(ContextConflict, match="updated portfolio"):
        finalize(database, *completion(attempt, "EXECUTED"))
    with transaction(database) as session:
        assert EvidenceRepository(session).decisions(account.portfolio_id) == []
        assert RunRepository(session).get(attempt.run_id) == attempt


@pytest.mark.parametrize("result", ["NO_ORDER", "REJECTED", "FAILED", "CANCELLED"])
@pytest.mark.parametrize("field", ["cash", "quantity_btc", "average_entry_price"])
def test_nonexecution_cannot_modify_position_or_cash(database, result, field):
    context, original = seed(database)
    account = bought(original)
    with transaction(database) as session:
        ContextRepository(session).save_portfolio(account, context.session_id)
    attempt = reserve_attempt(database, context, account)
    if result in ("FAILED", "CANCELLED"):
        finished, decision = terminal(attempt, result)
    else:
        finished, decision, _ = completion(attempt, result)
    changes = {"cash": "49800", "quantity_btc": "2", "average_entry_price": "101"}
    updated = Portfolio.model_validate(account.model_dump() | {field: changes[field]})
    with transaction(database) as session:
        from app.db.finalization import finalize_in_session

        with pytest.raises(ContextConflict, match="without execution"):
            finalize_in_session(session, finished, decision, portfolio=updated)
        assert ContextRepository(session).get_portfolio(account.portfolio_id) == account
        assert EvidenceRepository(session).decisions(account.portfolio_id) == []
        assert RunRepository(session).get(attempt.run_id) == attempt


def test_hold_position_allows_valuation_and_historical_snapshots(database):
    context, original = seed(database)
    account = bought(original)
    with transaction(database) as session:
        ContextRepository(session).save_portfolio(account, context.session_id)
    attempt = reserve_attempt(database, context, account)
    finished, decision, _ = completion(attempt)
    decision = AgentDecision.model_validate(
        decision.model_dump() | {"action": "HOLD_POSITION", "llm_proposal": None}
    )
    updated = Portfolio.model_validate(
        account.model_dump()
        | {"valuation_price": "100", "equity": "50000", "updated_at": NOW}
    )
    snapshot = EquitySnapshot(
        equity_snapshot_id=uuid4(),
        portfolio_id=account.portfolio_id,
        mode=account.mode,
        valued_at=NOW - timedelta(days=1),
        recorded_at=NOW,
        cash="49900",
        quantity_btc="1",
        valuation_price="99",
        equity="49999",
    )
    finalize(database, finished, decision, portfolio=updated, snapshot=snapshot)
    independent = EquitySnapshot.model_validate(
        snapshot.model_dump() | {"equity_snapshot_id": uuid4(), "cash": "49000"}
    )
    with transaction(database) as session:
        EvidenceRepository(session).save_snapshot(independent)
        assert ContextRepository(session).get_portfolio(account.portfolio_id) == updated
        assert len(EvidenceRepository(session).snapshots(account.portfolio_id)) == 2


@pytest.mark.parametrize(
    "field,value",
    [
        ("cash", "49899"),
        ("quantity_btc", "2"),
        ("valuation_price", "101"),
        ("equity", "50001"),
    ],
)
def test_final_snapshot_matches_effective_portfolio(database, field, value):
    context, account = seed(database)
    attempt = reserve_attempt(database, context, account)
    finished, decision, order = completion(attempt, "EXECUTED")
    updated = Portfolio.model_validate(
        bought(account).model_dump() | {"valuation_price": "100", "equity": "50000"}
    )
    snapshot = EquitySnapshot(
        equity_snapshot_id=uuid4(),
        portfolio_id=account.portfolio_id,
        mode=account.mode,
        valued_at=NOW,
        recorded_at=NOW,
        cash="49900",
        quantity_btc="1",
        valuation_price="100",
        equity="50000",
    )
    snapshot = EquitySnapshot.model_validate(snapshot.model_dump() | {field: value})
    with pytest.raises(ContextConflict, match="snapshot"):
        finalize(database, finished, decision, order, updated, snapshot)
    with transaction(database) as session:
        assert EvidenceRepository(session).snapshots(account.portfolio_id) == []
        assert EvidenceRepository(session).orders(account.portfolio_id) == []
        assert ContextRepository(session).get_portfolio(account.portfolio_id) == account


@pytest.mark.parametrize("result", ["FAILED", "CANCELLED"])
def test_completed_rejects_failed_decision(database, result):
    context, account = seed(database)
    attempt = reserve_attempt(database, context, account)
    finished, decision = terminal(attempt, result)
    finished = AgentRun.model_validate(finished.model_dump() | {"status": "COMPLETED"})
    with pytest.raises(ContextConflict, match="status and decision"):
        finalize(database, finished, decision)


@pytest.mark.parametrize("status", ["FAILED", "CANCELLED"])
@pytest.mark.parametrize("with_decision", [False, True])
def test_terminal_attempt_persists_decision_and_reopens(
    database, status, with_decision
):
    context, account = seed(database)
    attempt = reserve_attempt(
        database, context, account, DAY if with_decision else None
    )
    finished, decision = terminal(attempt, status, with_decision)
    with transaction(database) as session:
        RunRepository(session).finish_attempt(finished, decision)
    database.dispose()
    with transaction(database) as session:
        assert RunRepository(session).get(attempt.run_id) == finished
        assert EvidenceRepository(session).orders(account.portfolio_id) == []
        if decision is not None:
            assert (
                EvidenceRepository(session).get_decision(decision.decision_id)
                == decision
            )
        RunRepository(session).reserve(run(context, account))
        assert len(RunRepository(session).history(account.portfolio_id)) == 2


@pytest.mark.parametrize("status", ["FAILED", "CANCELLED"])
def test_terminal_decision_id_cannot_be_discarded(database, status):
    context, account = seed(database)
    attempt = reserve_attempt(database, context, account)
    finished, _ = terminal(attempt, status)
    with transaction(database) as session:
        with pytest.raises(ContextConflict, match="requires its record"):
            RunRepository(session).finish_attempt(finished)
        assert RunRepository(session).get(attempt.run_id) == attempt


@pytest.mark.parametrize("status", ["FAILED", "CANCELLED"])
@pytest.mark.parametrize(
    "field", ["run_id", "portfolio_id", "mode", "candle_date", "decision_id", "result"]
)
def test_terminal_decision_context_must_match(database, status, field):
    context, account = seed(database)
    attempt = reserve_attempt(database, context, account)
    finished, decision = terminal(attempt, status)
    value = {
        "run_id": uuid4(),
        "portfolio_id": uuid4(),
        "decision_id": uuid4(),
        "mode": "HISTORICAL_REPLAY",
        "candle_date": DAY + timedelta(days=1),
        "result": "CANCELLED" if status == "FAILED" else "FAILED",
    }[field]
    decision = AgentDecision.model_validate(decision.model_dump() | {field: value})
    with pytest.raises(ContextConflict):
        with transaction(database) as session:
            RunRepository(session).finish_attempt(finished, decision)


@pytest.mark.parametrize("status", ["FAILED", "CANCELLED"])
@pytest.mark.parametrize("table", ["decisions", "agent_runs"])
def test_terminal_write_failure_is_atomic_when_caught(database, status, table):
    context, account = seed(database)
    attempt = reserve_attempt(database, context, account)
    finished, decision = terminal(attempt, status)

    def fail(connection, cursor, statement, parameters, context, many):
        if statement.startswith((f"INSERT INTO {table}", f"UPDATE {table}")):
            raise RuntimeError("induced terminal failure")

    event.listen(database, "before_cursor_execute", fail)
    try:
        with transaction(database) as session:
            with pytest.raises(RuntimeError, match="terminal failure"):
                RunRepository(session).finish_attempt(finished, decision)
            assert EvidenceRepository(session).decisions(account.portfolio_id) == []
            assert RunRepository(session).get(attempt.run_id) == attempt
    finally:
        event.remove(database, "before_cursor_execute", fail)
    with transaction(database) as session:
        assert EvidenceRepository(session).decisions(account.portfolio_id) == []
        assert RunRepository(session).get(attempt.run_id) == attempt


def event_context(database):
    context, account = seed(database)
    attempt = reserve_attempt(database, context, account)
    finished, decision, order = completion(attempt, "EXECUTED")
    finalize(database, finished, decision, order, bought(account))
    return {
        "session_id": context.session_id,
        "portfolio_id": account.portfolio_id,
        "run_id": attempt.run_id,
        "decision_id": decision.decision_id,
        "order_id": order.order_id,
    }


def safe_event(**references):
    return ErrorEvent(
        event_id=uuid4(),
        code="INTERNAL_FAILURE",
        severity="INFO",
        component="synthetic",
        message="safe",
        timestamp=NOW,
        **references,
    )


@pytest.mark.parametrize(
    "field",
    [None, "session_id", "portfolio_id", "run_id", "decision_id", "order_id", "all"],
)
def test_event_global_partial_and_full_context(database, field):
    context = event_context(database)
    references = (
        {} if field is None else context if field == "all" else {field: context[field]}
    )
    item = safe_event(**references)
    with transaction(database) as session:
        EvidenceRepository(session).save_event(item)
        assert EvidenceRepository(session).events() == [item]


@pytest.mark.parametrize(
    "left,right",
    [
        ("session_id", "portfolio_id"),
        ("session_id", "run_id"),
        ("session_id", "decision_id"),
        ("session_id", "order_id"),
        ("portfolio_id", "run_id"),
        ("portfolio_id", "decision_id"),
        ("portfolio_id", "order_id"),
        ("run_id", "decision_id"),
        ("run_id", "order_id"),
        ("decision_id", "order_id"),
    ],
)
def test_event_rejects_incompatible_existing_references(database, left, right):
    first, second = event_context(database), event_context(database)
    with transaction(database) as session:
        with pytest.raises(ContextConflict, match="incompatible contexts"):
            EvidenceRepository(session).save_event(
                safe_event(**{left: first[left], right: second[right]})
            )
        assert EvidenceRepository(session).events() == []


def test_event_rejects_different_runs_within_same_portfolio(database):
    context, account = seed(database)
    first = reserve_attempt(database, context, account)
    first_finished, first_decision = terminal(first, "FAILED")
    with transaction(database) as session:
        RunRepository(session).finish_attempt(first_finished, first_decision)
    second = reserve_attempt(database, context, account)
    second_finished, second_decision = terminal(second, "FAILED")
    with transaction(database) as session:
        RunRepository(session).finish_attempt(second_finished, second_decision)
        with pytest.raises(ContextConflict):
            EvidenceRepository(session).save_event(
                safe_event(run_id=first.run_id, decision_id=second_decision.decision_id)
            )


@pytest.mark.parametrize(
    "field,value", [("strategy", "BUY_AND_HOLD"), ("initial_capital", "60000")]
)
def test_execution_preserves_immutable_portfolio_fields(database, field, value):
    from app.db.finalization import finalize_in_session

    context, account = seed(database)
    attempt = reserve_attempt(database, context, account)
    finished, decision, order = completion(attempt, "EXECUTED")
    updated = Portfolio.model_validate(bought(account).model_dump() | {field: value})
    with transaction(database) as session:
        with pytest.raises(ContextConflict, match="Immutable"):
            finalize_in_session(session, finished, decision, order, updated)
        assert EvidenceRepository(session).decisions(account.portfolio_id) == []
        assert EvidenceRepository(session).orders(account.portfolio_id) == []
        assert ContextRepository(session).get_portfolio(account.portfolio_id) == account
        assert RunRepository(session).get(attempt.run_id) == attempt


@pytest.mark.parametrize("status", ["FAILED", "CANCELLED"])
def test_failed_terminal_cannot_have_executed_order(database, status):
    context, account = seed(database)
    attempt = reserve_attempt(database, context, account)
    finished, decision = terminal(attempt, status)
    _, _, order = completion(attempt, "EXECUTED")
    with pytest.raises(ContextConflict, match="exactly one"):
        finalize(database, finished, decision, order, account)


def test_in_progress_cannot_persist_final_decision(database):
    context, account = seed(database)
    attempt = reserve_attempt(database, context, account)
    _, decision, _ = completion(attempt)
    with pytest.raises(ContextConflict, match="not available"):
        finalize(database, attempt, decision)


def test_snapshot_without_update_uses_persisted_portfolio(database):
    context, account = seed(database)
    attempt = reserve_attempt(database, context, account)
    finished, decision, _ = completion(attempt)
    snapshot = EquitySnapshot(
        equity_snapshot_id=uuid4(),
        portfolio_id=account.portfolio_id,
        mode=account.mode,
        valued_at=NOW,
        recorded_at=NOW,
        cash="50001",
        quantity_btc="0",
        equity="50001",
    )
    with pytest.raises(ContextConflict, match="snapshot"):
        finalize(database, finished, decision, snapshot=snapshot)
