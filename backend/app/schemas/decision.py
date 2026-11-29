import re
from datetime import date, datetime
from uuid import UUID

from pydantic import Field, ValidationInfo, field_validator, model_validator

from app.schemas.common import (
    Action,
    Contract,
    DecisionResult,
    ExecutionMode,
    Instant,
    NonNegativeMoney,
    RiskResult,
    Symbol,
    Text,
)


class LLMProposal(Contract):
    action: Action
    symbol: Symbol
    candle_date: date
    reason: Text

    @field_validator("action", mode="before")
    @classmethod
    def action_string(cls, value):
        if not isinstance(value, str):
            raise ValueError("Action must be a string")
        return value

    @field_validator("candle_date", mode="before")
    @classmethod
    def iso_date(cls, value, info: ValidationInfo):
        if (
            info.mode == "python"
            and isinstance(value, date)
            and not isinstance(value, datetime)
        ):
            return value
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("Expected ISO YYYY-MM-DD string")
        return value

    @field_validator("reason")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("Reason must not be blank")
        return value


class RiskValidation(Contract):
    result: RiskResult
    rejection_codes: list[Text] = Field(default_factory=list)
    detail: Text | None = None
    authorized_quantity: NonNegativeMoney | None = None
    validated_at: Instant

    @field_validator("rejection_codes")
    @classmethod
    def nonblank_codes(cls, value):
        if any(not code.strip() for code in value):
            raise ValueError("Rejection codes must not be blank")
        return value

    @model_validator(mode="after")
    def coherent(self):
        if self.result == RiskResult.REJECTED:
            if not self.rejection_codes and not (self.detail and self.detail.strip()):
                raise ValueError("Rejection requires a reason")
        if self.result != RiskResult.APPROVED and self.authorized_quantity is not None:
            raise ValueError("Only approval may carry authorized quantity")
        if self.result != RiskResult.REJECTED and self.rejection_codes:
            raise ValueError("Rejection codes require rejection")
        return self


class AgentDecision(Contract):
    decision_id: UUID
    run_id: UUID
    portfolio_id: UUID
    candle_date: date
    mode: ExecutionMode
    prediction_id: UUID | None = None
    llm_proposal: LLMProposal | None = None
    action: Action | None = None
    risk: RiskValidation | None = None
    result: DecisionResult
    order_id: UUID | None = None
    decided_at: Instant
    recorded_at: Instant

    @model_validator(mode="after")
    def coherent(self):
        if self.mode == ExecutionMode.LIVE_PAPER and self.recorded_at < self.decided_at:
            raise ValueError("Recording precedes decision")
        if self.llm_proposal is not None:
            if self.llm_proposal.candle_date != self.candle_date:
                raise ValueError("Proposal date mismatch")
            if self.action != self.llm_proposal.action:
                raise ValueError("Proposal action mismatch")
        if self.result == DecisionResult.EXECUTED:
            if self.order_id is None or self.action not in (Action.BUY, Action.SELL):
                raise ValueError("Execution requires an order and trade action")
            if self.risk is None or self.risk.result != RiskResult.APPROVED:
                raise ValueError("Execution requires risk approval")
            if not self.risk.authorized_quantity or self.risk.authorized_quantity <= 0:
                raise ValueError("Execution requires positive authorized quantity")
        elif self.order_id is not None:
            raise ValueError("Only executed decisions reference an executed order")
        if self.result == DecisionResult.REJECTED:
            if self.risk is None or self.risk.result != RiskResult.REJECTED:
                raise ValueError("Rejected decision requires rejected risk validation")
        if self.result == DecisionResult.NO_ORDER:
            if self.action not in (Action.HOLD_POSITION, Action.HOLD_CASH):
                raise ValueError("No-order decision requires hold action")
            if self.risk is None or self.risk.result != RiskResult.NOT_APPLICABLE:
                raise ValueError("No-order decision requires not-applicable risk")
        return self
