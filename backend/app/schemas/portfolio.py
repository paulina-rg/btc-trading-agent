from typing import Literal
from uuid import UUID

from pydantic import model_validator

from app.schemas.common import (
    Contract,
    ExecutionMode,
    Instant,
    NonNegativeMoney,
    PositiveMoney,
    Strategy,
)


class Portfolio(Contract):
    portfolio_id: UUID
    mode: ExecutionMode
    strategy: Strategy
    base_currency: Literal["BTC"]
    quote_currency: Literal["USDT"]
    initial_capital: PositiveMoney
    cash: NonNegativeMoney
    quantity_btc: NonNegativeMoney
    average_entry_price: PositiveMoney | None = None
    valuation_price: PositiveMoney | None = None
    equity: NonNegativeMoney | None = None
    updated_at: Instant

    @model_validator(mode="after")
    def valuation_available(self):
        if self.quantity_btc == 0:
            if self.equity is None or self.equity != self.cash:
                raise ValueError("Cash-only equity must equal cash")
        elif self.valuation_price is None:
            if self.equity is not None:
                raise ValueError("BTC equity requires valuation price")
        elif self.equity is None:
            raise ValueError("Available valuation requires equity")
        return self


class EquitySnapshot(Contract):
    equity_snapshot_id: UUID
    portfolio_id: UUID
    mode: ExecutionMode
    valued_at: Instant
    cash: NonNegativeMoney
    quantity_btc: NonNegativeMoney
    valuation_price: PositiveMoney | None = None
    equity: NonNegativeMoney | None = None
    recorded_at: Instant

    @model_validator(mode="after")
    def coherent(self):
        if self.mode == ExecutionMode.LIVE_PAPER and self.recorded_at < self.valued_at:
            raise ValueError("Recording precedes valuation")
        if self.quantity_btc == 0:
            if self.equity is None or self.equity != self.cash:
                raise ValueError("Cash-only equity must equal cash")
        elif self.valuation_price is None:
            if self.equity is not None:
                raise ValueError("BTC equity requires valuation price")
        elif self.equity is None:
            raise ValueError("Available valuation requires equity")
        return self
