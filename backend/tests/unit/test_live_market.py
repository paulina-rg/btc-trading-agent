"""Public HTTP fixtures only; no model or network activity."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import httpx
import pytest

from app.agent.errors import AgentError
from app.agent.live.market import acquire_ticker, paper_constraints
from app.market.client import MexcClient
from app.market.types import SymbolRules

NOW = datetime(2026, 12, 1, 12, tzinfo=UTC)


def fields():
    return dict(
        symbol="BTCUSDT",
        baseAsset="BTC",
        quoteAsset="USDT",
        status="1",
        isSpotTradingAllowed=True,
        tradeSideType="1",
        orderTypes=["MARKET"],
        baseAssetPrecision=8,
        quoteAssetPrecision=8,
        filters=[],
        baseSizePrecision="0.00000001",
        quoteAmountPrecisionMarket="1",
        maxQuoteAmountMarket="1000000",
    )


def test_paper_step_is_independent_of_minimum():
    result = paper_constraints(SymbolRules(fields(), NOW))
    assert result.quantity_step == Decimal("0.000001")
    assert result.min_quantity == Decimal("0.00000001")
    assert result.synthetic is False


@pytest.mark.parametrize(
    "key", ["symbol", "baseAsset", "quoteAsset", "status", "tradeSideType"]
)
def test_incompatible_metadata(key):
    f = fields() | {key: "wrong"}
    with pytest.raises(AgentError):
        paper_constraints(SymbolRules(f, NOW))


@pytest.mark.parametrize(
    "key",
    [
        "baseSizePrecision",
        "quoteAmountPrecisionMarket",
        "maxQuoteAmountMarket",
        "baseAssetPrecision",
        "quoteAssetPrecision",
        "filters",
    ],
)
def test_missing_metadata_blocks(key):
    f = fields()
    del f[key]
    with pytest.raises(AgentError):
        paper_constraints(SymbolRules(f, NOW))


@pytest.mark.parametrize("step", ["0.001", "0", "NaN", "0.0000003"])
def test_incompatible_explicit_lattice(step):
    f = fields() | {
        "filters": [
            {
                "filterType": "LOT_SIZE",
                "minQty": "0.001",
                "maxQty": "100",
                "stepSize": step,
            }
        ]
    }
    with pytest.raises(AgentError, match="PAPER_INCREMENT_INCOMPATIBLE"):
        paper_constraints(SymbolRules(f, NOW))


def test_unknown_filter_blocks():
    f = fields() | {"filters": [{"filterType": "NEW_FILTER"}]}
    with pytest.raises(AgentError, match="MARKET_FILTER_UNVERIFIED"):
        paper_constraints(SymbolRules(f, NOW))


@pytest.mark.parametrize("ratio", ["0.005", "0.0005"])
def test_official_percent_price_filter_matches_frozen_paper_convention(ratio):
    f = fields() | {
        "filters": [
            {
                "filterType": "PERCENT_PRICE_BY_SIDE",
                "bidMultiplierUp": ratio,
                "askMultiplierDown": ratio,
            }
        ]
    }
    result = paper_constraints(SymbolRules(f, NOW))
    assert result.verified and not result.synthetic
    assert result.quantity_step == Decimal("0.000001")


@pytest.mark.parametrize(
    ("bid", "ask", "code"),
    [
        ("0.0001", "0.005", "PAPER_PRICE_FILTER_INCOMPATIBLE"),
        ("0.005", "0.0001", "PAPER_PRICE_FILTER_INCOMPATIBLE"),
        ("NaN", "0.005", "MARKET_FILTER_UNVERIFIED"),
        ("-1", "0.005", "MARKET_FILTER_UNVERIFIED"),
        (True, "0.005", "MARKET_FILTER_UNVERIFIED"),
        (0.005, "0.005", "MARKET_FILTER_UNVERIFIED"),
    ],
)
def test_percent_price_filter_rejects_incompatible_or_invalid_limits(bid, ask, code):
    f = fields() | {
        "filters": [
            {
                "filterType": "PERCENT_PRICE_BY_SIDE",
                "bidMultiplierUp": bid,
                "askMultiplierDown": ask,
            }
        ]
    }
    with pytest.raises(AgentError, match=code):
        paper_constraints(SymbolRules(f, NOW))


def test_percent_price_filter_with_unknown_applicability_still_blocks():
    f = fields() | {
        "filters": [
            {
                "filterType": "PERCENT_PRICE_BY_SIDE",
                "bidMultiplierUp": "0.005",
                "askMultiplierDown": "0.005",
                "unverified_extra": "1",
            }
        ]
    }
    with pytest.raises(AgentError, match="MARKET_FILTER_UNVERIFIED"):
        paper_constraints(SymbolRules(f, NOW))


def test_successful_attempt_timing_excludes_retry_wait():
    elapsed = [0.0]
    calls = []

    def transport(request):
        calls.append(request)
        elapsed[0] += 0.5
        return httpx.Response(
            503 if len(calls) == 1 else 200,
            json={"symbol": "BTCUSDT", "price": "60000.01"},
        )

    def wait(seconds):
        elapsed[0] += seconds

    with MexcClient(
        transport=httpx.MockTransport(transport),
        clock=lambda: NOW,
        monotonic=lambda: elapsed[0],
        wait=wait,
    ) as client:
        result = acquire_ticker(client, context="offline test")
    assert result.finished_monotonic - result.started_monotonic == 0.5
    assert result.logical_seconds == 2
    assert len(result.attempts) == 2
    assert result.quote.source == "MEXC_TICKER"
    assert result.quote.reference_price == Decimal("60000.01")
    assert result.audit()["successful_seconds"] == 0.5
    with pytest.raises(AgentError, match="TICKER_STALE_OR_FUTURE"):
        result.verify(NOW + timedelta(seconds=31))
    with pytest.raises(AgentError, match="TICKER_STALE_OR_FUTURE"):
        result.verify(NOW - timedelta(seconds=1))


def test_slow_successful_attempt_rejected():
    elapsed = [0.0]

    def transport(request):
        elapsed[0] += 11
        return httpx.Response(200, json={"symbol": "BTCUSDT", "price": "60000"})

    with MexcClient(
        transport=httpx.MockTransport(transport),
        clock=lambda: NOW,
        monotonic=lambda: elapsed[0],
    ) as client:
        with pytest.raises(AgentError, match="TICKER_ACQUISITION_EXCEEDED"):
            acquire_ticker(client, context="offline test")
