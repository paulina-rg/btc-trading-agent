"""21 cierres -> 20 rendimientos simples; sin escaladores ni inferencia."""

import math
from decimal import Context, Decimal, DecimalException, localcontext
from statistics import stdev

from pydantic import ValidationError

from app.market.errors import Failure, MarketError
from app.market.normalization import validate_continuity
from app.schemas.market import MarketCandle, MarketSnapshot


def build_snapshot(candles) -> MarketSnapshot:
    if len(candles) != 21:
        raise MarketError(Failure.INSUFFICIENT)
    try:
        candles = [MarketCandle.model_validate(c.model_dump()) for c in candles]
        validate_continuity(candles)
        # Context nuevo: precisión, redondeo, exponentes y traps independientes.
        with localcontext(Context(prec=50)):
            closes = [c.close for c in candles]
            returns = [float(b / a - 1) for a, b in zip(closes, closes[1:])]
            sma = sum(closes[1:], Decimal(0)) / Decimal(20)
            distance = float(closes[-1] / sma - 1)
            volatility = stdev(returns)  # Muestral, denominador n-1.
        if not all(math.isfinite(v) for v in [*returns, distance, volatility]):
            raise MarketError(Failure.STRUCTURE)
        return MarketSnapshot(
            symbol="BTCUSDT",
            candle_date=candles[-1].candle_date,
            close=closes[-1],
            returns20=returns,
            sma20=sma,
            sma20_distance=distance,
            volatility20=volatility,
        )
    except (ValidationError, DecimalException, OverflowError, AttributeError):
        raise MarketError(Failure.STRUCTURE) from None
