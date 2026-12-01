"""Offline request admission races, without an operational wallet or network."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Event

import pytest

from app.agent.errors import AgentError
from app.agent.live.acquisition import AcquisitionBoundary
from app.market.errors import Failure, MarketError


class Controls:
    def __init__(self):
        self.generation = 1
        self.status = "RUNNING"
        self.cooldown = {}
        self.at = datetime(2026, 12, 1, tzinfo=UTC)

    def clock(self):
        return self.at

    def read(self):
        return {
            "generation": self.generation,
            "state": {"status": self.status},
            "cooldown": self.cooldown,
        }

    def market_failure(self, error):
        # Production composition uses Controls.market_failure and its SQLite
        # transaction; this port isolates admission ordering only.
        self.cooldown = {
            "review_required": error.category == Failure.BANNED,
            "until": (self.at + timedelta(seconds=60)).isoformat(),
        }


@pytest.mark.parametrize("failure", [Failure.BANNED, Failure.RATE_LIMIT])
def test_waiter_observes_restriction_before_it_can_send(failure):
    controls = Controls()
    boundary = AcquisitionBoundary(controls)
    sent, release, queued = Event(), Event(), Event()
    calls = []

    def first():
        calls.append("sent")
        sent.set()
        if not release.wait(5):
            raise RuntimeError("test coordination timeout")
        raise MarketError(failure, retry_after=60)

    def waiter():
        queued.set()
        return boundary.call(lambda: calls.append("forbidden"), generation=1)

    with ThreadPoolExecutor(max_workers=2) as pool:
        original = pool.submit(boundary.call, first, generation=1)
        assert sent.wait(5)
        waiting = pool.submit(waiter)
        assert queued.wait(5)
        release.set()
        with pytest.raises(MarketError):
            original.result(5)
        with pytest.raises(AgentError, match="MARKET_REVIEW_REQUIRED|MARKET_COOLDOWN"):
            waiting.result(5)
    assert calls == ["sent"]


def test_stop_during_request_does_not_wait_and_invalidates_waiter():
    controls = Controls()
    boundary = AcquisitionBoundary(controls)
    sent, release = Event(), Event()

    def request():
        sent.set()
        if not release.wait(5):
            raise RuntimeError("test coordination timeout")
        return "already sent response"

    with ThreadPoolExecutor(max_workers=2) as pool:
        original = pool.submit(boundary.call, request, generation=1)
        assert sent.wait(5)
        controls.status, controls.generation = "STOPPED", 2
        waiting = pool.submit(boundary.call, lambda: "forbidden", generation=1)
        release.set()
        assert original.result(5) == "already sent response"
        with pytest.raises(AgentError, match="CONTROL_INVALIDATED"):
            waiting.result(5)


@pytest.mark.parametrize(
    ("status", "observation", "allowed"),
    [
        ("STOPPED", False, False),
        ("STOPPED", True, False),
        ("PAUSED", False, False),
        ("PAUSED", True, True),
        ("RUNNING", False, True),
    ],
)
def test_admission_status(status, observation, allowed):
    controls = Controls()
    controls.status = status
    boundary = AcquisitionBoundary(controls)
    if allowed:
        assert boundary.call(lambda: 1, generation=1, observation=observation) == 1
    else:
        with pytest.raises(AgentError, match="CONTROL_INVALIDATED"):
            boundary.call(lambda: 1, generation=1, observation=observation)
