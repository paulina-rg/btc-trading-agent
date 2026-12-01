"""Portable recorded fixtures; no dependence on the host clock resolution."""

from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace

import httpx
import pytest

from app.agent.errors import AgentError
from app.agent.live.clock import measure
from app.market import client as transport_module
from app.market import timing
from app.market.client import MexcClient
from app.market.timing import ClockReading, compare
from tests.unit.test_live_clock import BASE, sample


@pytest.mark.parametrize("host_resolution", [1e-9, 0.015625])
def test_historical_provenance_does_not_use_reviewer_platform(
    monkeypatch, host_resolution
):
    monkeypatch.setattr(
        timing.time,
        "get_clock_info",
        lambda name: SimpleNamespace(resolution=host_resolution),
    )
    from tests.unit.test_live_clock import (
        test_historical_report_interval_is_compatible_but_not_current,
    )

    test_historical_report_interval_is_compatible_but_not_current()


@pytest.mark.parametrize("quantum", [1e-9, 0.015625])
def test_bracketed_nonsimultaneous_reads_allow_only_measured_uncertainty(quantum):
    first = ClockReading(0, BASE, 0.01, quantum, quantum, platform="explicit fixture")
    last = ClockReading(
        0.2,
        BASE + timedelta(seconds=0.205),
        0.21,
        quantum,
        quantum,
        platform="explicit fixture",
    )
    result = compare(first, last)
    assert (
        result["monotonic_lower_seconds"] <= 0.205 <= result["monotonic_upper_seconds"]
    )
    with pytest.raises(ValueError):
        compare(first, replace(last, utc=BASE + timedelta(seconds=2)))


def test_nanosecond_clock_still_has_datetime_representation_quantum():
    first = ClockReading(0, BASE, 0, 1e-9, 1e-9)
    last = ClockReading(0.0000004, BASE, 0.0000004, 1e-9, 1e-9)
    result = compare(first, last)
    assert result["utc_quantization_seconds"] == 2 * BASE.resolution.total_seconds()


@pytest.mark.parametrize("processing_delay", [5, 11])
def test_processing_after_reception_is_not_a_clock_jump(monkeypatch, processing_delay):
    elapsed = [0.0]
    original = transport_module._object

    def processing(pairs):
        elapsed[0] += processing_delay
        return original(pairs)

    def response(request):
        elapsed[0] += 0.2
        return httpx.Response(
            200,
            json={
                "serverTime": int((BASE + timedelta(seconds=0.1)).timestamp() * 1000)
            },
        )

    monkeypatch.setattr(transport_module, "_object", processing)
    monkeypatch.setattr(
        timing.time, "get_clock_info", lambda name: SimpleNamespace(resolution=1e-9)
    )
    with MexcClient(
        transport=httpx.MockTransport(response),
        clock=lambda: BASE + timedelta(seconds=elapsed[0]),
        monotonic=lambda: elapsed[0],
    ) as client:
        server = client.server_time()
        if processing_delay > 10:
            with pytest.raises(AgentError):
                measure(server, client.clock())
            return
        _, audit = measure(server, client.clock())
    attempt = server.receipt.attempts[-1]
    assert attempt.reception_reading.after == 0.2
    assert attempt.finished_monotonic == 5.2
    assert attempt.duration_ms == 5200
    assert attempt.processing_finished_monotonic == 5.2
    assert server.receipt.normalization_finished_monotonic == 5.2
    assert audit["processing_seconds"] == 5


@pytest.mark.parametrize(
    "change", ["missing", "backward", "unbounded", "jump", "wrong_endpoint"]
)
def test_invalid_capture_is_rejected(change):
    server = sample()
    attempt = server.receipt.attempts[0]
    if change == "missing":
        attempt = replace(attempt, start_reading=None)
    elif change == "backward":
        attempt = replace(
            attempt,
            reception_reading=replace(
                attempt.reception_reading, utc=BASE - timedelta(seconds=1)
            ),
        )
    elif change == "unbounded":
        attempt = replace(
            attempt, start_reading=replace(attempt.start_reading, after=float("inf"))
        )
    elif change == "jump":
        attempt = replace(
            attempt,
            reception_reading=replace(attempt.reception_reading, before=2, after=2),
            finished_monotonic=2,
        )
    else:
        attempt = replace(attempt, endpoint="/api/v3/ticker/price")
    server = replace(server, receipt=replace(server.receipt, attempts=(attempt,)))
    with pytest.raises(AgentError):
        measure(server, server.acquired_at)
