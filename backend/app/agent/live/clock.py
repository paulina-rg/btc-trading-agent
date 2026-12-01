"""Approved interval clock policy, separate from frozen financial policies."""

import json
import math
from datetime import timedelta
from hashlib import sha256

from app.agent.errors import AgentError
from app.db.session import ROOT
from app.market.normalization import milliseconds
from app.market.timing import compare


def _strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate clock policy field")
        result[key] = value
    return result


def policy():
    try:
        raw = (ROOT / "config/agent-clock-v1.json").read_bytes()
        value = json.loads(raw, object_pairs_hook=_strict_object)
    except (OSError, ValueError) as error:
        raise AgentError("CLOCK_POLICY_INVALID") from error
    expected = {
        "identifier": "agent-clock",
        "version": 1,
        "absolute_tolerance_seconds": 1,
        "initial_consecutive_samples": 3,
        "server_resolution_seconds": 0.001,
        "estimator": "server-minus-reception;server-plus-resolution-minus-start",
        "authorization": "Prompt 015.B.1; explicit responsible authorization",
    }
    fingerprint = sha256(
        json.dumps(expected, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    expected["fingerprint"] = fingerprint
    if value != expected or any(
        type(value[k]) is not type(v) for k, v in expected.items()
    ):
        raise AgentError("CLOCK_POLICY_INVALID")
    return value


def measure(server, now):
    approved = policy()
    audit = {
        "policy": approved,
        "server_time": server.time.isoformat(),
        "verdict": "REJECTED",
    }
    try:
        receipt = server.receipt
        audit["receipt"] = receipt.audit()
        attempt = receipt.verify("/api/v3/time", {})
        payload = json.loads(receipt.response_json)
        if milliseconds(payload["serverTime"]) != server.time:
            raise ValueError("Server timestamp mismatch")
        initial, received = attempt.started_at, attempt.observed_at
        duration = attempt.reception_reading.after - attempt.started_monotonic
        successful_duration = attempt.finished_monotonic - attempt.started_monotonic
        utc_duration = (received - initial).total_seconds()
        timing = compare(attempt.start_reading, attempt.reception_reading)
        if (
            attempt.start_reading.utc != initial
            or attempt.reception_reading.utc != received
            or attempt.started_monotonic != attempt.start_reading.before
            or attempt.finished_monotonic < attempt.reception_reading.after
        ):
            raise ValueError("Clock endpoint binding mismatch")
        lower = (server.time - received).total_seconds()
        upper = (server.time + timedelta(milliseconds=1) - initial).total_seconds()
        audit.update(
            request_id=receipt.request_id,
            initial_at=initial.isoformat(),
            received_at=received.isoformat(),
            monotonic_seconds=duration,
            successful_seconds=successful_duration,
            utc_seconds=utc_duration,
            lower_seconds=lower,
            upper_seconds=upper,
            center_seconds=(lower + upper) / 2,
            uncertainty_seconds=(upper - lower) / 2,
            timing=timing,
            processing_seconds=None
            if attempt.processing_finished_monotonic is None
            else attempt.processing_finished_monotonic
            - attempt.reception_reading.after,
        )
        if (
            server.acquired_at != received
            or not all(math.isfinite(v) for v in (duration, utc_duration, lower, upper))
            or duration < 0
            or utc_duration < 0
            or duration > 10
            or not math.isfinite(successful_duration)
            or successful_duration > 10
            or successful_duration < duration
            or not -1 <= lower <= upper <= 1
            or received > now
            or (now - received).total_seconds() > 30
        ):
            raise ValueError("Clock interval or acquisition inconsistent")
        # A possible crossing of midnight cannot authorize either daily window.
        if (
            len(
                {
                    initial.date(),
                    received.date(),
                    server.time.date(),
                    (server.time + timedelta(milliseconds=1)).date(),
                    now.date(),
                }
            )
            != 1
        ):
            raise ValueError("Ambiguous UTC day")
        cutoff = min(initial, received, server.time)
        audit.update(
            verdict="ACCEPTED",
            reason="FULL_INTERVAL_WITHIN_APPROVED_TOLERANCE",
            effective_cutoff=cutoff.isoformat(),
        )
        return cutoff, audit
    except (AttributeError, TypeError, KeyError, ValueError, OverflowError) as error:
        audit["reason"] = str(error)
        failure = AgentError("MARKET_CLOCK_COHERENCE_UNVERIFIED")
        failure.clock_audit = audit
        raise failure from error
