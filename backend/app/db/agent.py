"""Additive control, context evidence and controlled-database provenance."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import UTCInstant, UUIDText


class AgentProvenance(Base):
    __tablename__ = "agent_test_provenance"
    simulation_id: Mapped[UUID] = mapped_column(UUIDText, primary_key=True)
    kind: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(UTCInstant)
    __table_args__ = (CheckConstraint("kind = 'CONTROLLED_015A'", name="test_only"),)


class AgentControl(Base):
    __tablename__ = "agent_controls"
    portfolio_id: Mapped[UUID] = mapped_column(
        UUIDText, ForeignKey("broker_accounts.portfolio_id"), primary_key=True
    )
    generation: Mapped[int] = mapped_column(Integer)
    policy_hash: Mapped[str] = mapped_column(String(64))
    recovery_error: Mapped[str | None] = mapped_column(String)
    cooldown: Mapped[dict] = mapped_column(JSON)
    __table_args__ = (CheckConstraint("generation >= 0", name="generation"),)


class AgentEvidence(Base):
    __tablename__ = "agent_evidence"
    evidence_id: Mapped[UUID] = mapped_column(UUIDText, primary_key=True)
    portfolio_id: Mapped[UUID] = mapped_column(
        UUIDText, ForeignKey("broker_accounts.portfolio_id")
    )
    run_id: Mapped[UUID | None] = mapped_column(
        UUIDText, ForeignKey("agent_runs.run_id")
    )
    at: Mapped[datetime] = mapped_column(UTCInstant)
    code: Mapped[str] = mapped_column(String)
    generation: Mapped[int] = mapped_column(Integer)
    payload: Mapped[dict] = mapped_column(JSON)
    __table_args__ = (
        Index("ix_agent_evidence_history", "portfolio_id", "at", "evidence_id"),
    )
