"""Additive paper ledger. Monetary scalars use the existing exact TEXT type."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import ExactDecimal, UTCInstant, UUIDText

_BROKER_WRITE = object()


def require_broker_write(session, portfolio_id):
    """Guard supported legacy writes; raw SQL/local privileged code is out of scope."""
    from sqlalchemy import inspect

    from app.db.repositories import ContextConflict

    if not inspect(session.connection()).has_table("broker_accounts"):
        return
    if session.get(BrokerAccount, portfolio_id) is not None:
        if session.info.get("broker_write") is not _BROKER_WRITE:
            raise ContextConflict("BROKER_MANAGED_PORTFOLIO")


class BrokerAccount(Base):
    __tablename__ = "broker_accounts"
    portfolio_id: Mapped[UUID] = mapped_column(
        UUIDText, ForeignKey("portfolios.portfolio_id"), primary_key=True
    )
    identity: Mapped[dict] = mapped_column(JSON)
    replay_status: Mapped[str | None] = mapped_column(String)
    changed_at: Mapped[datetime] = mapped_column(UTCInstant)
    blocked_reason: Mapped[str | None] = mapped_column(String)
    __table_args__ = (
        CheckConstraint(
            "replay_status IS NULL OR replay_status IN ('STOPPED','PAUSED','RUNNING')",
            name="broker_status",
        ),
    )


class BrokerDaily(Base):
    __tablename__ = "broker_daily"
    portfolio_id: Mapped[UUID] = mapped_column(
        UUIDText, ForeignKey("broker_accounts.portfolio_id"), primary_key=True
    )
    utc_day: Mapped[date] = mapped_column(Date, primary_key=True)
    evidence: Mapped[dict] = mapped_column(JSON)


class BrokerReceipt(Base):
    __tablename__ = "broker_receipts"
    request_id: Mapped[UUID] = mapped_column(UUIDText, primary_key=True)
    portfolio_id: Mapped[UUID] = mapped_column(
        UUIDText, ForeignKey("broker_accounts.portfolio_id")
    )
    request_hash: Mapped[str] = mapped_column(String(64))
    request: Mapped[dict] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(JSON)
    authorization: Mapped[dict | None] = mapped_column(JSON)
    order_id: Mapped[UUID | None] = mapped_column(
        UUIDText, ForeignKey("paper_orders.order_id"), unique=True
    )
    origin: Mapped[str] = mapped_column(String)
    side: Mapped[str | None] = mapped_column(String)
    effective_at: Mapped[datetime] = mapped_column(UTCInstant)
    recorded_at: Mapped[datetime] = mapped_column(UTCInstant)
    # Canonical movement, including protective executions without daily orders.
    quantity: Mapped[Decimal] = mapped_column(ExactDecimal)
    price: Mapped[Decimal] = mapped_column(ExactDecimal)
    gross: Mapped[Decimal] = mapped_column(ExactDecimal)
    commission: Mapped[Decimal] = mapped_column(ExactDecimal)
    slippage: Mapped[Decimal] = mapped_column(ExactDecimal)
    realized_pnl: Mapped[Decimal] = mapped_column(ExactDecimal)
    __table_args__ = (
        CheckConstraint("side IS NULL OR side IN ('BUY','SELL')", name="broker_side"),
        CheckConstraint(
            "origin IN ('SIGNAL_ENTRY','SIGNAL_EXIT','STOP_LOSS','TAKE_PROFIT',"
            "'PROTECTION','VALUATION')",
            name="broker_origin",
        ),
        Index(
            "ix_broker_receipt_history", "portfolio_id", "effective_at", "recorded_at"
        ),
    )


class BrokerClock(Base):
    __tablename__ = "broker_clocks"
    portfolio_id: Mapped[UUID] = mapped_column(
        UUIDText, ForeignKey("broker_accounts.portfolio_id"), primary_key=True
    )
    effective_at: Mapped[datetime] = mapped_column(UTCInstant)
    processed_interval_end: Mapped[datetime | None] = mapped_column(UTCInstant)
    revision: Mapped[int] = mapped_column(Integer)
    evidence: Mapped[dict] = mapped_column(JSON)
    __table_args__ = (CheckConstraint("revision >= 0", name="clock_revision"),)


class BrokerSignalPhase(Base):
    __tablename__ = "broker_signal_phases"
    phase_id: Mapped[UUID] = mapped_column(UUIDText, primary_key=True)
    portfolio_id: Mapped[UUID] = mapped_column(
        UUIDText, ForeignKey("broker_accounts.portfolio_id")
    )
    request_id: Mapped[UUID] = mapped_column(UUIDText, unique=True)
    decision_request: Mapped[dict] = mapped_column(JSON)
    state_hash: Mapped[str] = mapped_column(String(64))
    quote: Mapped[dict | None] = mapped_column(JSON)
    recorded_at: Mapped[datetime] = mapped_column(UTCInstant)
    bound_at: Mapped[datetime | None] = mapped_column(UTCInstant)


class BrokerPosition(Base):
    __tablename__ = "broker_positions"
    position_id: Mapped[UUID] = mapped_column(UUIDText, primary_key=True)
    portfolio_id: Mapped[UUID] = mapped_column(
        UUIDText, ForeignKey("broker_accounts.portfolio_id")
    )
    opening_id: Mapped[UUID] = mapped_column(
        UUIDText, ForeignKey("broker_receipts.request_id"), unique=True
    )
    closing_id: Mapped[UUID | None] = mapped_column(
        UUIDText, ForeignKey("broker_receipts.request_id"), unique=True
    )
    protection: Mapped[dict] = mapped_column(JSON)
    entry_total_cost: Mapped[Decimal] = mapped_column(ExactDecimal)
    opened_at: Mapped[datetime] = mapped_column(UTCInstant)
    recorded_at: Mapped[datetime] = mapped_column(UTCInstant)
    __table_args__ = (
        Index(
            "uq_broker_open_position",
            "portfolio_id",
            unique=True,
            sqlite_where=text("closing_id IS NULL"),
        ),
    )


def _guard_managed_flush(session, flush_context, instances):
    from app.db.models import DecisionRow, OrderRow, PortfolioRow, SnapshotRow
    from app.db.repositories import ContextConflict

    if session.info.get("broker_write") is _BROKER_WRITE:
        return
    for row in session.new | session.dirty | session.deleted:
        if isinstance(
            row,
            (
                BrokerAccount,
                BrokerDaily,
                BrokerPosition,
                BrokerReceipt,
                BrokerClock,
                BrokerSignalPhase,
            ),
        ):
            raise ContextConflict("BROKER_MANAGED_LEDGER")
        if isinstance(row, (PortfolioRow, OrderRow, DecisionRow, SnapshotRow)):
            require_broker_write(session, row.portfolio_id)


# Covers supported ORM paths as well as the repository/finalization entry checks.
# Direct SQL and privileged interpreter access are explicitly outside this boundary.
from sqlalchemy import event  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

event.listen(Session, "before_flush", _guard_managed_flush)
