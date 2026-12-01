"""Barrier-driven interleaving: response binding never reads global history."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Event

import httpx
import pytest

from app.market.client import MexcClient


@pytest.mark.parametrize("other", ["time", "ticker", "klines", "rules"])
def test_request_local_attempts_survive_interleaved_success(other):
    entered, release = Event(), Event()

    def transport(request):
        if request.headers.get("unused"):
            raise AssertionError
        path = request.url.path
        if path == "/api/v3/ticker/price" and not entered.is_set():
            entered.set()
            assert release.wait(5)
        if path == "/api/v3/time":
            payload = {"serverTime": 1796151600000}
        elif path == "/api/v3/klines":
            payload = []
        elif path == "/api/v3/exchangeInfo":
            payload = {
                "symbols": [
                    {"symbol": "BTCUSDT", "baseAsset": "BTC", "quoteAsset": "USDT"}
                ]
            }
        else:
            payload = {"symbol": "BTCUSDT", "price": "60000"}
        return httpx.Response(200, json=payload)

    with (
        MexcClient(
            transport=httpx.MockTransport(transport), clock=lambda: datetime.now(UTC)
        ) as client,
        ThreadPoolExecutor(2) as pool,
    ):
        first = pool.submit(client.ticker)
        assert entered.wait(5)
        method = {
            "time": client.server_time,
            "ticker": client.ticker,
            "klines": client.daily_klines,
            "rules": client.symbol_rules,
        }[other]
        try:
            second = pool.submit(method).result(timeout=5)
        finally:
            release.set()
        ticker = first.result(timeout=5)
        assert ticker.receipt.request_id != second.receipt.request_id
        assert len(ticker.receipt.attempts) == 1
        ticker.receipt.verify("/api/v3/ticker/price", {"symbol": "BTCUSDT"})
        assert client.metadata[-1].logical_request_id == ticker.receipt.request_id
