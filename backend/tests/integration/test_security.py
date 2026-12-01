"""Synthetic credentials only; no network, Ollama process or financial writes."""

import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.security import COOKIE
from app.core.security_config import SecuritySettings
from app.core.sessions import ABSOLUTE, IDLE, Sessions, digest

# Public, synthetic test values; never deployment credentials.
ADMIN = "Synthetic_Admin_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
GATEWAY = "Synthetic_Gateway_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
ORIGIN = {"origin": "http://127.0.0.1:5173"}
BASE = "/api/v1"


def create_app(*args, **kwargs):
    # Defer the default application import until autouse environment isolation.
    from app.main import create_app as factory

    return factory(*args, **kwargs)


@pytest.fixture
def setup(caplog):
    caplog.set_level("INFO", logger="app.security")
    now = [100.0]
    cfg = SecuritySettings(
        auth_enabled=True, admin_auth_secret=ADMIN, llm_gateway_api_key=GATEWAY
    )
    app = create_app(Settings(), security=cfg, clock=lambda: now[0])
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        yield client, app.state.security, now


def login(client):
    return client.post(BASE + "/auth/login", json={"secret": ADMIN}, headers=ORIGIN)


@pytest.mark.parametrize(
    "value",
    [None, "", "short", "x" * 43, "a\n" * 22, "a" * 10000, "é" * 43, "placeholder" * 4],
)
@pytest.mark.parametrize("name", ["admin_auth_secret", "llm_gateway_api_key"])
def test_configuration_rejects_safely(value, name):
    values = dict(
        auth_enabled=True, admin_auth_secret=ADMIN, llm_gateway_api_key=GATEWAY
    )
    values[name] = value
    with pytest.raises(ValueError) as error:
        SecuritySettings(**values)
    assert str(error.value) == "Invalid security configuration"


def test_configuration_independent_and_masked(monkeypatch):
    with pytest.raises(ValueError):
        SecuritySettings(
            auth_enabled=True, admin_auth_secret=ADMIN, llm_gateway_api_key=ADMIN
        )
    cfg = SecuritySettings(
        auth_enabled=True, admin_auth_secret=ADMIN, llm_gateway_api_key=GATEWAY
    )
    assert ADMIN not in repr(cfg) and GATEWAY not in repr(cfg)
    with pytest.raises(ValueError):
        create_app(Settings(env="production"), security=cfg)
    monkeypatch.setenv("AUTH_ENABLED", "invalid-synthetic")
    with pytest.raises(ValueError, match="^Invalid security configuration$"):
        SecuritySettings()


def test_disabled_mode_and_health():
    with TestClient(
        create_app(Settings(), security=SecuritySettings(auth_enabled=False)),
        base_url="http://localhost:8000",
    ) as client:
        assert client.get(BASE + "/health").json() == {
            "status": "ok",
            "service": "btcusdt-ai-trading-agent",
            "version": "0.1.0",
        }
        for path in (
            "/auth/login",
            "/auth/session",
            "/auth/logout",
            "/llm/diagnostic/propose",
        ):
            assert client.post(BASE + path, json={}).status_code == 503


def test_login_cookie_rotation_logout(setup):
    client, state, _ = setup
    response = login(client)
    assert response.status_code == 200
    body = response.json()
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert "path=/api/v1" in cookie and "domain=" not in cookie
    assert "max-age=28800" in cookie
    old = client.cookies.get(COOKIE)
    assert digest(old) in state.sessions.active
    assert old not in response.text and ADMIN not in response.text
    assert client.get(BASE + "/auth/session").status_code == 200
    response = login(client)
    assert client.cookies.get(COOKIE) != old
    assert state.sessions.resolve(old)[0] is None
    csrf = response.json()["csrf_token"]
    response = client.post(
        BASE + "/auth/logout", json={}, headers={**ORIGIN, "x-csrf-token": csrf}
    )
    assert response.status_code == 204
    assert "max-age=0" in response.headers["set-cookie"].lower()
    assert client.get(BASE + "/auth/session").status_code == 401
    client.cookies.set(COOKIE, old)
    assert client.get(BASE + "/auth/session").status_code == 401
    assert body["role"] == "admin"


@pytest.mark.parametrize(
    "payload,status",
    [
        ({}, 422),
        ({"secret": 123}, 422),
        ({"secret": []}, 422),
        ({"secret": "wrong"}, 401),
        ({"secret": ADMIN, "extra": GATEWAY}, 422),
        ([], 422),
        (None, 422),
    ],
)
def test_login_contract_sanitized(setup, payload, status, caplog):
    client, _, _ = setup
    response = client.post(
        BASE + "/auth/login",
        content=json.dumps(payload),
        headers={**ORIGIN, "content-type": "application/json"},
    )
    assert response.status_code == status
    assert ADMIN not in response.text + caplog.text
    assert GATEWAY not in response.text + caplog.text


@pytest.mark.parametrize(
    "body,status",
    [
        (b'{"secret":', 400),
        (b'{"secret":"a","secret":"b"}', 400),
        (b'{"x":NaN}', 400),
        (b"\xff", 400),
        (b" " * 4097, 413),
        (b'{"extra":"Synthetic_Leak"}', 422),
    ],
)
def test_json_and_size(setup, body, status):
    client, _, _ = setup
    response = client.post(
        BASE + "/auth/login",
        content=body,
        headers={**ORIGIN, "content-type": "application/json"},
    )
    assert response.status_code == status
    assert "Synthetic_Leak" not in response.text


@pytest.mark.parametrize(
    "origin",
    [
        None,
        "null",
        "https://evil.test",
        "http://127.0.0.1:9999",
        "http://localhost.evil.test:5173",
    ],
)
def test_origin_exact(setup, origin):
    client, _, _ = setup
    headers = {"origin": origin} if origin is not None else {}
    assert (
        client.post(
            BASE + "/auth/login", json={"secret": ADMIN}, headers=headers
        ).status_code
        == 403
    )


@pytest.mark.parametrize(
    "headers",
    [
        [("origin", ORIGIN["origin"])] * 2,
        [
            ("origin", ORIGIN["origin"]),
            ("content-type", "application/json"),
            ("content-type", "application/json"),
        ],
    ],
)
def test_ambiguous_headers(setup, headers):
    client, _, _ = setup
    response = client.post(BASE + "/auth/login", content="{}", headers=headers)
    assert response.status_code == 400


def test_csrf_bound_to_session(setup):
    client, _, _ = setup
    first = login(client).json()["csrf_token"]
    second = login(client).json()["csrf_token"]
    for token in (None, "wrong", first):
        headers = dict(ORIGIN)
        if token:
            headers["x-csrf-token"] = token
        assert (
            client.post(BASE + "/auth/logout", json={}, headers=headers).status_code
            == 403
        )
    response = client.post(
        BASE + "/auth/logout",
        json={},
        headers=[
            ("origin", ORIGIN["origin"]),
            ("x-csrf-token", second),
            ("x-csrf-token", second),
        ],
    )
    assert response.status_code == 400
    assert client.get(BASE + "/auth/logout").status_code == 405
    assert (
        client.post(
            BASE + "/auth/logout", json={}, headers={"x-csrf-token": second}
        ).status_code
        == 403
    )


@pytest.mark.parametrize("elapsed", [IDLE, ABSOLUTE])
def test_expiry(setup, elapsed):
    client, state, now = setup
    csrf = login(client).json()["csrf_token"]
    token = client.cookies.get(COOKIE)
    if elapsed == ABSOLUTE:
        for _ in range(16):
            now[0] += 1700
            assert client.get(BASE + "/auth/session").status_code == 200
        now[0] = 100 + ABSOLUTE
    else:
        now[0] += elapsed
    assert client.get(BASE + "/auth/session").status_code == 401
    assert state.sessions.resolve(token)[1] == "session_expired"
    assert (
        client.post(
            BASE + "/auth/logout", json={}, headers={**ORIGIN, "x-csrf-token": csrf}
        ).status_code
        == 401
    )


def test_sessions_bounded_concurrent_and_restart(setup):
    client, state, _ = setup
    token = login(client).cookies.get(COOKIE)
    other = create_app(Settings(), security=state.config)
    with TestClient(other, base_url="http://localhost:8000") as second:
        second.cookies.set(COOKIE, token)
        assert second.get(BASE + "/auth/session").status_code == 401
    sessions = Sessions()
    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(lambda _: sessions.create(), range(32)))
    assert sum(r is not None for r in results) == 16
    assert len(sessions.active) == 16
    for _ in range(100):
        sessions.revoke("public-synthetic-unknown")
    assert len(sessions.retired) <= 64


def test_login_limit_window_and_independence(setup):
    client, _, now = setup
    for _ in range(5):
        assert (
            client.post(
                BASE + "/auth/login", json={"secret": "wrong"}, headers=ORIGIN
            ).status_code
            == 401
        )
    response = login(client)
    assert response.status_code == 429 and response.headers["retry-after"] == "60"
    assert client.post(BASE + "/llm/diagnostic/propose", json={}).status_code == 401
    now[0] += 60
    assert login(client).status_code == 200


@pytest.mark.parametrize("key", [None, "", "wrong", ADMIN])
def test_gateway_rejected_before_service_or_context(setup, key, monkeypatch):
    client, state, _ = setup

    def forbidden(*args):
        pytest.fail("Must not construct a context or invoke an executor")

    state.executor = forbidden
    monkeypatch.setattr("app.llm.diagnostics.cases", forbidden)
    headers = {"x-api-key": key} if key is not None else {}
    # Even a malformed oversized body cannot mask an authentication failure.
    assert (
        client.post(
            BASE + "/llm/diagnostic/propose", content=b"x" * 5000, headers=headers
        ).status_code
        == 401
    )


def test_gateway_private_default_and_mechanisms(setup):
    client, _, _ = setup
    login(client)
    path = BASE + "/llm/diagnostic/propose"
    assert client.post(path, json={}).status_code == 401
    assert client.post(path, json={"key": GATEWAY}).status_code == 401
    assert client.post(path + "?key=" + GATEWAY, json={}).status_code == 401
    assert (
        client.post(path, json={}, headers=[("x-api-key", GATEWAY)] * 2).status_code
        == 401
    )
    response = client.post(path, json={}, headers={"x-api-key": GATEWAY})
    assert response.status_code == 503 and "proposal" not in response.text
    assert (
        client.post(
            BASE + "/llm/propose", json={}, headers={"x-api-key": GATEWAY}
        ).status_code
        == 503  # 015.A registers the boundary, without a real executor.
    )
    client.cookies.clear()
    assert (
        client.get(BASE + "/auth/session", headers={"x-api-key": GATEWAY}).status_code
        == 401
    )


@pytest.mark.parametrize(
    "payload",
    [
        {"prompt": "Synthetic_Leak"},
        {"model": "other"},
        {"portfolio": {}},
        {"url": "http://evil.test"},
    ],
)
def test_diagnostic_client_cannot_control_context(setup, payload):
    client, state, _ = setup
    state.executor = lambda _: pytest.fail("Invalid request invoked executor")
    response = client.post(
        BASE + "/llm/diagnostic/propose", json=payload, headers={"x-api-key": GATEWAY}
    )
    assert response.status_code == 422 and "Synthetic_Leak" not in response.text


def test_gateway_mocktransport_service(setup):
    from app.llm.service import LLMService
    from tests.unit.test_llm_grounded import mock_client

    client, state, _ = setup
    requests = []

    def controlled_executor(context):
        llm_client = mock_client(context, 0, requests=requests)
        try:
            return LLMService(llm_client).propose(context).proposal
        finally:
            llm_client.close()

    state.executor = controlled_executor
    response = client.post(
        BASE + "/llm/diagnostic/propose", json={}, headers={"x-api-key": GATEWAY}
    )
    assert response.status_code == 200, response.text
    assert response.json()["diagnostic_only"] is True
    assert requests
    for outgoing in requests:
        assert GATEWAY not in str(outgoing.headers) + outgoing.content.decode()
        assert ADMIN not in outgoing.content.decode()


@pytest.mark.parametrize(
    "failure,status", [("invalid", 502), ("timeout", 504), ("unavailable", 503)]
)
def test_gateway_failures_sanitized(setup, failure, status, caplog):
    from app.llm.errors import Failure, LLMError

    client, state, _ = setup

    def executor(_):
        if failure == "invalid":
            raise RuntimeError(GATEWAY + ADMIN)
        raise LLMError(Failure.TIMEOUT if failure == "timeout" else Failure.UNAVAILABLE)

    state.executor = executor
    response = client.post(
        BASE + "/llm/diagnostic/propose", json={}, headers={"x-api-key": GATEWAY}
    )
    assert response.status_code == status
    assert GATEWAY not in response.text + caplog.text
    assert ADMIN not in response.text + caplog.text


def test_host_headers_cache_docs_and_no_cors(setup, caplog):
    client, state, _ = setup
    assert (
        client.get(BASE + "/health", headers={"host": "evil.test"}).status_code == 400
    )
    assert (
        client.get(
            BASE + "/health", headers={"x-forwarded-host": "evil.test"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            BASE + "/auth/login",
            json={},
            headers={"origin": "http://evil.test", "forwarded": 'host="127.0.0.1"'},
        ).status_code
        == 403
    )
    for path in ("/docs", "/redoc"):
        assert client.get(path).status_code == 404
    response = client.get("/openapi.json")
    assert ADMIN not in response.text and GATEWAY not in response.text
    response = login(client)
    for name, value in (
        ("cache-control", "no-store"),
        ("x-content-type-options", "nosniff"),
        ("x-frame-options", "DENY"),
        ("referrer-policy", "no-referrer"),
    ):
        assert response.headers[name] == value
    assert "access-control-allow-origin" not in response.headers
    assert state.events
    assert "AUTH_REJECTED" in caplog.text
    assert ADMIN not in caplog.text and GATEWAY not in caplog.text
    assert all(
        set(e)
        == {"timestamp", "component", "code", "category", "correlation_id", "result"}
        for e in state.events
    )


def test_raw_asgi_gateway_does_not_read_body(setup):
    import asyncio

    client, _, _ = setup

    async def run():
        messages = []

        async def receive():
            pytest.fail("Unauthenticated gateway read body")

        async def send(message):
            messages.append(message)

        await client.app(
            {
                "type": "http",
                "method": "POST",
                "path": BASE + "/llm/diagnostic/propose",
                "raw_path": b"/api/v1/llm/diagnostic/propose",
                "query_string": b"",
                "headers": [(b"host", b"127.0.0.1:8000")],
                "scheme": "http",
                "server": ("127.0.0.1", 8000),
                "client": ("127.0.0.1", 1234),
                "http_version": "1.1",
            },
            receive,
            send,
        )
        assert messages[0]["status"] == 401

    asyncio.run(run())


@pytest.mark.parametrize(
    "headers,body,status",
    [
        ([(b"content-type", b"application/json")], b"{}", 422),
        ([(b"content-type", b"application/json")], b" " * 4097, 413),
        (
            [(b"content-type", b"application/json"), (b"content-length", b"2")],
            b" " * 4097,
            413,
        ),
        (
            [(b"content-type", b"application/json"), (b"content-length", b"3")],
            b"{}",
            400,
        ),
        (
            [(b"content-type", b"application/json"), (b"content-length", b"9" * 5000)],
            b"{}",
            400,
        ),
        (
            [(b"content-type", b"application/json"), (b"content-length", b"-1")],
            b"{}",
            400,
        ),
        ([(b"content-type", b"text/plain")], b"{}", 415),
        (
            [
                (b"content-type", b"application/json"),
                (b"content-length", b"2"),
                (b"transfer-encoding", b"chunked"),
            ],
            b"{}",
            400,
        ),
    ],
)
def test_actual_stream_size_and_framing(setup, headers, body, status):
    import asyncio

    client, _, _ = setup

    async def run():
        output = []
        parts = [body[:1], body[1:]]

        async def receive():
            data = parts.pop(0)
            return {"type": "http.request", "body": data, "more_body": bool(parts)}

        async def send(message):
            output.append(message)

        await client.app(
            {
                "type": "http",
                "method": "POST",
                "path": BASE + "/auth/login",
                "raw_path": b"/api/v1/auth/login",
                "query_string": b"",
                "headers": [
                    (b"host", b"127.0.0.1:8000"),
                    (b"origin", ORIGIN["origin"].encode()),
                    *headers,
                ],
                "scheme": "http",
                "server": ("127.0.0.1", 8000),
                "client": ("127.0.0.1", 1234),
                "http_version": "1.1",
            },
            receive,
            send,
        )
        assert output[0]["status"] == status

    asyncio.run(run())


def test_surrogate_secret_is_safely_rejected(setup):
    client, _, _ = setup
    assert (
        client.post(
            BASE + "/auth/login",
            content=b'{"secret":"\\ud800"}',
            headers={**ORIGIN, "content-type": "application/json"},
        ).status_code
        == 401
    )


def test_gateway_limiter_expires(setup):
    client, _, now = setup
    path = BASE + "/llm/diagnostic/propose"
    for _ in range(5):
        assert client.post(path, json={}).status_code == 401
    response = client.post(path, json={}, headers={"x-api-key": GATEWAY})
    assert response.status_code == 429 and response.headers["retry-after"] == "60"
    assert login(client).status_code == 200
    now[0] += 60
    assert client.post(path, json={}, headers={"x-api-key": GATEWAY}).status_code == 503


def test_capacity_does_not_evict_legitimate_sessions(setup):
    client, state, now = setup
    first = login(client).cookies.get(COOKIE)
    for _ in range(15):
        client.cookies.clear()
        assert login(client).status_code == 200
    client.cookies.clear()
    assert login(client).status_code == 429
    assert state.sessions.resolve(first)[0] is not None
    client.cookies.set(COOKIE, first)
    assert login(client).status_code == 200  # Replacement of own session allowed.
    now[0] += IDLE
    client.cookies.clear()
    assert login(client).status_code == 200
    assert len(state.sessions.active) == 1


def test_sensitive_cookie_duplicates_rejected(setup):
    client, _, _ = setup
    token = login(client).cookies.get(COOKIE)
    client.cookies.clear()
    assert (
        client.get(
            BASE + "/auth/session",
            headers={"cookie": f"{COOKIE}={token}; {COOKIE}={token}"},
        ).status_code
        == 400
    )


def test_invalid_proposal_and_concurrent_gateway_rejected(setup):
    client, state, _ = setup
    state.executor = lambda _: {
        "action": "BUY",
        "symbol": "BTCUSDT",
        "candle_date": "2020-01-01",
        "reason": "Invented",
    }
    response = client.post(
        BASE + "/llm/diagnostic/propose", json={}, headers={"x-api-key": GATEWAY}
    )
    assert response.status_code == 502
    state.diagnostic_lock.acquire()
    try:
        assert (
            client.post(
                BASE + "/llm/diagnostic/propose",
                json={},
                headers={"x-api-key": GATEWAY},
            ).status_code
            == 503
        )
    finally:
        state.diagnostic_lock.release()
