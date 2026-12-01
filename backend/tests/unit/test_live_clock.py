"""Interval extremes, original timestamps and clock jumps, without network."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from hashlib import sha256

import pytest

from app.agent.errors import AgentError
from app.agent.live.clock import measure
from app.market.client import RequestMetadata
from app.market.receipt import RequestReceipt, canonical
from app.market.timing import ClockReading
from app.market.types import ServerTime

BASE = datetime(2026, 12, 1, 19, 41, 12, tzinfo=UTC)


def sample(offset=0, duration=0.2, mono=None):
    initial = BASE
    received = initial + timedelta(seconds=duration)
    server = initial + timedelta(seconds=offset)
    raw = canonical({"serverTime": int(server.timestamp() * 1000)})
    metadata = RequestMetadata(
        "/api/v3/time",
        {},
        200,
        duration * 1000,
        1,
        received,
        None,
        10,
        10 + (duration if mono is None else mono),
        initial,
        "request-1",
        ClockReading(10, initial, 10, 1e-9, 1e-9, platform="fixture-linux"),
        ClockReading(
            10 + (duration if mono is None else mono),
            received,
            10 + (duration if mono is None else mono),
            1e-9,
            1e-9,
            platform="fixture-linux",
        ),
    )
    receipt = RequestReceipt(
        "request-1",
        "/api/v3/time",
        "{}",
        raw,
        sha256(raw.encode()).hexdigest(),
        (metadata,),
    )
    return ServerTime(server, received, receipt)


@pytest.mark.parametrize("offset", [-0.799, -0.5, 0, 0.5, 0.999])
def test_entire_interval_accepted(offset):
    server = sample(offset)
    cutoff, audit = measure(server, server.acquired_at)
    assert audit["verdict"] == "ACCEPTED"
    assert audit["initial_at"] == BASE.isoformat()
    assert cutoff <= BASE and cutoff <= server.time


@pytest.mark.parametrize(
    "offset,duration,mono",
    [
        (-0.801, 0.2, None),
        (1, 0.2, None),
        (1.05, 0.2, None),
        (0, 2.01, None),
        (0, 0.2, 1),
        (0, -0.1, 0.1),
    ],
)
def test_midpoint_is_insufficient_and_jumps_rejected(offset, duration, mono):
    server = sample(offset, duration, mono)
    with pytest.raises(AgentError, match="MARKET_CLOCK_COHERENCE_UNVERIFIED"):
        measure(server, max(BASE, server.acquired_at))


def test_historical_report_interval_is_compatible_but_not_current():
    initial = BASE + timedelta(microseconds=703184)
    received = BASE + timedelta(microseconds=988159)
    server = sample(0.335)
    attempt = replace(
        server.receipt.attempts[0],
        started_at=initial,
        observed_at=received,
        started_monotonic=0,
        finished_monotonic=0.2809999999590218,
        duration_ms=0.2809999999590218 * 1000,
        start_reading=ClockReading(
            0,
            initial,
            0,
            0.015625,
            0.015625,
            provenance="HISTORICAL_WINDOWS_015B",
            platform="Windows",
        ),
        reception_reading=ClockReading(
            0.2809999999590218,
            received,
            0.2809999999590218,
            0.015625,
            0.015625,
            provenance="HISTORICAL_WINDOWS_015B",
            platform="Windows",
        ),
    )
    server = replace(
        server,
        acquired_at=received,
        receipt=replace(server.receipt, attempts=(attempt,)),
    )
    _, audit = measure(server, received)
    assert audit["lower_seconds"] == -0.653159
    assert audit["upper_seconds"] == -0.367184
    with pytest.raises(AgentError):
        measure(server, received + timedelta(minutes=1))


def test_wrong_logical_request_and_midnight_are_rejected():
    server = sample()
    bad = replace(server, receipt=replace(server.receipt, request_id="unrelated"))
    with pytest.raises(AgentError):
        measure(bad, server.acquired_at)
    with pytest.raises(AgentError):
        measure(server, server.acquired_at + timedelta(days=1))


def test_compatible_offset_cannot_resolve_utc_midnight_ambiguity():
    server = sample()
    delta = BASE.replace(hour=23, minute=59, second=59, microsecond=900000) - BASE
    at = server.time + delta
    received = server.acquired_at + delta
    attempt = replace(
        server.receipt.attempts[0],
        started_at=BASE + delta,
        observed_at=received,
        start_reading=replace(
            server.receipt.attempts[0].start_reading, utc=BASE + delta
        ),
        reception_reading=replace(
            server.receipt.attempts[0].reception_reading, utc=received
        ),
    )
    raw = canonical({"serverTime": int(at.timestamp() * 1000)})
    receipt = replace(
        server.receipt,
        response_json=raw,
        response_sha256=sha256(raw.encode()).hexdigest(),
        attempts=(attempt,),
    )
    with pytest.raises(AgentError) as caught:
        measure(ServerTime(at, received, receipt), received)
    assert caught.value.clock_audit["reason"] == "Ambiguous UTC day"
