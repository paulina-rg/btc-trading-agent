"""New acquisition admission using real persistent controls and mock HTTP."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event

import httpx
import pytest

from app.agent.errors import AgentError
from app.agent.live.acquisition import AcquisitionBoundary
from app.market.client import MexcClient
from app.market.errors import Failure, MarketError
from tests.agent_fixtures import assembly


@pytest.mark.parametrize("status", [418, 429])
def test_provider_failure_persists_before_waiting_request_and_survives_start(status):
    env = assembly()
    entered, release = Event(), Event()
    calls = []

    def transport(request):
        calls.append(request.url.path)
        entered.set()
        if not release.wait(10):
            raise RuntimeError("test coordination timeout")
        return httpx.Response(status, headers={"Retry-After": "120"})

    try:
        admission = AcquisitionBoundary(env.agent.controls)
        generation = env.agent.controls.read()["generation"]
        with MexcClient(transport=httpx.MockTransport(transport)) as client:
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(
                    admission.call, client.ticker, generation=generation
                )
                assert entered.wait(10)
                waiting = pool.submit(
                    admission.call, client.ticker, generation=generation
                )
                release.set()
                with pytest.raises(MarketError) as error:
                    first.result(10)
                assert error.value.category == (
                    Failure.BANNED if status == 418 else Failure.RATE_LIMIT
                )
                with pytest.raises(
                    AgentError, match="MARKET_REVIEW_REQUIRED|MARKET_COOLDOWN"
                ):
                    waiting.result(10)
        before = env.agent.controls.read()["cooldown"]
        assert before["review_required"] is (status == 418)
        env.agent.controls.change("STOPPED")
        with pytest.raises(AgentError, match="START_BLOCKED|MARKET_COOLDOWN"):
            env.agent.controls.change("RUNNING")
        assert env.agent.controls.read()["cooldown"] == before
        assert calls == ["/api/v3/ticker/price"]
    finally:
        env.boundary.close()


def test_human_stop_does_not_wait_for_market_request():
    env = assembly()
    entered, release = Event(), Event()

    def transport(request):
        entered.set()
        if not release.wait(10):
            raise RuntimeError("test coordination timeout")
        return httpx.Response(200, json={"symbol": "BTCUSDT", "price": "60000"})

    try:
        admission = AcquisitionBoundary(env.agent.controls)
        generation = env.agent.controls.read()["generation"]
        with MexcClient(transport=httpx.MockTransport(transport)) as client:
            with ThreadPoolExecutor(max_workers=2) as pool:
                request = pool.submit(
                    admission.call, client.ticker, generation=generation
                )
                assert entered.wait(10)
                stop = pool.submit(env.agent.controls.change, "STOPPED")
                try:
                    # Completion while the transport remains blocked proves
                    # controls do not acquire the market admission lock.
                    assert stop.result(5)["status"] == "STOPPED"
                finally:
                    release.set()
                assert request.result(10).symbol == "BTCUSDT"
        with pytest.raises(AgentError, match="CONTROL_INVALIDATED"):
            admission.call(lambda: pytest.fail("must not send"), generation=generation)
    finally:
        env.boundary.close()
