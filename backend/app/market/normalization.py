"""Conversión exacta y validación temporal, siempre con referencia explícita."""

import re
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal, InvalidOperation

from pydantic import ValidationError

from app.market.errors import Failure, MarketError
from app.schemas.market import MarketCandle

EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
DAY = timedelta(days=1)


def instant(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise MarketError(Failure.TEMPORAL)
    return value.astimezone(UTC)


def milliseconds(value) -> datetime:
    if type(value) is not int or value < 0:
        raise MarketError(Failure.STRUCTURE)
    try:
        return EPOCH + timedelta(milliseconds=value)
    except OverflowError:
        raise MarketError(Failure.STRUCTURE) from None


def decimal_value(value, *, positive=False) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise MarketError(Failure.STRUCTURE)
    if isinstance(value, str) and not re.fullmatch(
        r"[+-]?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?", value
    ):
        raise MarketError(Failure.STRUCTURE)
    try:
        result = Decimal(value)
    except (InvalidOperation, ValueError):
        raise MarketError(Failure.STRUCTURE) from None
    if not result.is_finite() or result < 0 or (positive and result == 0):
        raise MarketError(Failure.STRUCTURE)
    return result


def normalize_klines(payload) -> tuple[MarketCandle, ...]:
    if not isinstance(payload, list) or len(payload) > 500:
        raise MarketError(Failure.STRUCTURE)
    result = []
    for row in payload:
        if not isinstance(row, list) or len(row) != 8:
            raise MarketError(Failure.STRUCTURE)
        opened, raw_close = milliseconds(row[0]), milliseconds(row[6])
        if opened.time() != time():
            raise MarketError(Failure.TEMPORAL)
        try:
            closed = opened + DAY
        except OverflowError:
            raise MarketError(Failure.TEMPORAL) from None
        if raw_close not in (closed, closed - timedelta(milliseconds=1)):
            raise MarketError(Failure.TEMPORAL)
        try:
            result.append(
                MarketCandle(
                    symbol="BTCUSDT",
                    interval="1d",
                    candle_date=opened.date(),
                    open_time=opened,
                    close_time=closed,
                    open=decimal_value(row[1], positive=True),
                    high=decimal_value(row[2], positive=True),
                    low=decimal_value(row[3], positive=True),
                    close=decimal_value(row[4], positive=True),
                    volume_base=decimal_value(row[5]),
                    volume_quote=decimal_value(row[7]),
                )
            )
        except ValidationError:
            raise MarketError(Failure.STRUCTURE) from None
    return tuple(result)


def closed_candles(candles, *, cutoff: datetime) -> tuple[MarketCandle, ...]:
    cutoff = instant(cutoff)
    unique = {}
    for item in candles:
        try:
            candle = MarketCandle.model_validate(item.model_dump())
        except (ValidationError, AttributeError):
            raise MarketError(Failure.STRUCTURE) from None
        if candle.open_time > cutoff:
            raise MarketError(Failure.TEMPORAL)
        previous = unique.get(candle.candle_date)
        if previous is not None and previous != candle:
            raise MarketError(Failure.TEMPORAL)
        unique[candle.candle_date] = candle
    ordered = sorted(unique.values(), key=lambda c: c.open_time)
    closed = tuple(c for c in ordered if c.close_time <= cutoff)
    validate_continuity(closed)
    return closed


def validate_continuity(candles):
    for previous, current in zip(candles, candles[1:]):
        if current.open_time != previous.close_time:
            raise MarketError(Failure.TEMPORAL)


def recent_window(candles, *, cutoff: datetime) -> tuple[MarketCandle, ...]:
    cutoff = instant(cutoff)
    closed = closed_candles(candles, cutoff=cutoff)
    expected = cutoff.replace(hour=0, minute=0, second=0, microsecond=0)
    if closed and closed[-1].close_time != expected:
        raise MarketError(Failure.STALE)
    if len(closed) < 21:
        raise MarketError(Failure.INSUFFICIENT)
    return closed[-21:]


def check_age(candle: MarketCandle, *, reference: datetime, tolerance: timedelta):
    reference = instant(reference)
    if not isinstance(tolerance, timedelta) or tolerance < timedelta(0):
        raise ValueError("Nonnegative caller-supplied tolerance required")
    if candle.close_time > reference:
        raise MarketError(Failure.TEMPORAL)
    if reference - candle.close_time > tolerance:
        raise MarketError(Failure.STALE)
