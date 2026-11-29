from datetime import date, time, timedelta
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.schemas.common import (
    Contract,
    Finite,
    Instant,
    NonNegativeMoney,
    PositiveMoney,
    Symbol,
)


class MarketCandle(Contract):
    symbol: Symbol
    interval: Literal["1d"]
    candle_date: date
    open_time: Instant
    close_time: Instant
    open: PositiveMoney
    high: PositiveMoney
    low: PositiveMoney
    close: PositiveMoney
    volume_base: NonNegativeMoney
    volume_quote: NonNegativeMoney | None = None

    @model_validator(mode="after")
    def coherent(self):
        if self.open_time.time() != time() or self.open_time.date() != self.candle_date:
            raise ValueError("Candle must open at midnight UTC on candle_date")
        if self.close_time != self.open_time + timedelta(days=1):
            raise ValueError("Expected one-day half-open interval")
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("Inconsistent high")
        if self.low > min(self.open, self.close):
            raise ValueError("Inconsistent low")
        return self


class MarketSnapshot(Contract):
    symbol: Symbol
    candle_date: date
    close: PositiveMoney
    returns20: Annotated[
        list[Annotated[Finite, Field(gt=-1)]], Field(min_length=20, max_length=20)
    ]
    sma20: PositiveMoney
    sma20_distance: Finite
    volatility20: Annotated[Finite, Field(ge=0)]
