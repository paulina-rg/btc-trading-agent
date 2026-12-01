"""Captured clock provenance and sequential-read bounds, not drift tolerance."""

import math
import platform
import time
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ClockReading:
    before: float
    utc: datetime
    after: float
    utc_resolution: float
    monotonic_resolution: float
    representation_resolution: float = 0.000001
    provenance: str = "PAIRED_V1"
    platform: str = ""

    def validate(self):
        values = (
            self.before,
            self.after,
            self.utc_resolution,
            self.monotonic_resolution,
            self.representation_resolution,
        )
        if (
            not all(math.isfinite(v) for v in values)
            or self.before > self.after
            or min(values[2:]) <= 0
            or self.utc.utcoffset() is None
            or self.representation_resolution != datetime.resolution.total_seconds()
            or self.provenance not in ("PAIRED_V1", "HISTORICAL_WINDOWS_015B")
        ):
            raise ValueError("Unbounded clock reading")


def capture(clock, monotonic):
    before = monotonic()
    utc = clock()
    after = monotonic()
    return ClockReading(
        before,
        utc,
        after,
        time.get_clock_info("time").resolution,
        time.get_clock_info("monotonic").resolution,
        platform=platform.system(),
    )


def compare(start, received):
    start.validate()
    received.validate()
    if (
        start.provenance != received.provenance
        or start.platform != received.platform
        or start.after > received.before
    ):
        raise ValueError("Clock sequence mismatch")
    utc = (received.utc - start.utc).total_seconds()
    # Two endpoint quantizations; datetime representation is a distinct limit.
    quantization = sum(
        max(r.utc_resolution, r.representation_resolution) for r in (start, received)
    )
    mono_quantization = start.monotonic_resolution + received.monotonic_resolution
    lower = received.before - start.after - mono_quantization
    upper = received.after - start.before + mono_quantization
    if utc < 0 or lower > utc + quantization or upper < utc - quantization:
        raise ValueError("Incompatible UTC and monotonic intervals")
    return {
        "utc_seconds": utc,
        "monotonic_lower_seconds": lower,
        "monotonic_upper_seconds": upper,
        "utc_quantization_seconds": quantization,
        "sequential_read_uncertainty_seconds": (start.after - start.before)
        + (received.after - received.before),
        "provenance": start.provenance,
    }
