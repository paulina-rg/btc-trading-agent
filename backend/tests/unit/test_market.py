"""Datos sintéticos de enero de 2025; ninguna consulta a Internet ni datos TE."""

import importlib
import math
from datetime import UTC, datetime, timedelta
from decimal import ROUND_DOWN, Decimal, localcontext
from fractions import Fraction

import httpx
import pytest
from pydantic import ValidationError

from app.market.client import MexcClient
from app.market.config import MarketSettings
from app.market.errors import Failure, MarketError
from app.market.indicators import build_snapshot
from app.market.normalization import (
    check_age,
    closed_candles,
    milliseconds,
    normalize_klines,
    recent_window,
)

START = datetime(2025, 1, 1, tzinfo=UTC)
CUTOFF = START + timedelta(days=21, hours=12)


def ms(value):
    delta = value - datetime(1970, 1, 1, tzinfo=UTC)
    return delta // timedelta(milliseconds=1)


def rows(count=22, *, inclusive=False, closes=None):
    result = []
    for index in range(count):
        opened = START + timedelta(days=index)
        price = str(closes[index] if closes else 100 + index)
        result.append(
            [
                ms(opened),
                price,
                price,
                price,
                price,
                "0.1234567890123456789",
                ms(opened + timedelta(days=1)) - int(inclusive),
                "12.000000000000000001",
            ]
        )
    return result


def make_client(handler, **kwargs):
    return MexcClient(
        MarketSettings(),
        transport=httpx.MockTransport(handler),
        clock=lambda: CUTOFF,
        **kwargs,
    )


def assert_failure(category, function):
    with pytest.raises(MarketError) as caught:
        function()
    assert caught.value.category == category
    return caught.value


@pytest.mark.parametrize(
    "url",
    [
        "http://api.mexc.com",
        "https://evil.test",
        "https://api.mexc.com/",
        "https://api.mexc.com@evil.test",
        "https://api.mexc.com:443",
        "https://api.mexc.com/api",
        "https://api.mexc.com?x=1",
    ],
)
def test_official_url_only(url):
    with pytest.raises(ValidationError):
        MarketSettings(base_url=url)


@pytest.mark.parametrize(
    "values",
    [
        {"timeout_seconds": 0},
        {"timeout_seconds": 61},
        {"timeout_seconds": math.inf},
        {"max_attempts": 0},
        {"max_attempts": 4},
        {"backoff_seconds": -1},
        {"backoff_seconds": math.nan},
        {"backoff_seconds": 11},
    ],
)
def test_invalid_configuration(values):
    with pytest.raises(ValidationError):
        MarketSettings(**values)


def test_defaults_and_environment(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("MEXC_BASE_URL=https://evil.test\n")
    settings = MarketSettings()
    assert (
        settings.timeout_seconds,
        settings.max_attempts,
        settings.backoff_seconds,
    ) == (10, 3, 1)
    monkeypatch.setenv("MEXC_TIMEOUT_SECONDS", "5")
    assert MarketSettings().timeout_seconds == 5


def test_no_requests_on_import_settings_or_client(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Implicit HTTP request")

    monkeypatch.setattr(httpx.Client, "send", forbidden)
    for name in ("client", "service", "diagnostics", "config"):
        importlib.import_module(f"app.market.{name}")
    with MexcClient(MarketSettings()):
        pass


def test_endpoints_security_and_close():
    requests = []

    def handle(request):
        requests.append(request)
        assert request.method == "GET"
        assert request.url.host == "api.mexc.com" and request.url.scheme == "https"
        assert not ({"authorization", "x-mexc-apikey", "cookie"} & set(request.headers))
        if request.url.path == "/api/v3/time":
            return httpx.Response(200, json={"serverTime": ms(CUTOFF)})
        if request.url.path == "/api/v3/klines":
            assert dict(request.url.params) == {
                "symbol": "BTCUSDT",
                "interval": "1d",
                "limit": "22",
            }
            return httpx.Response(200, json=rows())
        if request.url.path == "/api/v3/exchangeInfo":
            return httpx.Response(200, json={"symbols": [rules()]})
        return httpx.Response(
            200, json={"symbol": "BTCUSDT", "price": "123.000000000000000001"}
        )

    with make_client(handle) as client:
        assert client.server_time().time == CUTOFF
        assert len(client.daily_klines()[0]) == 22
        assert client.symbol_rules().fields["baseAsset"] == "BTC"
        ticker = client.ticker()
        assert ticker.price == Decimal("123.000000000000000001")
        assert ticker.acquired_at == CUTOFF and not hasattr(ticker, "market_time")
        with pytest.raises(ValueError):
            client._get("https://evil.test", {})
    assert client.is_closed and len(requests) == 4


@pytest.mark.parametrize("limit", [0, 501, True, 2.5, "22"])
def test_invalid_limits_no_http(limit):
    with make_client(lambda r: pytest.fail("Unexpected HTTP")) as client:
        with pytest.raises(ValueError):
            client.daily_klines(limit=limit)


@pytest.mark.parametrize("failure", ["timeout", "network", "server"])
def test_transient_retries(failure):
    calls, waits = [], []

    def handle(request):
        calls.append(request)
        if len(calls) < 3:
            if failure == "timeout":
                raise httpx.ReadTimeout("untrusted text")
            if failure == "network":
                raise httpx.ConnectError("untrusted text")
            return httpx.Response(503, text="untrusted body")
        return httpx.Response(200, json={"serverTime": ms(CUTOFF)})

    with make_client(handle, wait=waits.append) as client:
        assert client.server_time().time == CUTOFF
        assert [m.attempt for m in client.metadata] == [1, 2, 3]
    assert waits == [1, 2] and len(calls) == 3


def test_exhaustion_and_safe_logging(caplog):
    waits = []
    with make_client(
        lambda r: httpx.Response(500, text="SECRET_UNTRUSTED"), wait=waits.append
    ) as client:
        error = assert_failure(Failure.SERVER, client.server_time)
        assert len(client.metadata) == 3
    assert waits == [1, 2]
    assert "SECRET_UNTRUSTED" not in str(error) + caplog.text


@pytest.mark.parametrize(
    ("status", "category"),
    [
        (401, Failure.ACCESS),
        (403, Failure.ACCESS),
        (400, Failure.CLIENT),
        (404, Failure.CLIENT),
        (302, Failure.REDIRECT),
        (418, Failure.BANNED),
    ],
)
def test_nontransient_no_retry(status, category):
    with make_client(
        lambda r: httpx.Response(status, headers={"location": "https://evil.test"}),
        wait=lambda s: pytest.fail("Unexpected retry"),
    ) as client:
        assert_failure(category, client.server_time)
        assert len(client.metadata) == 1
        if status == 418:
            assert_failure(Failure.BANNED, client.ticker)
            assert len(client.metadata) == 1


@pytest.mark.parametrize("header", ["120", "Wed, 22 Jan 2025 12:02:00 GMT"])
def test_rate_limit_cooldown(header):
    ticks = [100.0]
    responses = iter(
        [
            httpx.Response(429, headers={"Retry-After": header}),
            httpx.Response(200, json={"serverTime": ms(CUTOFF)}),
        ]
    )
    with make_client(lambda r: next(responses), monotonic=lambda: ticks[0]) as client:
        error = assert_failure(Failure.RATE_LIMIT, client.server_time)
        assert error.retry_after == 120
        ticks[0] = 219.0
        assert_failure(Failure.RATE_LIMIT, client.ticker)
        assert len(client.metadata) == 1
        ticks[0] = 220.0
        assert client.server_time().time == CUTOFF


@pytest.mark.parametrize("header", [None, "", "-1", "NaN", "1.2", "bad", "9" * 400])
def test_rate_limit_missing_or_invalid_blocks(header):
    headers = {} if header is None else {"Retry-After": header}
    with make_client(lambda r: httpx.Response(429, headers=headers)) as client:
        error = assert_failure(Failure.RATE_LIMIT, client.server_time)
        assert error.retry_after is None
        assert_failure(Failure.RATE_LIMIT, client.ticker)
        assert len(client.metadata) == 1


@pytest.mark.parametrize(
    "body", [b"{", b'{"serverTime":1,"serverTime":2}', b'{"serverTime":NaN}']
)
def test_bad_json(body):
    with make_client(lambda r: httpx.Response(200, content=body)) as client:
        assert_failure(Failure.JSON, client.server_time)
        assert len(client.metadata) == 1


@pytest.mark.parametrize("value", [True, -1, "1735689600000", 1.5, None, 10**30])
def test_invalid_server_time(value):
    with make_client(
        lambda r: httpx.Response(200, json={"serverTime": value})
    ) as client:
        assert_failure(Failure.STRUCTURE, client.server_time)


def test_millisecond_precision():
    assert milliseconds(ms(START) + 123) == START + timedelta(milliseconds=123)


@pytest.mark.parametrize("inclusive", [True, False])
def test_mapping_exact_decimals_and_closed_conventions(inclusive):
    candles = normalize_klines(rows(inclusive=inclusive))
    assert candles[0].volume_base == Decimal("0.1234567890123456789")
    assert candles[0].volume_quote == Decimal("12.000000000000000001")
    assert candles[0].close_time == START + timedelta(days=1)
    assert candles[0].candle_date == START.date()
    window = recent_window(candles, cutoff=CUTOFF)
    assert len(window) == 21 and window[-1].close == Decimal(120)


@pytest.mark.parametrize("payload", [{}, [1], [[1] * 7], [[1] * 9], [None]])
def test_invalid_kline_structure(payload):
    assert_failure(Failure.STRUCTURE, lambda: normalize_klines(payload))


@pytest.mark.parametrize(
    ("index", "value"),
    [
        (1, True),
        (1, 0),
        (1, -1),
        (1, "NaN"),
        (2, "Infinity"),
        (4, 100.1),
        (5, "-1"),
        (7, None),
        (4, " 100 "),
        (0, True),
        (0, "1735689600000"),
        (6, 1.5),
    ],
)
def test_invalid_kline_values(index, value):
    data = rows(1)
    data[0][index] = value
    assert_failure(Failure.STRUCTURE, lambda: normalize_klines(data))


@pytest.mark.parametrize(("index", "offset"), [(0, 1), (6, -2), (6, 1), (6, -3600000)])
def test_unaligned_times(index, offset):
    data = rows(1)
    data[0][index] += offset
    assert_failure(Failure.TEMPORAL, lambda: normalize_klines(data))


def test_ohlc_inconsistent():
    data = rows(1)
    data[0][2] = "99"
    assert_failure(Failure.STRUCTURE, lambda: normalize_klines(data))


def test_sort_deduplicate_and_conflict():
    data = rows()
    candles = normalize_klines(list(reversed(data)) + [data[0]])
    assert len(recent_window(candles, cutoff=CUTOFF)) == 21
    conflicting = rows(1)
    conflicting[0][5] = "2"
    assert_failure(
        Failure.TEMPORAL,
        lambda: closed_candles(normalize_klines(data + conflicting), cutoff=CUTOFF),
    )


def test_temporal_window_failures():
    candles = normalize_klines(rows())
    assert_failure(
        Failure.INSUFFICIENT,
        lambda: recent_window(candles[:20], cutoff=CUTOFF - timedelta(days=1)),
    )
    assert_failure(
        Failure.TEMPORAL,
        lambda: recent_window(candles[:5] + candles[6:], cutoff=CUTOFF),
    )
    assert_failure(
        Failure.STALE,
        lambda: recent_window(candles[:21], cutoff=CUTOFF + timedelta(days=1)),
    )
    assert_failure(Failure.TEMPORAL, lambda: closed_candles(candles, cutoff=START))


def test_cutoff_never_moves_with_processing():
    candles = normalize_klines(rows())
    before = START + timedelta(days=21) - timedelta(milliseconds=1)
    closed = closed_candles(candles[:21], cutoff=before)
    assert len(closed) == 20  # Aunque el reloj real esté mucho después.
    at = START + timedelta(days=21)
    assert len(closed_candles(candles[:21], cutoff=at)) == 21
    assert_failure(
        Failure.STALE,
        lambda: recent_window(candles[:21], cutoff=at + timedelta(days=1)),
    )


def test_explicit_age_clock():
    candle = normalize_klines(rows(1))[0]
    check_age(
        candle,
        reference=candle.close_time + timedelta(seconds=5),
        tolerance=timedelta(seconds=5),
    )
    assert_failure(
        Failure.STALE,
        lambda: check_age(
            candle,
            reference=candle.close_time + timedelta(seconds=6),
            tolerance=timedelta(seconds=5),
        ),
    )
    assert_failure(
        Failure.TEMPORAL,
        lambda: check_age(candle, reference=START, tolerance=timedelta(seconds=5)),
    )
    with pytest.raises(ValueError):
        check_age(candle, reference=CUTOFF, tolerance=timedelta(seconds=-1))
    assert_failure(
        Failure.TEMPORAL, lambda: recent_window([], cutoff=datetime(2025, 1, 1))
    )


@pytest.mark.parametrize(
    "prices", [[100] * 21, list(range(100, 121)), list(range(121, 100, -1))]
)
def test_indicators_independent_rational_reference(prices):
    candles = normalize_klines(rows(21, closes=prices))
    snapshot = build_snapshot(candles)
    expected_returns = [Fraction(b, a) - 1 for a, b in zip(prices, prices[1:])]
    mean = sum(expected_returns) / 20
    variance = sum((r - mean) ** 2 for r in expected_returns) / 19
    expected_sma = Fraction(sum(prices[1:]), 20)
    assert snapshot.returns20 == pytest.approx(
        [float(v) for v in expected_returns], abs=1e-15
    )
    assert snapshot.sma20 == Decimal(expected_sma.numerator) / Decimal(
        expected_sma.denominator
    )
    assert snapshot.sma20_distance == pytest.approx(
        float(Fraction(prices[-1]) / expected_sma - 1), abs=1e-15
    )
    assert snapshot.volatility20 == pytest.approx(math.sqrt(float(variance)), abs=1e-15)
    with localcontext() as ctx:
        ctx.prec = 3
        ctx.rounding = ROUND_DOWN
        ctx.Emax = 2
        assert build_snapshot(candles) == snapshot


def test_indicator_input_failures():
    candles = normalize_klines(rows(21))
    assert_failure(Failure.INSUFFICIENT, lambda: build_snapshot(candles[:20]))
    assert_failure(Failure.TEMPORAL, lambda: build_snapshot(tuple(reversed(candles))))
    invalid = candles[0].model_copy(update={"close": Decimal("NaN")})
    assert_failure(Failure.STRUCTURE, lambda: build_snapshot((invalid, *candles[1:])))


def rules():
    return {"symbol": "BTCUSDT", "baseAsset": "BTC", "quoteAsset": "USDT"}


@pytest.mark.parametrize(
    ("field", "value", "category"),
    [
        ("symbol", "ETHUSDT", Failure.SYMBOL),
        ("baseAsset", "ETH", Failure.SYMBOL),
        ("quoteAsset", "USD", Failure.SYMBOL),
        ("quotePrecision", True, Failure.STRUCTURE),
        ("baseAssetPrecision", -1, Failure.STRUCTURE),
        ("quoteAssetPrecision", "8", Failure.STRUCTURE),
        ("baseSizePrecision", "NaN", Failure.STRUCTURE),
        ("makerCommission", "Infinity", Failure.STRUCTURE),
        ("status", "TRADING", Failure.STRUCTURE),
        ("isSpotTradingAllowed", "true", Failure.STRUCTURE),
        ("orderTypes", "LIMIT", Failure.STRUCTURE),
        ("filters", [{}, 1], Failure.STRUCTURE),
    ],
)
def test_invalid_rules(field, value, category):
    with make_client(
        lambda r: httpx.Response(200, json={"symbols": [rules() | {field: value}]})
    ) as client:
        assert_failure(category, client.symbol_rules)


@pytest.mark.parametrize("status", ["1", "2", "3", 1, 2, 3])
def test_rules_optional_fields_and_inactive_states(status):
    fields = rules() | {
        "status": status,
        "isSpotTradingAllowed": False,
        "quoteAmountPrecision": "0",
        "baseSizePrecision": "0.00001",
        "filters": [],
    }
    with make_client(
        lambda r: httpx.Response(200, json={"symbols": [fields]})
    ) as client:
        result = client.symbol_rules()
        assert result.fields["status"] == status
        assert result.fields["quoteAmountPrecision"] == Decimal(0)
        assert result.fields["baseSizePrecision"] == Decimal("0.00001")
        assert "maxQuoteAmount" not in result.fields
        assert result.fields["filters"] == []
        assert result.acquired_at == CUTOFF


@pytest.mark.parametrize("price", ["0", "-1", "NaN", True, None])
def test_bad_ticker(price):
    with make_client(
        lambda r: httpx.Response(200, json={"symbol": "BTCUSDT", "price": price})
    ) as client:
        assert_failure(Failure.STRUCTURE, client.ticker)


def test_ticker_wrong_symbol():
    with make_client(
        lambda r: httpx.Response(200, json={"symbol": "ETHUSDT", "price": "1"})
    ) as client:
        assert_failure(Failure.SYMBOL, client.ticker)


def test_json_numeric_decimal_exact():
    with make_client(
        lambda r: httpx.Response(
            200, content=b'{"symbol":"BTCUSDT","price":1.1234567890123456789}'
        )
    ) as client:
        assert client.ticker().price == Decimal("1.1234567890123456789")


def test_event_mapping():
    assert MarketError(Failure.STALE).event_code == "MARKET_STALE"
    assert MarketError(Failure.BANNED).event_code == "MARKET_RATE_LIMITED"
    assert MarketError(Failure.STRUCTURE).event_code == "MARKET_UNAVAILABLE"


@pytest.mark.parametrize(
    "field", ["timeout_seconds", "max_attempts", "backoff_seconds"]
)
def test_boolean_configuration_rejected(field):
    with pytest.raises(ValidationError):
        MarketSettings(**{field: True})


def test_tls_verification_failure_no_retry():
    import ssl

    def handle(request):
        try:
            raise ssl.SSLCertVerificationError("Synthetic certificate failure")
        except ssl.SSLCertVerificationError as error:
            raise httpx.ConnectError("Synthetic transport failure") from error

    with make_client(handle, wait=lambda s: pytest.fail("TLS retry")) as client:
        assert_failure(Failure.TLS, client.server_time)
        assert len(client.metadata) == 1


def test_public_cookies_not_reused():
    def handle(request):
        assert "cookie" not in request.headers
        return httpx.Response(
            200, json={"serverTime": ms(CUTOFF)}, headers={"set-cookie": "test=value"}
        )

    with make_client(handle) as client:
        client.server_time()
        client.server_time()


@pytest.mark.parametrize("payload", [None, {}, {"symbols": []}, {"symbols": [1]}])
def test_invalid_rules_envelope(payload):
    with make_client(
        lambda r: httpx.Response(200, content=__import__("json").dumps(payload))
    ) as client:
        with pytest.raises(MarketError):
            client.symbol_rules()


def test_rules_identity_only_preserves_absence():
    with make_client(
        lambda r: httpx.Response(200, json={"symbols": [rules()]})
    ) as client:
        result = client.symbol_rules()
        assert result.fields == rules()


def test_close_and_high_low_mapping():
    data = rows(1)
    data[0][1:6] = ["100", "110", "90", "105", "2"]
    candle = normalize_klines(data)[0]
    assert (candle.open, candle.high, candle.low, candle.close, candle.volume_base) == (
        Decimal(100),
        Decimal(110),
        Decimal(90),
        Decimal(105),
        Decimal(2),
    )
