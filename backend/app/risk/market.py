"""Conservative adapter: metadata minima are not a verified quantity lattice."""

from app.market.types import SymbolRules, Ticker
from app.risk.types import ExecutionQuote, MarketConstraints


def constraints_from_symbol_rules(rules: SymbolRules) -> MarketConstraints:
    fields = rules.fields
    if (
        fields.get("symbol") != "BTCUSDT"
        or fields.get("baseAsset") != "BTC"
        or fields.get("quoteAsset") != "USDT"
    ):
        raise ValueError("Incompatible symbol metadata")
    # Official docs identify baseSizePrecision as minimum quantity, not stepSize.
    # Neither a missing LOT_SIZE nor an unrelated price filter proves a step.
    return MarketConstraints(
        symbol="BTCUSDT",
        verified=False,
        spot_allowed=fields.get("isSpotTradingAllowed") is True
        and fields.get("status") == "1",
        acquired_at=rules.acquired_at,
        source=rules.source,
        synthetic=False,
        quantity_precision=fields.get("baseAssetPrecision"),
        money_precision=fields.get("quoteAssetPrecision"),
        min_quantity=fields.get("baseSizePrecision"),
        min_notional=fields.get("quoteAmountPrecisionMarket"),
        max_notional=fields.get("maxQuoteAmountMarket"),
        unverified_reason="Quantity increment and full applicability unverified",
    )


def quote_from_ticker(ticker: Ticker) -> ExecutionQuote:
    return ExecutionQuote(
        symbol=ticker.symbol,
        reference_price=ticker.price,
        acquired_at=ticker.acquired_at,
        source="MEXC_TICKER",
        max_age_seconds=None,
        freshness_evidence=None,
    )
