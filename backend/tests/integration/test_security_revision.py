"""Prompt 012.1 regressions; public synthetic fixtures, no real inference."""

import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.core.sessions import ABSOLUTE, IDLE, digest
from tests.integration.test_security import ADMIN, BASE, GATEWAY, ORIGIN, login
from tests.integration.test_security import setup as setup


@pytest.mark.parametrize(
    "case,status",
    [
        ("csrf", 403),
        ("origin", 403),
        ("malformed", 400),
        ("contract", 422),
        ("query", 400),
        ("content-type", 415),
        ("oversized", 413),
        ("duplicate-json", 400),
        ("duplicate-csrf", 400),
        ("non-object", 422),
    ],
)
def test_rejected_mutation_does_not_extend_original_idle_deadline(setup, case, status):
    client, state, now = setup
    response = login(client)
    token = client.cookies.get("btc_agent_session")
    current = state.sessions.active[digest(token)]
    original_wall = current.last_activity
    csrf = response.json()["csrf_token"]
    now[0] += IDLE - 1
    headers = {**ORIGIN, "x-csrf-token": csrf, "content-type": "application/json"}
    body = "{}"
    query = ""
    if case == "csrf":
        headers["x-csrf-token"] = "wrong"
    if case == "origin":
        headers["origin"] = "http://evil.test"
    if case == "malformed":
        body = "{"
    if case == "contract":
        body = '{"extra":true}'
    if case == "query":
        query = "?extra=true"
    if case == "content-type":
        headers["content-type"] = "text/plain"
    if case == "oversized":
        body = " " * 4097
    if case == "duplicate-json":
        body = '{"a":1,"a":2}'
    if case == "duplicate-csrf":
        headers = [*headers.items(), ("x-csrf-token", csrf)]
    if case == "non-object":
        body = "[]"
    rejected = client.post(BASE + "/auth/logout" + query, content=body, headers=headers)
    assert rejected.status_code == status
    assert current.touched == 100
    assert current.last_activity == original_wall
    now[0] = 100 + IDLE + 1
    assert client.get(BASE + "/auth/session").status_code == 401


def test_read_only_resolve_and_valid_activity_commit(setup):
    client, state, now = setup
    login(client)
    token = client.cookies.get("btc_agent_session")
    current, _ = state.sessions.resolve(token)
    now[0] += IDLE - 1
    assert state.sessions.resolve(token)[0] is current
    assert current.touched == 100
    response = client.get(BASE + "/auth/session")
    assert response.status_code == 200
    assert current.touched == now[0]
    assert response.json()["expires_in_seconds"] == IDLE
    now[0] += 2
    assert client.get(BASE + "/auth/session").status_code == 200


@pytest.mark.parametrize(
    "mode", ["revoked", "idle-expired", "absolute-expired", "wrong-object"]
)
def test_activity_commit_cannot_restore_stale_session(setup, mode):
    client, state, now = setup
    login(client)
    token = client.cookies.get("btc_agent_session")
    original, _ = state.sessions.resolve(token)
    expected = original
    if mode == "revoked":
        state.sessions.revoke(token)
    if mode == "idle-expired":
        now[0] += IDLE
    if mode == "absolute-expired":
        # Legitimate earlier activity cannot extend the absolute deadline.
        for _ in range(16):
            now[0] += 1700
            assert state.sessions.touch(token, original)[0] is original
        now[0] = 100 + ABSOLUTE
    if mode == "wrong-object":
        expected = object()
    before = original.touched
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(state.sessions.touch, token, expected).result(timeout=5)
    assert result[0] is None
    assert original.touched == before
    assert state.sessions.revoke_valid(token, expected)[0] is False


def test_late_logout_rechecks_revocation_and_expiration(setup, monkeypatch):
    import app.api.routes.auth as route

    client, state, now = setup
    csrf = login(client).json()["csrf_token"]
    token = client.cookies.get("btc_agent_session")
    original_parse = route.parse

    def parse_then_expire(request, model):
        result = original_parse(request, model)
        now[0] += IDLE
        return result

    monkeypatch.setattr(route, "parse", parse_then_expire)
    assert (
        client.post(
            BASE + "/auth/logout", json={}, headers={**ORIGIN, "x-csrf-token": csrf}
        ).status_code
        == 401
    )
    assert state.sessions.resolve(token)[0] is None


def test_csrf_middleware_and_dependency_share_validation_without_touch(
    setup, monkeypatch
):
    client, state, _ = setup
    csrf = login(client).json()["csrf_token"]
    original = state.sessions.resolve
    calls = []

    def counted(token):
        calls.append(token)
        return original(token)

    monkeypatch.setattr(state.sessions, "resolve", counted)
    assert (
        client.post(
            BASE + "/auth/logout", json={}, headers={**ORIGIN, "x-csrf-token": csrf}
        ).status_code
        == 204
    )
    assert len(calls) == 1


def test_openapi_bodies_security_and_responses_are_documentation_only(setup):
    client, state, _ = setup
    schema = client.app.openapi()
    models = schema["components"]["schemas"]
    assert {"LoginRequest", "EmptyRequest", "SessionResponse"} <= models.keys()
    assert models["LoginRequest"]["additionalProperties"] is False
    assert models["EmptyRequest"]["additionalProperties"] is False
    schemes = schema["components"]["securitySchemes"]
    assert {"AdminSession", "AdminCSRF", "GatewayAPIKey"} == schemes.keys()
    assert schemes["AdminSession"]["in"] == "cookie"
    assert schemes["AdminSession"]["name"] == "btc_agent_session"
    assert schemes["AdminCSRF"]["name"] == "X-CSRF-Token"
    assert schemes["GatewayAPIKey"]["name"] == "X-API-Key"
    for path, model in (
        ("auth/login", "LoginRequest"),
        ("auth/logout", "EmptyRequest"),
        ("llm/diagnostic/propose", "EmptyRequest"),
    ):
        operation = schema["paths"][BASE + "/" + path]["post"]
        body = operation["requestBody"]
        assert body["required"] is True
        assert body["content"]["application/json"]["schema"] == {
            "$ref": "#/components/schemas/" + model
        }
        assert {"400", "401", "403", "413", "415", "422", "429", "503"} <= operation[
            "responses"
        ].keys()
    assert schema["paths"][BASE + "/auth/login"]["post"]["security"] == []
    assert schema["paths"][BASE + "/auth/session"]["get"]["security"] == [
        {"AdminSession": []}
    ]
    assert schema["paths"][BASE + "/auth/logout"]["post"]["security"] == [
        {"AdminSession": [], "AdminCSRF": []}
    ]
    gateway = schema["paths"][BASE + "/llm/diagnostic/propose"]["post"]
    assert gateway["security"] == [{"GatewayAPIKey": []}]
    assert "disabled by default" in gateway["description"]
    assert {"502", "503", "504"} <= gateway["responses"].keys()
    assert schema is client.app.openapi()  # per-application schema cache
    assert not state.login_limit.failures and not state.gateway_limit.failures
    serialized = json.dumps(schema)
    assert ADMIN not in serialized and GATEWAY not in serialized
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404


def test_openapi_does_not_add_gateway_authentication_or_double_failures(setup):
    client, state, _ = setup
    client.get("/openapi.json")
    path = BASE + "/llm/diagnostic/propose"
    for count in range(1, 6):
        assert client.post(path, content=b"malformed").status_code == 401
        assert len(state.gateway_limit.failures) == count
    assert client.post(path, json={}).status_code == 429
    assert not state.login_limit.failures


def test_valid_gateway_uses_one_prebody_auth_check(setup, monkeypatch):
    client, state, _ = setup
    calls = []
    original = state.gateway_limit.check

    def counted(*args, **kwargs):
        calls.append(kwargs)
        return original(*args, **kwargs)

    monkeypatch.setattr(state.gateway_limit, "check", counted)
    response = client.post(
        BASE + "/llm/diagnostic/propose", json={}, headers={"x-api-key": GATEWAY}
    )
    assert response.status_code == 503
    assert calls == [{}]


def test_health_openapi_keeps_original_catalog():
    from app.core.config import Settings
    from tests.integration.test_security import create_app

    app = create_app(Settings())
    schema = app.openapi()
    assert set(schema["paths"]) == {BASE + "/health"}
    assert "securitySchemes" not in schema.get("components", {})
    assert "LoginRequest" not in schema["components"]["schemas"]
