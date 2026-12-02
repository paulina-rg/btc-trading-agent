"""Verified Avance 1 inputs. Structural inspection and TR fitting only."""

import csv
import hashlib
import io
import math
import statistics
import zipfile
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

import numpy as np

from app.replay.config import fingerprint

HASHES = {
    "BTCUSDT_daily_processed.csv": (
        "ed5134fcf640fe24ac90993b82acdf96cd704f14d658b63383825e27d1c9fa7d"
    ),
    "ejemplos_y_particiones.csv": (
        "105b219b2532f2a5b5dcbd12973fb6fe07ef370ca531e606b3ec842cfcb9bb79"
    ),
    "Avance_1_Capitulo_7_BTCUSDT_MEXC.ipynb": (
        "1203764036d6939405f54ec979c5ab7eae7b5a9adfcba1e262169a0047e54c22"
    ),
    "BTCUSDT_daily_processed_extended.csv": (
        "1525d16639e91cc5fae79e9ba3f0d38268679e3faa7bd0088f4844690323751d"
    ),
}
DAY = timedelta(days=1)


def verified(raw, name):
    if hashlib.sha256(raw).hexdigest() != HASHES[name]:
        raise ValueError("ACADEMIC_HASH_MISMATCH: " + name)
    return raw


def table(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def instant(value):
    result = datetime.fromisoformat(value)
    if result.utcoffset() != timedelta(0):
        raise ValueError("Original explicit UTC required")
    return result


def reproduce(rows):
    """Same float64 pct_change and chronological lag order as notebook cell 25.

    Returns metadata and TR arrays only. No VA/TE prediction or target arrays.
    Original timestamps determine segments; date flooring is metadata only.
    """
    rows = sorted(rows, key=lambda r: instant(r["open_time"]))
    from app.replay.data import OriginalClose, segmented_windows

    count = sum(
        1
        for _ in segmented_windows(
            OriginalClose(instant(r["open_time"]), Decimal(r["close"])) for r in rows
        )
    )
    train_end, val_end = int(np.floor(count * 0.70)), int(np.floor(count * 0.85))
    metadata, train_x, train_y = [], [], []
    segment, returns, dates, closes = 0, [], [], []
    previous = None
    indicators = 0
    for row in rows:
        at = instant(row["open_time"])
        close = float(row["close"])
        if not math.isfinite(close) or close <= 0:
            raise ValueError("Invalid original close")
        contiguous = previous is not None and at - previous[0] == DAY
        if previous is not None and at <= previous[0]:
            raise ValueError("Duplicate original timestamp")
        if not contiguous:
            segment += 1
            returns, dates, closes = [], [], []
        closes.append(close)
        if contiguous:
            ret = float(np.float64(close) / np.float64(previous[1]) - 1)
            returns.append(ret)
            dates.append(at.replace(hour=0, minute=0, second=0, microsecond=0))
            if not row["return"] or not math.isclose(
                ret, float(row["return"]), rel_tol=0, abs_tol=1e-14
            ):
                raise ValueError("Original returns differ from pct_change")
        elif row["return"]:
            raise ValueError("Discontinuous return was not invalidated")
        if int(row["segmento"]) != segment:
            raise ValueError("Original segmentation differs")
        if len(closes) >= 20:
            if not math.isclose(
                statistics.mean(closes[-20:]), float(row["sma_20"]), rel_tol=1e-12
            ):
                raise ValueError("Original SMA differs")
            indicators += 1
        if len(returns) >= 20 and not math.isclose(
            statistics.stdev(returns[-20:]),
            float(row["volatility_20"]),
            rel_tol=1e-10,
            abs_tol=1e-14,
        ):
            raise ValueError("Original sample volatility differs")
        if len(returns) >= 21:
            target = dates[-1]
            partition = (
                "TR"
                if len(metadata) < train_end
                else ("VA" if len(metadata) < val_end else "TE_RESERVED")
            )
            metadata.append(
                dict(
                    segment_id=str(segment),
                    emission_date=str(dates[-2]),
                    target_date=str(target),
                    input_start_date=str(dates[-21]),
                    input_end_date=str(dates[-2]),
                    partition=partition,
                )
            )
            if partition == "TR":
                train_x.append(returns[-21:-1])
                train_y.append(returns[-1])
        previous = at, close
    return (
        metadata,
        np.array(train_x, dtype=np.float64),
        np.array(train_y, dtype=np.float64),
        indicators,
    )


class AcademicData:
    def __init__(self, archive, extended):
        with zipfile.ZipFile(archive) as z:
            raw = {}
            for name in list(HASHES)[:3]:
                matches = [n for n in z.namelist() if n.rsplit("/", 1)[-1] == name]
                if len(matches) != 1:
                    raise ValueError("Missing or ambiguous academic member")
                raw[name] = verified(z.read(matches[0]), name)
        name = "BTCUSDT_daily_processed_extended.csv"
        extended_raw = verified(Path(extended).read_bytes(), name)
        self.original = table(raw["BTCUSDT_daily_processed.csv"])
        self.extended = table(extended_raw)
        self.partitions = table(raw["ejemplos_y_particiones.csv"])
        meta, self.train_x, self.train_y, indicators = reproduce(self.original)
        if meta != self.partitions:
            raise ValueError("Exact original partition table mismatch")
        counts = dict(Counter(r["partition"] for r in meta))
        if counts != {"TR": 2265, "VA": 485, "TE_RESERVED": 486}:
            raise ValueError("Partition count mismatch")
        if len(self.extended) != 3311 or len(self.extended) < len(self.original):
            raise ValueError("Extended row count mismatch")
        numeric = ("open", "high", "low", "close")
        volume_differences = Counter()
        volume_maximum = {}
        for left, right in zip(self.original, self.extended):
            if any(
                left[k] != right[k]
                for k in ("date", "open_time", "close_time", "segmento")
            ) or any(Decimal(left[k]) != Decimal(right[k]) for k in numeric):
                raise ValueError("Extended original observations mismatch")
            for key in ("volume", "quote_volume"):
                difference = abs(Decimal(left[key]) - Decimal(right[key]))
                if difference:
                    volume_differences[key] += 1
                    volume_maximum[key] = max(
                        volume_maximum.get(key, Decimal(0)), difference
                    )
        if dict(volume_differences) != {
            "quote_volume": 26,
            "volume": 5,
        } or volume_maximum != {
            "quote_volume": Decimal("2E-7"),
            "volume": Decimal("4E-12"),
        }:
            raise ValueError("Unreviewed extended volume correspondence")
        times = [instant(r["open_time"]) for r in self.extended]
        if any(b <= a for a, b in zip(times, times[1:])):
            raise ValueError("Extended timestamps unordered")
        self.evidence = dict(
            provenance="VERIFIED_ACADEMIC_INPUTS_NO_TE_EVALUATION",
            hashes=HASHES,
            original_rows=len(self.original),
            extended_rows=len(self.extended),
            partitions=counts,
            exact_partition_table=True,
            prices_timestamps_segments_equal=True,
            volume_differences=dict(volume_differences),
            volume_maximum_difference={k: str(v) for k, v in volume_maximum.items()},
            replay_observations=(
                "original CSV; extended file is provenance comparison only"
            ),
            tr_segments=dict(
                Counter(r["segment_id"] for r in meta if r["partition"] == "TR")
            ),
            indicators_checked=indicators,
            te_predictions=0,
            qwen_proposals=0,
        )

    def fit_linear(self):
        import importlib.metadata

        from sklearn.linear_model import LinearRegression

        if self.train_x.shape != (2265, 20) or self.train_y.shape != (2265,):
            raise ValueError("TR-only fitting dimensions required")
        model = LinearRegression().fit(self.train_x, self.train_y)
        value = dict(
            model="LinearRegression()",
            coefficients=model.coef_.tolist(),
            intercept=float(model.intercept_),
            partition="TR",
            examples=2265,
            input="20 simple returns chronological; no scaling",
            training_hash=hashlib.sha256(
                self.train_x.tobytes() + self.train_y.tobytes()
            ).hexdigest(),
            dataset_hashes=HASHES,
            versions={
                n: importlib.metadata.version(n)
                for n in ("numpy", "scikit-learn", "scipy")
            },
        )
        return value | {"fingerprint": fingerprint(value)}

    def replay_candles(self):
        """TE observations + 21 context candles; no future descriptive columns.

        Only UTC-midnight segment 3 is adapted. Original close_time is checked,
        never blindly rounded. Inclusive close gets exactly one millisecond.
        """
        from app.schemas.market import MarketCandle

        selected = [
            r for r in self.original if "2025-06-18" <= r["date"][:10] <= "2026-11-06"
        ]
        result = []
        close_conventions = Counter()
        for row in selected:
            opened, closed = instant(row["open_time"]), instant(row["close_time"])
            if opened.hour or opened.minute or opened.second or opened.microsecond:
                raise ValueError("Replay requires midnight original observations")
            if closed == opened + DAY:
                close_conventions["exclusive"] += 1
            elif closed + timedelta(milliseconds=1) == opened + DAY:
                close_conventions["inclusive_millisecond"] += 1
            else:
                raise ValueError("Unrecognized original close interval")
            result.append(
                MarketCandle(
                    symbol="BTCUSDT",
                    interval="1d",
                    candle_date=opened.date(),
                    open_time=opened,
                    close_time=opened + DAY,
                    **{k: row[k] for k in ("open", "high", "low", "close")},
                    volume_base=row["volume"],
                    volume_quote=row["quote_volume"],
                )
            )
        if len(result) != 507 or any(
            b.open_time - a.open_time != DAY for a, b in zip(result, result[1:])
        ):
            raise ValueError("Exact 21-context + 486-target intervals required")
        self.evidence["replay_close_conventions"] = dict(close_conventions)
        return result
