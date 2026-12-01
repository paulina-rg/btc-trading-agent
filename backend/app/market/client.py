"""Transporte síncrono cerrado a cuatro GET públicos de BTCUSDT."""

import json
import logging
import math
import ssl
import time
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal
from email.utils import parsedate_to_datetime
from hashlib import sha256
from uuid import uuid4

import httpx

from app.market.config import MarketSettings
from app.market.errors import Failure, MarketError
from app.market.normalization import decimal_value, instant, milliseconds
from app.market.receipt import RequestReceipt, RequestResult, canonical
from app.market.timing import ClockReading, capture
from app.market.types import ServerTime, SymbolRules, Ticker

logger = logging.getLogger(__name__)
_PATHS = frozenset(
    ("/api/v3/time", "/api/v3/klines", "/api/v3/exchangeInfo", "/api/v3/ticker/price")
)


def utc_now():
    return datetime.now(UTC)


@dataclass(frozen=True)
class RequestMetadata:
    endpoint: str
    parameters: dict
    status: int | None
    duration_ms: float
    attempt: int
    observed_at: datetime
    failure: str | None
    started_monotonic: float | None = None
    finished_monotonic: float | None = None
    started_at: datetime | None = None
    logical_request_id: str | None = None
    start_reading: ClockReading | None = None
    reception_reading: ClockReading | None = None
    processing_finished_monotonic: float | None = None


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key")
        result[key] = value
    return result


def _bad_constant(value):
    raise ValueError("Nonfinite JSON")


class MexcClient:
    def __init__(
        self,
        settings: MarketSettings | None = None,
        *,
        transport=None,
        clock=utc_now,
        monotonic=time.monotonic,
        wait=time.sleep,
    ):
        self.settings = settings if settings is not None else MarketSettings()
        # Revalidar incluso objetos construidos sin validación por el llamante.
        self.settings = MarketSettings.model_validate(self.settings.model_dump())
        self.clock, self.monotonic, self.wait = clock, monotonic, wait
        self._blocked = False
        self._blocked_until = None
        self._blocked_category = Failure.RATE_LIMIT
        self.metadata: list[RequestMetadata] = []
        self._http = httpx.Client(
            base_url=self.settings.base_url,
            timeout=self.settings.timeout_seconds,
            transport=transport,
            verify=True,
            follow_redirects=False,
            trust_env=False,
        )

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        self._http.close()

    @property
    def is_closed(self):
        return self._http.is_closed

    def _cooldown(self):
        if self._blocked:
            raise MarketError(self._blocked_category)
        if self._blocked_until is not None:
            remaining = self._blocked_until - self.monotonic()
            if remaining > 0:
                raise MarketError(Failure.RATE_LIMIT, retry_after=remaining)
            self._blocked_until = None

    def _rate_limit(self, header, observed):
        seconds = None
        if header is not None:
            try:
                if header.isascii() and header.isdigit():
                    seconds = float(int(header))
                else:
                    deadline = parsedate_to_datetime(header)
                    seconds = (instant(deadline) - observed).total_seconds()
                if not math.isfinite(seconds) or seconds < 0:
                    seconds = None
            except (ValueError, TypeError, OverflowError, MarketError):
                seconds = None
        if seconds is None:
            self._blocked = True  # Sin plazo verificable: cliente queda bloqueado.
        else:
            self._blocked_until = self.monotonic() + seconds
        return MarketError(Failure.RATE_LIMIT, retry_after=seconds)

    def _get(self, path, params):
        # Solo métodos públicos explícitos llaman aquí; nunca aceptar URL arbitraria.
        if path not in _PATHS:
            raise ValueError("Unauthorized market endpoint")
        self._cooldown()
        request_id = str(uuid4())
        attempts = []
        for attempt in range(1, self.settings.max_attempts + 1):
            start_reading = capture(self.clock, self.monotonic)
            started, started_at = start_reading.before, instant(start_reading.utc)
            status = None
            error = None
            response = None
            try:
                # No reutilizar cookies recibidas de un endpoint público.
                self._http.cookies.clear()
                response = self._http.get(path, params=params)
                status = response.status_code
            except httpx.TimeoutException:
                error = MarketError(Failure.TIMEOUT)
            except (httpx.NetworkError, httpx.RemoteProtocolError) as transport_error:
                cause = transport_error
                category = Failure.CONNECTIVITY
                while cause is not None:
                    if isinstance(cause, ssl.SSLCertVerificationError):
                        category = Failure.TLS
                        break
                    cause = cause.__cause__
                error = MarketError(category)
            except httpx.HTTPError:
                error = MarketError(Failure.CLIENT)
            reception = capture(self.clock, self.monotonic)
            observed = instant(reception.utc)
            if response is not None:
                if status == 429:
                    error = self._rate_limit(
                        response.headers.get("Retry-After"), observed
                    )
                elif status == 418:
                    self._blocked = True
                    self._blocked_category = Failure.BANNED
                    error = MarketError(Failure.BANNED)
                elif status in (401, 403):
                    error = MarketError(Failure.ACCESS)
                elif 500 <= status <= 599:
                    error = MarketError(Failure.SERVER)
                elif 300 <= status <= 399:
                    error = MarketError(Failure.REDIRECT)
                elif status != 200:
                    error = MarketError(Failure.CLIENT)
            data = None
            if error is None:
                try:
                    data = json.loads(
                        response.content,
                        parse_float=Decimal,
                        parse_constant=_bad_constant,
                        object_pairs_hook=_object,
                    )
                except (ValueError, UnicodeError):
                    error = MarketError(Failure.JSON)
            processing_finished = self.monotonic()
            metadata = RequestMetadata(
                path,
                dict(params),
                status,
                max(0.0, (processing_finished - started) * 1000),
                attempt,
                observed,
                error.category.value if error else None,
                started,
                processing_finished,
                started_at,
                request_id,
                start_reading,
                reception,
                processing_finished,
            )
            attempts.append(metadata)
            self.metadata.append(metadata)
            logger.info("MEXC public request %s", asdict(metadata))
            if error is None:
                raw = canonical(data)
                receipt = RequestReceipt(
                    request_id,
                    path,
                    canonical(params),
                    raw,
                    sha256(raw.encode()).hexdigest(),
                    tuple(attempts),
                    response.text,
                )
                return RequestResult(data, observed, receipt)
            if (
                error.category
                not in (
                    Failure.TIMEOUT,
                    Failure.CONNECTIVITY,
                    Failure.SERVER,
                )
                or attempt == self.settings.max_attempts
            ):
                raise error from None
            self.wait(self.settings.backoff_seconds * 2 ** (attempt - 1))
        raise AssertionError("Unreachable")

    def server_time(self) -> ServerTime:
        result = self._get("/api/v3/time", {})
        payload, observed = result
        if not isinstance(payload, dict) or "serverTime" not in payload:
            raise MarketError(Failure.STRUCTURE)
        value = milliseconds(payload["serverTime"])
        return ServerTime(value, observed, self._normalized_receipt(result))

    def _normalized_receipt(self, result):
        return replace(
            result.receipt, normalization_finished_monotonic=self.monotonic()
        )

    def daily_klines(self, *, limit=22):
        # Sin rangos históricos: no inferir semántica de extremos no verificada.
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError("limit must be an integer in [1, 500]")
        return self._get(
            "/api/v3/klines", {"symbol": "BTCUSDT", "interval": "1d", "limit": limit}
        )

    def ticker(self) -> Ticker:
        result = self._get("/api/v3/ticker/price", {"symbol": "BTCUSDT"})
        payload, observed = result
        if not isinstance(payload, dict):
            raise MarketError(Failure.STRUCTURE)
        if payload.get("symbol") != "BTCUSDT":
            raise MarketError(Failure.SYMBOL)
        return Ticker(
            decimal_value(payload.get("price"), positive=True),
            observed,
            receipt=self._normalized_receipt(result),
        )

    def symbol_rules(self) -> SymbolRules:
        result = self._get("/api/v3/exchangeInfo", {"symbol": "BTCUSDT"})
        payload, observed = result
        if not isinstance(payload, dict) or not isinstance(
            payload.get("symbols"), list
        ):
            raise MarketError(Failure.STRUCTURE)
        if len(payload["symbols"]) != 1 or not isinstance(payload["symbols"][0], dict):
            raise MarketError(Failure.SYMBOL)
        fields = dict(payload["symbols"][0])
        if (
            fields.get("symbol"),
            fields.get("baseAsset"),
            fields.get("quoteAsset"),
        ) != (
            "BTCUSDT",
            "BTC",
            "USDT",
        ):
            raise MarketError(Failure.SYMBOL)
        for name in (
            "baseAssetPrecision",
            "quotePrecision",
            "quoteAssetPrecision",
            "baseCommissionPrecision",
            "quoteCommissionPrecision",
        ):
            if name in fields and (
                type(fields[name]) is not int or not 0 <= fields[name] <= 30
            ):
                raise MarketError(Failure.STRUCTURE)
        for name in (
            "baseSizePrecision",
            "quoteAmountPrecision",
            "quoteAmountPrecisionMarket",
            "maxQuoteAmount",
            "maxQuoteAmountMarket",
            "makerCommission",
            "takerCommission",
        ):
            if name in fields:
                fields[name] = decimal_value(fields[name])
        if "status" in fields and (
            type(fields["status"]) not in (int, str)
            or str(fields["status"]) not in ("1", "2", "3")
        ):
            raise MarketError(Failure.STRUCTURE)
        if "tradeSideType" in fields and (
            type(fields["tradeSideType"]) not in (int, str)
            or str(fields["tradeSideType"]) not in ("1", "2", "3", "4")
        ):
            raise MarketError(Failure.STRUCTURE)
        if (
            "isSpotTradingAllowed" in fields
            and type(fields["isSpotTradingAllowed"]) is not bool
        ):
            raise MarketError(Failure.STRUCTURE)
        if "orderTypes" in fields and (
            not isinstance(fields["orderTypes"], list)
            or not all(isinstance(v, str) for v in fields["orderTypes"])
        ):
            raise MarketError(Failure.STRUCTURE)
        if "filters" in fields and (
            not isinstance(fields["filters"], list)
            or not all(isinstance(v, dict) for v in fields["filters"])
        ):
            raise MarketError(Failure.STRUCTURE)
        # Estados pausados/offline son metadatos; no autorizan operaciones.
        return SymbolRules(fields, observed, receipt=self._normalized_receipt(result))
