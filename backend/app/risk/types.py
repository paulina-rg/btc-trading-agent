"""Internal financial boundaries; public contracts remain unchanged."""

from datetime import date
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import Field, model_validator

from app.risk.config import (
    Frozen,
    NonNegative,
    Positive,
    ResultNonNegative,
    ResultPositive,
)
from app.schemas.agent import AgentState
from app.schemas.common import (
    Action,
    ExecutionMode,
    Instant,
    Strategy,
)
from app.schemas.decision import LLMProposal, RiskValidation
from app.schemas.market import MarketCandle, MarketSnapshot
from app.schemas.portfolio import Portfolio
from app.schemas.prediction import Prediction


class CostScenario(StrEnum):
    OFFICIAL = "OFFICIAL"
    SENSITIVITY = "SENSITIVITY"


EvidenceScope = Literal["REAL_MARKET", "SYNTHETIC_DIAGNOSTIC", "HISTORICAL_DIAGNOSTIC"]


class ReplayTiming(Frozen):
    # Effective historical data availability, distinct from real processing time.
    data_cutoff: Instant
    processed_at: Instant | None = None


class Identity(Frozen):
    session_id: UUID
    portfolio_id: UUID
    mode: ExecutionMode
    policy_id: Literal["risk-v1"]
    policy_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    scenario: CostScenario
    strategy: Strategy


class ExecutionQuote(Frozen):
    symbol: Literal["BTCUSDT"]
    reference_price: Positive
    acquired_at: Instant
    source: Literal["MEXC_TICKER", "SYNTHETIC", "REPLAY"]
    # Acquisition freshness does not certify last-trade timestamp.
    max_age_seconds: int | None = Field(default=None, strict=True, gt=0)
    freshness_evidence: str | None = Field(default=None, min_length=1, max_length=500)
    # Diagnostic provenance only; there is no approved operational ticker policy.
    freshness_scope: EvidenceScope | None = None


class MarketConstraints(Frozen):
    symbol: Literal["BTCUSDT"]
    verified: bool = Field(strict=True)
    spot_allowed: bool = Field(strict=True)
    acquired_at: Instant
    source: str = Field(min_length=1, max_length=500)
    synthetic: bool = Field(strict=True)
    quantity_precision: int | None = Field(default=None, strict=True, ge=0, le=18)
    money_precision: int | None = Field(default=None, strict=True, ge=0, le=18)
    quantity_step: Positive | None = None
    min_quantity: NonNegative | None = None
    max_quantity: Positive | None = None
    min_notional: NonNegative | None = None
    max_notional: Positive | None = None
    unverified_reason: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def coherent(self):
        if self.verified and (
            not self.spot_allowed
            or self.quantity_step is None
            or self.min_quantity is None
            or self.min_notional is None
            or self.quantity_precision is None
            or self.money_precision is None
            or self.unverified_reason is not None
        ):
            raise ValueError("Incomplete verified constraints")
        for minimum, maximum in (
            (self.min_quantity, self.max_quantity),
            (self.min_notional, self.max_notional),
        ):
            if minimum is not None and maximum is not None and minimum > maximum:
                raise ValueError("Contradictory constraints")
        if self.quantity_step is not None and self.quantity_precision is not None:
            if self.quantity_step.as_tuple().exponent < -self.quantity_precision:
                raise ValueError("Step incompatible with quantity precision")
        return self


class DailyRiskState(Frozen):
    identity: Identity
    utc_day: date
    reference_equity: Positive
    reference_at: Instant
    reference_evidence: str = Field(min_length=1, max_length=500)
    observed_equity: NonNegative
    observed_at: Instant
    loss: ResultNonNegative
    loss_fraction: ResultNonNegative
    locked: bool = Field(strict=True)
    activated_at: Instant | None = None


class PositionProtection(Frozen):
    plan_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    identity: Identity
    quantity: ResultPositive
    entry_price: ResultPositive
    stop_price: ResultPositive
    target_price: ResultPositive
    risk_budget: ResultPositive
    estimated_loss: ResultPositive
    effective_at: Instant

    @model_validator(mode="after")
    def levels(self):
        if not self.stop_price < self.entry_price < self.target_price:
            raise ValueError("Invalid protection levels")
        if self.estimated_loss > self.risk_budget:
            raise ValueError("Protection exceeds budget")
        return self


class FinancialObservationContext(Frozen):
    identity: Identity
    portfolio: Portfolio
    effective_at: Instant
    daily: DailyRiskState | None
    quote: ExecutionQuote | None
    evidence_scope: EvidenceScope = "REAL_MARKET"


class FinancialObservationAssessment(Frozen):
    identity: Identity
    effective_at: Instant
    observation_valid: bool
    daily_state: DailyRiskState | None
    daily_state_updated: bool
    rejection_codes: tuple[str, ...]


class RiskContext(Frozen):
    identity: Identity
    state: AgentState
    portfolio: Portfolio
    effective_at: Instant
    decision_at: Instant
    candle: MarketCandle
    snapshot: MarketSnapshot
    prediction: Prediction
    proposal: LLMProposal
    daily: DailyRiskState | None
    quote: ExecutionQuote | None
    constraints: MarketConstraints | None
    protection: PositionProtection | None = None
    duplicate_cycle: bool = Field(default=False, strict=True)
    evidence_scope: EvidenceScope = "REAL_MARKET"
    replay_timing: ReplayTiming | None = None


class OrderPlan(Frozen):
    authorization_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    context_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    identity: Identity
    action: Literal[Action.BUY, Action.SELL]
    effective_at: Instant
    candle_date: date
    quantity: ResultPositive
    reference_price: ResultPositive
    execution_price: ResultPositive
    gross: ResultPositive
    commission: ResultNonNegative
    slippage_cost: ResultNonNegative
    cash_flow: ResultPositive
    remaining_cash: ResultNonNegative
    position_market_value: ResultNonNegative
    post_cost_equity: ResultPositive
    exposure: ResultNonNegative
    risk_budget: ResultNonNegative
    estimated_loss: ResultNonNegative
    estimated_profit: ResultNonNegative
    net_reward_risk: ResultNonNegative | None
    protection: PositionProtection | None
    evidence_scope: EvidenceScope = "REAL_MARKET"
    diagnostic_only: Literal[True] = True


class RiskAssessment(Frozen):
    identity: Identity
    original_proposal: LLMProposal
    evaluated_action: Action
    validation: RiskValidation
    plan: OrderPlan | None
    checks: tuple[str, ...]
    daily_state: DailyRiskState | None
    protective_intent: "ProtectiveExitAssessment | None" = None
    financial_observation: FinancialObservationAssessment | None = None
    operational_authorization: Literal[False] = False


class ProtectiveExitAssessment(Frozen):
    identity: Identity
    plan_id: str | None
    reason: Literal["STOP_LOSS", "TAKE_PROFIT"] | None
    configured_level: ResultPositive | None
    observed_price: Positive | None
    acquired_at: Instant
    effective_at: Instant
    agent_status: Literal["RUNNING", "PAUSED", "STOPPED"]
    daily_locked: bool
    eligible: bool
    condition_detected: bool
    evidence_valid: bool
    rejection_codes: tuple[str, ...]
    crossing: Literal["POINT", "OPEN", "INTRABAR", "UNKNOWN"]
    possible_adverse_gap: bool
    # Detection is never an order authorization.
    authorized: Literal[False] = False
