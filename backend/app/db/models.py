"""Diez entidades; sin defaults financieros ni cascadas destructivas."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import ExactDecimal, FiniteFloat, UTCInstant, UUIDText
from app.schemas.common import (
    Action,
    AgentStatus,
    DecisionResult,
    ExecutionMode,
    OrderSide,
    RunStatus,
    Severity,
    Strategy,
)
from app.schemas.events import EventCode


def enum(kind):
    return Enum(kind, native_enum=False, create_constraint=True, name=kind.__name__)


class ExecutionSession(Base):
    __tablename__ = "sessions"
    session_id: Mapped[UUID] = mapped_column(UUIDText, primary_key=True)
    mode: Mapped[ExecutionMode] = mapped_column(enum(ExecutionMode))
    created_at: Mapped[datetime] = mapped_column(UTCInstant)
    label: Mapped[str | None] = mapped_column(String(1000))
    __table_args__ = (UniqueConstraint("session_id", "mode"),)


class PortfolioRow(Base):
    __tablename__ = "portfolios"
    portfolio_id: Mapped[UUID] = mapped_column(UUIDText, primary_key=True)
    session_id: Mapped[UUID] = mapped_column(UUIDText)
    mode: Mapped[ExecutionMode] = mapped_column(enum(ExecutionMode))
    strategy: Mapped[Strategy] = mapped_column(enum(Strategy))
    base_currency: Mapped[str] = mapped_column(String)
    quote_currency: Mapped[str] = mapped_column(String)
    initial_capital: Mapped[Decimal] = mapped_column(ExactDecimal)
    cash: Mapped[Decimal] = mapped_column(ExactDecimal)
    quantity_btc: Mapped[Decimal] = mapped_column(ExactDecimal)
    average_entry_price: Mapped[Decimal | None] = mapped_column(ExactDecimal)
    valuation_price: Mapped[Decimal | None] = mapped_column(ExactDecimal)
    equity: Mapped[Decimal | None] = mapped_column(ExactDecimal)
    updated_at: Mapped[datetime] = mapped_column(UTCInstant)
    __table_args__ = (
        ForeignKeyConstraint(
            ["session_id", "mode"], ["sessions.session_id", "sessions.mode"]
        ),
        UniqueConstraint(
            "portfolio_id", "session_id", "mode", name="uq_portfolio_context"
        ),
        UniqueConstraint("portfolio_id", "mode", name="uq_portfolio_mode"),
        CheckConstraint(
            "base_currency = 'BTC' AND quote_currency = 'USDT'", name="pair"
        ),
        Index("ix_portfolios_session", "session_id", "portfolio_id"),
    )


class StateRow(Base):
    __tablename__ = "agent_state"
    context_id: Mapped[str] = mapped_column(String, primary_key=True)
    status: Mapped[AgentStatus] = mapped_column(enum(AgentStatus))
    mode: Mapped[ExecutionMode] = mapped_column(enum(ExecutionMode))
    session_id: Mapped[UUID | None] = mapped_column(
        UUIDText, ForeignKey("sessions.session_id")
    )
    portfolio_id: Mapped[UUID | None] = mapped_column(
        UUIDText, ForeignKey("portfolios.portfolio_id")
    )
    last_candle_date: Mapped[date | None] = mapped_column(Date)
    changed_at: Mapped[datetime] = mapped_column(UTCInstant)
    reason: Mapped[str | None] = mapped_column(String(1000))
    __table_args__ = (
        CheckConstraint(
            "context_id = 'live' AND mode = 'LIVE_PAPER'", name="live_context"
        ),
        ForeignKeyConstraint(
            ["portfolio_id", "session_id", "mode"],
            ["portfolios.portfolio_id", "portfolios.session_id", "portfolios.mode"],
            name="fk_state_context",
        ),
    )


class CandleRow(Base):
    __tablename__ = "market_candles"
    symbol: Mapped[str] = mapped_column(String, primary_key=True)
    interval: Mapped[str] = mapped_column(String, primary_key=True)
    candle_date: Mapped[date] = mapped_column(Date, primary_key=True)
    open_time: Mapped[datetime] = mapped_column(UTCInstant)
    close_time: Mapped[datetime] = mapped_column(UTCInstant)
    open: Mapped[Decimal] = mapped_column(ExactDecimal)
    high: Mapped[Decimal] = mapped_column(ExactDecimal)
    low: Mapped[Decimal] = mapped_column(ExactDecimal)
    close: Mapped[Decimal] = mapped_column(ExactDecimal)
    volume_base: Mapped[Decimal] = mapped_column(ExactDecimal)
    volume_quote: Mapped[Decimal | None] = mapped_column(ExactDecimal)
    __table_args__ = (
        CheckConstraint("symbol = 'BTCUSDT' AND interval = '1d'", name="daily_pair"),
        UniqueConstraint("symbol", "candle_date"),
    )


class PredictionRow(Base):
    __tablename__ = "predictions"
    prediction_id: Mapped[UUID] = mapped_column(UUIDText, primary_key=True)
    symbol: Mapped[str] = mapped_column(String)
    observed_candle_date: Mapped[date] = mapped_column(Date)
    target_date: Mapped[date] = mapped_column(Date)
    predicted_return: Mapped[float] = mapped_column(FiniteFloat)
    model_version: Mapped[str] = mapped_column(String(1000))
    generated_at: Mapped[datetime] = mapped_column(UTCInstant)
    inference_ms: Mapped[int | None] = mapped_column(Integer)
    seed_predictions: Mapped[dict | None] = mapped_column(JSON)
    __table_args__ = (
        ForeignKeyConstraint(
            ["symbol", "observed_candle_date"],
            ["market_candles.symbol", "market_candles.candle_date"],
        ),
        Index(
            "ix_predictions_observed",
            "observed_candle_date",
            "generated_at",
            "prediction_id",
        ),
    )


class RunRow(Base):
    __tablename__ = "agent_runs"
    run_id: Mapped[UUID] = mapped_column(UUIDText, primary_key=True)
    session_id: Mapped[UUID] = mapped_column(UUIDText)
    portfolio_id: Mapped[UUID] = mapped_column(UUIDText)
    symbol: Mapped[str] = mapped_column(String)
    mode: Mapped[ExecutionMode] = mapped_column(enum(ExecutionMode))
    candle_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[RunStatus] = mapped_column(enum(RunStatus))
    started_at: Mapped[datetime] = mapped_column(UTCInstant)
    finished_at: Mapped[datetime | None] = mapped_column(UTCInstant)
    simulated_at: Mapped[datetime | None] = mapped_column(UTCInstant)
    total_ms: Mapped[int | None] = mapped_column(Integer)
    __table_args__ = (
        ForeignKeyConstraint(
            ["portfolio_id", "session_id", "mode"],
            ["portfolios.portfolio_id", "portfolios.session_id", "portfolios.mode"],
        ),
        CheckConstraint("symbol = 'BTCUSDT'", name="symbol"),
        CheckConstraint(
            "(status = 'IN_PROGRESS') = (finished_at IS NULL)", name="terminal_clock"
        ),
        Index(
            "uq_runs_candle_claim",
            "session_id",
            "portfolio_id",
            "symbol",
            "candle_date",
            unique=True,
            sqlite_where=text(
                "candle_date IS NOT NULL AND status IN ('IN_PROGRESS', 'COMPLETED')"
            ),
        ),
        Index(
            "uq_runs_active_portfolio",
            "portfolio_id",
            unique=True,
            sqlite_where=text("status = 'IN_PROGRESS'"),
        ),
        Index("ix_runs_history", "portfolio_id", "started_at", "run_id"),
    )


class DecisionRow(Base):
    __tablename__ = "decisions"
    decision_id: Mapped[UUID] = mapped_column(UUIDText, primary_key=True)
    run_id: Mapped[UUID] = mapped_column(
        UUIDText, ForeignKey("agent_runs.run_id"), unique=True
    )
    portfolio_id: Mapped[UUID] = mapped_column(
        UUIDText, ForeignKey("portfolios.portfolio_id")
    )
    candle_date: Mapped[date] = mapped_column(Date)
    mode: Mapped[ExecutionMode] = mapped_column(enum(ExecutionMode))
    prediction_id: Mapped[UUID | None] = mapped_column(
        UUIDText, ForeignKey("predictions.prediction_id")
    )
    llm_proposal: Mapped[dict | None] = mapped_column(JSON)
    action: Mapped[Action | None] = mapped_column(enum(Action))
    risk: Mapped[dict | None] = mapped_column(JSON)
    result: Mapped[DecisionResult] = mapped_column(enum(DecisionResult))
    decided_at: Mapped[datetime] = mapped_column(UTCInstant)
    recorded_at: Mapped[datetime] = mapped_column(UTCInstant)
    __table_args__ = (
        Index("ix_decisions_history", "portfolio_id", "decided_at", "decision_id"),
    )


class OrderRow(Base):
    __tablename__ = "paper_orders"
    order_id: Mapped[UUID] = mapped_column(UUIDText, primary_key=True)
    decision_id: Mapped[UUID] = mapped_column(
        UUIDText, ForeignKey("decisions.decision_id"), unique=True
    )
    portfolio_id: Mapped[UUID] = mapped_column(
        UUIDText, ForeignKey("portfolios.portfolio_id")
    )
    symbol: Mapped[str] = mapped_column(String)
    side: Mapped[OrderSide] = mapped_column(enum(OrderSide))
    quantity_btc: Mapped[Decimal] = mapped_column(ExactDecimal)
    execution_price: Mapped[Decimal] = mapped_column(ExactDecimal)
    gross_amount: Mapped[Decimal] = mapped_column(ExactDecimal)
    commission: Mapped[Decimal] = mapped_column(ExactDecimal)
    slippage_cost: Mapped[Decimal | None] = mapped_column(ExactDecimal)
    executed_at: Mapped[datetime] = mapped_column(UTCInstant)
    candle_date: Mapped[date] = mapped_column(Date)
    mode: Mapped[ExecutionMode] = mapped_column(enum(ExecutionMode))
    __table_args__ = (
        CheckConstraint("symbol = 'BTCUSDT'", name="symbol"),
        Index("ix_orders_history", "portfolio_id", "executed_at", "order_id"),
    )


class SnapshotRow(Base):
    __tablename__ = "equity_snapshots"
    equity_snapshot_id: Mapped[UUID] = mapped_column(UUIDText, primary_key=True)
    portfolio_id: Mapped[UUID] = mapped_column(UUIDText)
    mode: Mapped[ExecutionMode] = mapped_column(enum(ExecutionMode))
    valued_at: Mapped[datetime] = mapped_column(UTCInstant)
    cash: Mapped[Decimal] = mapped_column(ExactDecimal)
    quantity_btc: Mapped[Decimal] = mapped_column(ExactDecimal)
    valuation_price: Mapped[Decimal | None] = mapped_column(ExactDecimal)
    equity: Mapped[Decimal | None] = mapped_column(ExactDecimal)
    recorded_at: Mapped[datetime] = mapped_column(UTCInstant)
    __table_args__ = (
        ForeignKeyConstraint(
            ["portfolio_id", "mode"], ["portfolios.portfolio_id", "portfolios.mode"]
        ),
        Index(
            "ix_snapshots_history",
            "portfolio_id",
            "valued_at",
            "recorded_at",
            "equity_snapshot_id",
        ),
    )


class EventRow(Base):
    __tablename__ = "error_events"
    event_id: Mapped[UUID] = mapped_column(UUIDText, primary_key=True)
    code: Mapped[EventCode] = mapped_column(enum(EventCode))
    severity: Mapped[Severity] = mapped_column(enum(Severity))
    component: Mapped[str] = mapped_column(String(1000))
    message: Mapped[str] = mapped_column(String(1000))
    timestamp: Mapped[datetime] = mapped_column(UTCInstant)
    session_id: Mapped[UUID | None] = mapped_column(
        UUIDText, ForeignKey("sessions.session_id")
    )
    run_id: Mapped[UUID | None] = mapped_column(
        UUIDText, ForeignKey("agent_runs.run_id")
    )
    portfolio_id: Mapped[UUID | None] = mapped_column(
        UUIDText, ForeignKey("portfolios.portfolio_id")
    )
    decision_id: Mapped[UUID | None] = mapped_column(
        UUIDText, ForeignKey("decisions.decision_id")
    )
    order_id: Mapped[UUID | None] = mapped_column(
        UUIDText, ForeignKey("paper_orders.order_id")
    )
    retryable: Mapped[bool | None] = mapped_column(Boolean)
    __table_args__ = (Index("ix_events_history", "timestamp", "event_id"),)


# Register the additive ledger and managed-ORM guard also for legacy-only callers.
from app.db import financial as _financial  # noqa: E402,F401
