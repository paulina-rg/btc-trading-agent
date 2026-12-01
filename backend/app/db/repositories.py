"""Repositorios con Session inyectada; flush explícito y ningún commit oculto."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.models import (
    CandleRow,
    DecisionRow,
    EventRow,
    ExecutionSession,
    OrderRow,
    PortfolioRow,
    PredictionRow,
    RunRow,
    SnapshotRow,
    StateRow,
)
from app.schemas.agent import AgentRun, AgentState
from app.schemas.common import ExecutionMode, RunStatus
from app.schemas.decision import AgentDecision
from app.schemas.events import ErrorEvent
from app.schemas.market import MarketCandle
from app.schemas.portfolio import EquitySnapshot, Portfolio
from app.schemas.prediction import Prediction
from app.schemas.trading import PaperOrder


class ContextConflict(ValueError):
    """Registros válidos por separado pero incompatibles entre sí."""


class DuplicateCycle(ContextConflict):
    """Una reserva persistente ya ocupa el contexto."""


class CandleConflict(ContextConflict):
    """Evidencia contradictoria para la misma vela."""


@dataclass(frozen=True)
class SessionRecord:
    session_id: UUID
    mode: ExecutionMode
    created_at: datetime
    label: str | None = None


def values(model, exclude=()):
    """Conserva tipos Python escalares y JSON validado solo para campos anidados."""
    data = model.model_dump(exclude=set(exclude))
    for key in ("llm_proposal", "risk", "seed_predictions"):
        if key in data and getattr(model, key) is not None:
            data[key] = getattr(model, key).model_dump(mode="json")
    return data


def contract(row, kind, **extra):
    if row is None:
        return None
    data = {
        name: getattr(row, name) for name in kind.model_fields if hasattr(row, name)
    }
    return kind.model_validate(data | extra)


def required(session, kind, identity):
    row = session.get(kind, identity)
    if row is None:
        raise ContextConflict(f"Missing {kind.__tablename__} reference")
    return row


class ContextRepository:
    def __init__(self, session):
        self.session = session

    def create_session(self, record: SessionRecord):
        if record.created_at.utcoffset() is None:
            raise ValueError("Session timestamp requires timezone")
        if record.label is not None and not 1 <= len(record.label) <= 1000:
            raise ValueError("Invalid session label")
        self.session.add(ExecutionSession(**record.__dict__))
        self.session.flush()

    def get_session(self, identity):
        row = self.session.get(ExecutionSession, identity)
        return (
            None
            if row is None
            else SessionRecord(row.session_id, row.mode, row.created_at, row.label)
        )

    def save_portfolio(self, portfolio: Portfolio, session_id: UUID):
        from app.db.financial import require_broker_write

        require_broker_write(self.session, portfolio.portfolio_id)
        portfolio = Portfolio.model_validate(portfolio.model_dump())
        context = required(self.session, ExecutionSession, session_id)
        if context.mode != portfolio.mode:
            raise ContextConflict("Session mode mismatch")
        row = self.session.get(PortfolioRow, portfolio.portfolio_id)
        if row is None:
            self.session.add(PortfolioRow(**values(portfolio), session_id=session_id))
        else:
            if (row.session_id, row.mode, row.strategy, row.initial_capital) != (
                session_id,
                portfolio.mode,
                portfolio.strategy,
                portfolio.initial_capital,
            ):
                raise ContextConflict("Immutable portfolio context changed")
            for key, value in values(portfolio).items():
                setattr(row, key, value)
        self.session.flush()

    def get_portfolio(self, identity):
        return contract(self.session.get(PortfolioRow, identity), Portfolio)

    def save_state(self, state: AgentState):
        state = AgentState.model_validate(state.model_dump())
        if state.mode != ExecutionMode.LIVE_PAPER:
            raise ContextConflict("Only the local live context has operational state")
        if state.session_id is not None:
            context = required(self.session, ExecutionSession, state.session_id)
            if context.mode != state.mode:
                raise ContextConflict("State session mode mismatch")
        if state.portfolio_id is not None:
            portfolio = required(self.session, PortfolioRow, state.portfolio_id)
            if (portfolio.session_id, portfolio.mode) != (state.session_id, state.mode):
                raise ContextConflict("State portfolio context mismatch")
        self.session.merge(StateRow(context_id="live", **values(state)))
        self.session.flush()

    def get_state(self):
        return contract(self.session.get(StateRow, "live"), AgentState)


class MarketRepository:
    def __init__(self, session):
        self.session = session

    def put_candle(self, candle: MarketCandle):
        candle = MarketCandle.model_validate(candle.model_dump())
        identity = (candle.symbol, candle.interval, candle.candle_date)
        previous = contract(self.session.get(CandleRow, identity), MarketCandle)
        if previous is not None:
            if previous != candle:
                raise CandleConflict("Candle identity has contradictory content")
            return False
        self.session.add(CandleRow(**values(candle)))
        self.session.flush()
        return True

    def candles(self):
        return [
            contract(row, MarketCandle)
            for row in self.session.scalars(
                select(CandleRow).order_by(CandleRow.candle_date, CandleRow.symbol)
            )
        ]

    def candles_through(self, day, *, limit=22):
        """BTCUSDT diario hasta fecha inclusiva; consulta acotada, orden ascendente."""
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError("Invalid candle limit")
        rows = list(
            self.session.scalars(
                select(CandleRow)
                .where(
                    CandleRow.symbol == "BTCUSDT",
                    CandleRow.interval == "1d",
                    CandleRow.candle_date <= day,
                )
                .order_by(CandleRow.candle_date.desc())
                .limit(limit)
            )
        )
        return [contract(row, MarketCandle) for row in reversed(rows)]

    def save_prediction(self, prediction: Prediction):
        prediction = Prediction.model_validate(prediction.model_dump())
        self.session.add(PredictionRow(**values(prediction)))
        self.session.flush()

    def get_prediction(self, identity):
        return contract(self.session.get(PredictionRow, identity), Prediction)

    def predictions(self):
        return [
            contract(row, Prediction)
            for row in self.session.scalars(
                select(PredictionRow).order_by(
                    PredictionRow.observed_candle_date,
                    PredictionRow.generated_at,
                    PredictionRow.prediction_id,
                )
            )
        ]


class RunRepository:
    def __init__(self, session):
        self.session = session

    def record(self, run: AgentRun):
        run = AgentRun.model_validate(run.model_dump())
        if run.status == RunStatus.COMPLETED or run.decision_id is not None:
            raise ContextConflict("Use finalization for a completed run")
        try:
            with self.session.begin_nested():
                self.session.add(RunRow(**values(run, ("decision_id",))))
                self.session.flush()
        except IntegrityError as error:
            message = str(error.orig)
            if (
                "UNIQUE constraint failed: agent_runs.portfolio_id" in message
                or (
                    "UNIQUE constraint failed: agent_runs.session_id, "
                    "agent_runs.portfolio_id, agent_runs.symbol, agent_runs.candle_date"
                )
                in message
            ):
                raise DuplicateCycle(
                    "Persistent run reservation already exists"
                ) from error
            raise

    def reserve(self, run: AgentRun):
        if run.status != RunStatus.IN_PROGRESS:
            raise ContextConflict("Reservation requires IN_PROGRESS")
        self.record(run)

    def get(self, identity):
        decision = self.session.scalar(
            select(DecisionRow).where(DecisionRow.run_id == identity)
        )
        return contract(
            self.session.get(RunRow, identity),
            AgentRun,
            decision_id=None if decision is None else decision.decision_id,
        )

    def history(self, portfolio_id):
        return [
            self.get(identity)
            for identity in self.session.scalars(
                select(RunRow.run_id)
                .where(RunRow.portfolio_id == portfolio_id)
                .order_by(RunRow.started_at, RunRow.run_id)
            )
        ]

    def pending_reconciliation(self):
        return [
            self.get(identity)
            for identity in self.session.scalars(
                select(RunRow.run_id)
                .where(RunRow.status == RunStatus.IN_PROGRESS)
                .order_by(RunRow.started_at, RunRow.run_id)
            )
        ]

    def finish_attempt(self, run: AgentRun, decision: AgentDecision | None = None):
        # Import local: finalization compone estos repositorios sin FK circulares.
        from app.db.finalization import finalize_in_session

        run = AgentRun.model_validate(run.model_dump())
        if run.status not in (
            RunStatus.FAILED,
            RunStatus.CANCELLED,
        ):
            raise ContextConflict("Invalid attempt finalization")
        finalize_in_session(self.session, run, decision)


class EvidenceRepository:
    def __init__(self, session):
        self.session = session

    def get_decision(self, identity):
        order = self.session.scalar(
            select(OrderRow).where(OrderRow.decision_id == identity)
        )
        return contract(
            self.session.get(DecisionRow, identity),
            AgentDecision,
            order_id=None if order is None else order.order_id,
        )

    def get_order(self, identity):
        return contract(self.session.get(OrderRow, identity), PaperOrder)

    def decisions(self, portfolio_id):
        return [
            self.get_decision(identity)
            for identity in self.session.scalars(
                select(DecisionRow.decision_id)
                .where(DecisionRow.portfolio_id == portfolio_id)
                .order_by(DecisionRow.decided_at, DecisionRow.decision_id)
            )
        ]

    def orders(self, portfolio_id):
        return [
            contract(row, PaperOrder)
            for row in self.session.scalars(
                select(OrderRow)
                .where(OrderRow.portfolio_id == portfolio_id)
                .order_by(OrderRow.executed_at, OrderRow.order_id)
            )
        ]

    def save_snapshot(self, snapshot: EquitySnapshot):
        snapshot = EquitySnapshot.model_validate(snapshot.model_dump())
        self.session.add(SnapshotRow(**values(snapshot)))
        self.session.flush()

    def snapshots(self, portfolio_id):
        return [
            contract(row, EquitySnapshot)
            for row in self.session.scalars(
                select(SnapshotRow)
                .where(SnapshotRow.portfolio_id == portfolio_id)
                .order_by(
                    SnapshotRow.valued_at,
                    SnapshotRow.recorded_at,
                    SnapshotRow.equity_snapshot_id,
                )
            )
        ]

    def save_event(self, event: ErrorEvent):
        event = ErrorEvent.model_validate(event.model_dump())
        # Todas las referencias no nulas existen; SQLite vuelve a exigirlo al escribir.
        references = {}
        for field, kind in (
            ("session_id", ExecutionSession),
            ("portfolio_id", PortfolioRow),
            ("run_id", RunRow),
            ("decision_id", DecisionRow),
            ("order_id", OrderRow),
        ):
            if getattr(event, field) is not None:
                references[field] = required(self.session, kind, getattr(event, field))
        # Expande ancestros solo para comparar; no inventa referencias del evento.
        context = {}

        def correlate(field, identity):
            if field in context:
                if context[field] != identity:
                    raise ContextConflict("Event references incompatible contexts")
                return
            context[field] = identity
            kind = {
                "session_id": ExecutionSession,
                "portfolio_id": PortfolioRow,
                "run_id": RunRow,
                "decision_id": DecisionRow,
                "order_id": OrderRow,
            }[field]
            row = references.get(field) or required(self.session, kind, identity)
            parents = {
                "session_id": (),
                "portfolio_id": ("session_id",),
                "run_id": ("portfolio_id", "session_id"),
                "decision_id": ("run_id", "portfolio_id"),
                "order_id": ("decision_id", "portfolio_id"),
            }[field]
            for parent in parents:
                correlate(parent, getattr(row, parent))

        for field in references:
            correlate(field, getattr(event, field))
        self.session.add(EventRow(**values(event)))
        self.session.flush()

    def events(self):
        return [
            contract(row, ErrorEvent)
            for row in self.session.scalars(
                select(EventRow).order_by(EventRow.timestamp, EventRow.event_id)
            )
        ]
