"""Decision views contain closed history only; raw timestamps are never repaired."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.market.indicators import build_snapshot
from app.risk.config import bounded
from app.schemas.market import MarketCandle

DAY = timedelta(days=1)


@dataclass(frozen=True)
class OriginalClose:
    opened_at: datetime
    close: Decimal

    def __post_init__(self):
        if self.opened_at.utcoffset() != timedelta(0) or bounded(self.close) <= 0:
            raise ValueError("Positive original close and explicit UTC required")


def segmented_windows(rows):
    """Original Avance 1 convention: 20 returns, within a single 24h segment.

    Yields target timestamps and the 21 previous closes. The target transition
    must also be 24h. An 8h/48h transition invalidates its return and all windows
    requiring it. No missing observations or timestamps are normalized.
    """
    window = []
    previous = None
    for row in rows:
        if previous is not None and row.opened_at <= previous.opened_at:
            raise ValueError("Original observations must be strictly chronological")
        contiguous = previous is not None and row.opened_at - previous.opened_at == DAY
        if contiguous and len(window) == 21:
            yield row.opened_at, tuple(window)
        if not contiguous:
            window = []
        window.append(row)
        window = window[-21:]
        previous = row


@dataclass(frozen=True)
class DecisionView:
    candles: tuple[MarketCandle, ...]

    @property
    def snapshot(self):
        return build_snapshot(self.candles)

    @property
    def cutoff(self):
        return self.candles[-1].close_time


class HistoricalData:
    def __init__(self, candles):
        # Copy untrusted/mutable public models at the boundary.
        self.__rows = tuple(
            MarketCandle.model_validate(c.model_dump()) for c in candles
        )
        if len(self.__rows) < 22:
            raise ValueError("At least 21 context candles and one target required")
        from app.replay.config import fingerprint

        self.fingerprint = fingerprint([c.model_dump(mode="json") for c in self.__rows])
        for left, right in zip(self.__rows, self.__rows[1:]):
            if right.open_time - left.open_time != DAY:
                raise ValueError(
                    "Replay target/context continuity requires exactly 24h"
                )

    def decision(self, index):
        if not 21 <= index < len(self.__rows):
            raise ValueError("Invalid target index")
        return DecisionView(
            tuple(c.model_copy(deep=True) for c in self.__rows[index - 21 : index])
        )

    def opening(self, index, proof, *, identity=None):
        from app.replay.phases import PhaseProof

        if type(proof) is not PhaseProof:
            raise ValueError("Opening requires persisted decision")
        proof.verify(
            "DECISION_COMMITTED",
            self.__rows[index].candle_date,
            identity=identity,
            dataset=self.fingerprint,
        )
        return self.__rows[index].open

    def closing(self, index, proof, *, identity=None):
        from app.replay.phases import PhaseProof

        if type(proof) is not PhaseProof:
            raise ValueError("Full candle requires resolved opening")
        proof.verify(
            "OPEN_RESOLVED",
            self.__rows[index].candle_date,
            identity=identity,
            dataset=self.fingerprint,
        )
        return self.__rows[index].model_copy(deep=True)


def synthetic_candles(fixture="short"):
    """Backend-owned fixture, outside original partition dates. Never accepts a CSV."""
    start = datetime(2035, 1, 1, tzinfo=UTC)
    closes = [Decimal(58000 + i * 100) for i in range(21)]
    counts = {
        "short": 8,
        "medium": 48,
        "long": 486,
        "gaps": 8,
        "postfill-official": 8,
        "postfill-sensitivity": 8,
    }
    if fixture not in counts:
        raise ValueError("Only backend-owned synthetic fixtures are authorized")
    pattern = (60500, 61000, 59000, 62000, 60000, 64000, 61000, 63000)
    closes += [Decimal(pattern[i % 8]) for i in range(counts[fixture])]
    result = []
    for i, close in enumerate(closes):
        opening = closes[i - 1] if i else close
        high, low = max(opening, close) + 100, min(opening, close) - 100
        if i >= 21 and (i - 21) % 8 == 2:
            high, low = Decimal(68000), Decimal(54000)
        if i == 22 and fixture == "gaps":
            opening, high, low, close = map(Decimal, (300000, 310000, 250000, 280000))
        if i == 22 and fixture.startswith("postfill-"):
            opening = Decimal(
                "55635.43" if fixture == "postfill-official" else "55518.50"
            )
            high, low, close = map(Decimal, (62000, 55000, 58000))
        at = start + i * DAY
        result.append(
            MarketCandle(
                symbol="BTCUSDT",
                interval="1d",
                candle_date=at.date(),
                open_time=at,
                close_time=at + DAY,
                open=opening,
                high=high,
                low=low,
                close=close,
                volume_base="10",
                volume_quote=None,
            )
        )
    return result
