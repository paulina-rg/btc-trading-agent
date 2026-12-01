"""Verified public metadata and measured acquisition evidence, without orders."""

import json
from dataclasses import asdict, dataclass
from datetime import timedelta
from decimal import Decimal
from math import isfinite

from app.agent.errors import AgentError
from app.risk.config import load_policy
from app.risk.types import ExecutionQuote, MarketConstraints

STEP = Decimal("0.000001")


def paper_constraints(rules):
    """Certify compatibility with a Paper convention, never an official stepSize.

    Unknown explicit filters fail closed. Empty filters do not establish an
    exchange lattice; the separately labelled Paper increment is still required.
    """
    f = rules.fields
    if (
        (f.get("symbol"), f.get("baseAsset"), f.get("quoteAsset"))
        != ("BTCUSDT", "BTC", "USDT")
        or str(f.get("status")) != "1"
        or f.get("isSpotTradingAllowed") is not True
        or str(f.get("tradeSideType")) != "1"
        or "MARKET" not in f.get("orderTypes", [])
    ):
        raise AgentError("MARKET_RULES_INCOMPATIBLE")
    precision = f.get("baseAssetPrecision")
    money_precision = f.get("quoteAssetPrecision")
    if (
        type(precision) is not int
        or not 6 <= precision <= 18
        or type(money_precision) is not int
        or not 0 <= money_precision <= 18
        or not isinstance(f.get("filters"), list)
    ):
        raise AgentError("MARKET_RULES_INCOMPLETE")
    values = {}
    for name in (
        "baseSizePrecision",
        "quoteAmountPrecisionMarket",
        "maxQuoteAmountMarket",
    ):
        raw = f.get(name)
        if type(raw) not in (str, int, Decimal):
            raise AgentError("MARKET_RULES_INCOMPLETE")
        try:
            value = Decimal(raw)
            if not value.is_finite() or value <= 0:
                raise ValueError
        except (ValueError, ArithmeticError):
            raise AgentError("MARKET_RULES_INCOMPLETE") from None
        values[name] = value
    minimum = values["baseSizePrecision"]
    max_quantity = None
    min_notional = values["quoteAmountPrecisionMarket"]
    max_notional = values["maxQuoteAmountMarket"]
    slippage = load_policy().slippage
    for item in f["filters"]:
        if not isinstance(item, dict):
            raise AgentError("MARKET_FILTER_UNVERIFIED")
        kind = item.get("filterType")
        if kind in ("LOT_SIZE", "MARKET_LOT_SIZE"):
            if set(item) != {"filterType", "minQty", "maxQty", "stepSize"}:
                raise AgentError("MARKET_FILTER_UNVERIFIED")
            try:
                low, high, step = (
                    Decimal(item[k]) for k in ("minQty", "maxQty", "stepSize")
                )
                if not all(v.is_finite() and v > 0 for v in (low, high, step)):
                    raise ValueError
                if STEP % step != 0:
                    raise ValueError
            except (TypeError, ValueError, ArithmeticError):
                raise AgentError("PAPER_INCREMENT_INCOMPATIBLE") from None
            minimum = max(minimum, low)
            max_quantity = high if max_quantity is None else min(max_quantity, high)
        elif kind == "PERCENT_PRICE_BY_SIDE":
            if set(item) != {"filterType", "bidMultiplierUp", "askMultiplierDown"}:
                raise AgentError("MARKET_FILTER_UNVERIFIED")
            try:
                ratios = []
                for name in ("bidMultiplierUp", "askMultiplierDown"):
                    if type(item[name]) not in (str, int, Decimal):
                        raise ValueError
                    value = Decimal(item[name])
                    if not value.is_finite() or value < 0:
                        raise ValueError
                    ratios.append(value)
            except (TypeError, ValueError, ArithmeticError):
                raise AgentError("MARKET_FILTER_UNVERIFIED") from None
            # Official MEXC rules anchor these bands to last trade price.
            # Paper fills already use that quote times (1 +/- frozen slippage).
            # For every positive quote, comparing ratios proves both bounds
            # without changing financial arithmetic. The buy check is stronger
            # than MEXC's documented restriction to LIMIT/IOC/FOK buy orders.
            if any(slippage > ratio for ratio in ratios):
                raise AgentError("PAPER_PRICE_FILTER_INCOMPATIBLE")
        else:
            # Price, notional and unknown filters require explicit applicability
            # analysis before activation; no Binance defaults are borrowed.
            raise AgentError("MARKET_FILTER_UNVERIFIED")
    if min_notional > max_notional:
        raise AgentError("PAPER_INCREMENT_INCOMPATIBLE")
    return MarketConstraints(
        symbol="BTCUSDT",
        verified=True,
        spot_allowed=True,
        acquired_at=rules.acquired_at,
        source=rules.source,
        synthetic=False,
        quantity_precision=precision,
        money_precision=money_precision,
        quantity_step=STEP,
        min_quantity=minimum,
        max_quantity=max_quantity,
        min_notional=min_notional,
        max_notional=max_notional,
    )


@dataclass(frozen=True)
class TickerEvidence:
    acquisition_id: str
    quote: ExecutionQuote
    started_monotonic: float
    finished_monotonic: float
    logical_seconds: float
    attempts: tuple
    context: str
    receipt: object = None

    def verify(self, now):
        if self.receipt is not None:
            try:
                last = self.receipt.verify(
                    "/api/v3/ticker/price", {"symbol": "BTCUSDT"}
                )
                if (
                    self.acquisition_id != self.receipt.request_id
                    or self.attempts != self.receipt.attempts
                    or self.started_monotonic != last.started_monotonic
                    or self.finished_monotonic != last.finished_monotonic
                ):
                    raise ValueError("Ticker binding mismatch")
            except ValueError as error:
                raise AgentError("TICKER_TIMING_UNVERIFIED") from error
        duration = self.finished_monotonic - self.started_monotonic
        if (
            not all(
                isfinite(v)
                for v in (
                    self.started_monotonic,
                    self.finished_monotonic,
                    self.logical_seconds,
                )
            )
            or not 0 <= duration <= 10
            or self.logical_seconds < duration
        ):
            raise AgentError("TICKER_ACQUISITION_EXCEEDED")
        if not timedelta(0) <= now - self.quote.acquired_at <= timedelta(seconds=30):
            raise AgentError("TICKER_STALE_OR_FUTURE")
        if (
            self.quote.source != "MEXC_TICKER"
            or self.quote.freshness_scope != "REAL_MARKET"
        ):
            raise AgentError("QUOTE_PROVENANCE_MISMATCH")

    def audit(self):
        return {
            "acquisition_id": self.acquisition_id,
            "endpoint": "/api/v3/ticker/price",
            "quote": self.quote.model_dump(mode="json"),
            "started_monotonic": self.started_monotonic,
            "finished_monotonic": self.finished_monotonic,
            "successful_seconds": self.finished_monotonic - self.started_monotonic,
            "logical_seconds": self.logical_seconds,
            "attempts": [
                json.loads(json.dumps(asdict(a), default=str))
                | {
                    "observed_at": a.observed_at.isoformat(),
                    "started_at": None
                    if a.started_at is None
                    else a.started_at.isoformat(),
                }
                for a in self.attempts
            ],
            "context": self.context,
            "receipt": None if self.receipt is None else self.receipt.audit(),
        }


def acquire_ticker(client, *, context):
    start = client.monotonic()
    ticker = client.ticker()
    finish = client.monotonic()
    try:
        receipt = ticker.receipt
        last = receipt.verify("/api/v3/ticker/price", {"symbol": "BTCUSDT"})
        payload = json.loads(receipt.response_json)
        if (
            Decimal(payload["price"]) != ticker.price
            or payload["symbol"] != ticker.symbol
        ):
            raise ValueError("Ticker receipt mismatch")
        if ticker.acquired_at != last.observed_at:
            raise ValueError("Ticker timestamp mismatch")
        attempts = receipt.attempts
    except (AttributeError, ValueError, KeyError, TypeError) as error:
        raise AgentError("TICKER_TIMING_UNVERIFIED") from error
    if not attempts or attempts[-1].failure is not None:
        raise AgentError("TICKER_TIMING_UNVERIFIED")
    last = attempts[-1]
    if last.started_monotonic is None or last.finished_monotonic is None:
        raise AgentError("TICKER_TIMING_UNVERIFIED")
    identity = receipt.request_id
    result = TickerEvidence(
        identity,
        ExecutionQuote(
            symbol="BTCUSDT",
            reference_price=ticker.price,
            acquired_at=ticker.acquired_at,
            source="MEXC_TICKER",
            max_age_seconds=30,
            freshness_scope="REAL_MARKET",
            freshness_evidence=f"Measured acquisition {identity}; Paper use only",
        ),
        last.started_monotonic,
        last.finished_monotonic,
        finish - start,
        attempts,
        context,
        receipt,
    )
    result.verify(client.clock())
    return result
