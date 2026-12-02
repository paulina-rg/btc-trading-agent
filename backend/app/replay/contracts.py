"""Historical strategy extension without changing operational enums or SQLite."""

from datetime import date
from typing import Literal

from pydantic import model_validator

from app.risk.config import Frozen, ResultNonNegative, ResultPositive
from app.risk.types import (
    ExecutionQuote,
    Identity,
    MarketConstraints,
    OrderPlan,
    PositionProtection,
)
from app.schemas.common import Action, Instant


class ReplayIdentity(Identity):
    mode: Literal["HISTORICAL_REPLAY"]
    strategy: Literal["LSTM_REFERENCE", "LLM_AGENT", "LINEAR_REFERENCE"]


class ReplayProtection(PositionProtection):
    identity: ReplayIdentity


class ReplayPlan(OrderPlan):
    identity: ReplayIdentity
    protection: ReplayProtection | None


class NativeAction(Frozen):
    action: Action


class ObservedDay(Frozen):
    candle_date: date


class FinancialPortfolio(Frozen):
    cash: ResultNonNegative
    quantity_btc: ResultNonNegative
    equity: ResultPositive
    valuation_price: ResultPositive

    @model_validator(mode="after")
    def coherent(self):
        from decimal import localcontext

        from app.risk.config import ARITHMETIC

        with localcontext(ARITHMETIC):
            if self.equity != self.cash + self.quantity_btc * self.valuation_price:
                raise ValueError("Inconsistent financial valuation")
        return self


class NativeContext(Frozen):
    identity: ReplayIdentity
    effective_at: Instant
    candle: ObservedDay
    proposal: NativeAction
    portfolio: FinancialPortfolio
    quote: ExecutionQuote
    constraints: MarketConstraints
    evidence_scope: Literal["SYNTHETIC_DIAGNOSTIC"]
    evidence: dict
