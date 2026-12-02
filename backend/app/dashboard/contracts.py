"""Additive dashboard contracts. Financial decimals remain JSON strings."""

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.agent import AgentRun, AgentState
from app.schemas.common import Contract, Finite, Instant
from app.schemas.decision import AgentDecision
from app.schemas.market import MarketCandle, MarketSnapshot
from app.schemas.portfolio import EquitySnapshot, Portfolio
from app.schemas.prediction import Prediction


class DecisionDetail(Contract):
    decision: AgentDecision
    prediction: Prediction | None
    prediction_link: Literal["decision.prediction_id", "CONTEXT_PREPARED.run_id"] | None
    reference: dict | None
    tools_observed: list[str]
    proposal_provenance: str | None
    context_recorded_at: Instant | None
    llm_seconds: Finite | None = Field(default=None, ge=0)


class Observation(Contract):
    snapshot: MarketSnapshot
    observed_at: Instant
    recorded_at: Instant
    time_basis: Literal["acquired_at", "context_recorded_at"]
    run_id: UUID | None
    source: Literal["MEXC_PUBLIC", "SYNTHETIC_FIXTURE"]
    evidence_id: UUID


class DailyView(Contract):
    utc_day: date
    evidence: dict


class Counts(Contract):
    executions: int
    completed_cycles: int
    decisions: int
    equity: int
    events: int


class Dashboard(Contract):
    read_at: Instant
    provenance: Literal["CONTROLLED_015A", "LIVE_PAPER_015B"]
    identity: dict
    state: AgentState
    generation: int
    policy_hash: str
    recovery_error: str | None
    cooldown: dict
    dependency_status: dict | None
    dependency_status_at: Instant
    portfolio: Portfolio
    position_id: UUID | None
    protection: dict | None
    blocked_reason: str | None
    position_value: str | None
    exposure: str | None
    unrealized_pnl: str | None
    realized_pnl: str
    portfolio_return: str | None
    daily: DailyView | None
    risk_policy: dict
    operational_policy: dict
    counts: Counts
    latest_started_run: AgentRun | None
    latest_completed_run: AgentRun | None
    latest_decision: DecisionDetail | None
    observation: Observation | None
    candles: list[MarketCandle]
    equity: list[EquitySnapshot]
    equity_method: Literal["last_100_chronological"]
