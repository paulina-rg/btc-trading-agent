"""Actual ASGI boundary, synthetic credentials and isolated controlled DBs."""

from uuid import uuid4

import pytest
from agent_fixtures import assembly
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.security import COOKIE
from app.core.security_config import SecuritySettings

ADMIN = "Synthetic_Admin_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
KEY = "Synthetic_Gateway_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
ORIGIN = {"origin": "http://127.0.0.1:5173"}
GETS = [
    "agent/status",
    "market/snapshot",
    "portfolio",
    "decisions",
    "orders",
    "equity",
    "events",
]
POSTS = ["agent/start", "agent/pause", "agent/stop"]


@pytest.fixture
def setup():
    from app.main import create_app

    fixture = assembly()
    app = create_app(
        Settings(),
        security=SecuritySettings(
            auth_enabled=True, admin_auth_secret=ADMIN, llm_gateway_api_key=KEY
        ),
        controlled_agent=fixture.agent,
    )
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        yield client, fixture, app
    fixture.boundary.close()


def login(client):
    response = client.post("/api/v1/auth/login", json={"secret": ADMIN}, headers=ORIGIN)
    assert response.status_code == 200, response.text
    return {**ORIGIN, "x-csrf-token": response.json()["csrf_token"]}


@pytest.mark.parametrize("path", GETS)
def test_reads_require_session(setup, path):
    client, _, _ = setup
    assert client.get("/api/v1/" + path).status_code == 401
    assert client.get("/api/v1/" + path, headers={"x-api-key": KEY}).status_code == 401


@pytest.mark.parametrize("path", POSTS)
def test_controls_csrf_origin_and_strict_body(setup, path):
    client, _, _ = setup
    headers = login(client)
    assert client.post("/api/v1/" + path, json={}).status_code == 403
    assert client.post("/api/v1/" + path, json={}, headers=ORIGIN).status_code == 403
    assert (
        client.post(
            "/api/v1/" + path, json={"quantity": "1"}, headers=headers
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/" + path,
            content='{"x":1,"x":2}',
            headers={**headers, "content-type": "application/json"},
        ).status_code
        == 400
    )
    assert client.post("/api/v1/" + path, json={}, headers=headers).status_code == 200


@pytest.mark.parametrize("path", GETS + POSTS + ["llm/propose"])
def test_disabled_auth_blocks_all(path):
    from app.main import create_app

    with TestClient(
        create_app(Settings(), security=SecuritySettings(auth_enabled=False)),
        base_url="http://localhost:8000",
    ) as client:
        assert client.get("/api/v1/" + path).status_code == 503


@pytest.mark.parametrize(
    "query",
    [
        "limit=0",
        "limit=101",
        "limit=1.0",
        "offset=-1",
        "offset=10001",
        "limit=1&limit=2",
        "portfolio_id=other",
    ],
)
def test_bounded_pagination_rejected_without_renewal(setup, query):
    client, _, app = setup
    login(client)
    session, _ = app.state.security.sessions.resolve(client.cookies.get(COOKIE))
    before = session.touched
    assert client.get("/api/v1/orders?" + query).status_code == 422
    assert session.touched == before


def test_control_cycle_history_and_exact_money(setup):
    client, fixture, _ = setup
    headers = login(client)
    assert client.get("/api/v1/agent/status").json()["state"]["status"] == "STOPPED"
    assert (
        client.post("/api/v1/agent/start", json={}, headers=headers).status_code == 200
    )
    assert fixture.agent.cycle()["status"] == "EXECUTED"
    portfolio = client.get("/api/v1/portfolio").json()["portfolio"]
    assert isinstance(portfolio["cash"], str)
    orders = client.get("/api/v1/orders?limit=1&offset=0").json()["items"]
    assert len(orders) == 1 and isinstance(orders[0]["execution_price"], str)
    assert (
        client.post("/api/v1/agent/stop", json={}, headers=headers).json()["status"]
        == "STOPPED"
    )
    assert fixture.agent.broker.inspect(fixture.identity)["position_id"] is not None


def test_gateway_independent_rejects_before_inference(setup):
    client, fixture, _ = setup
    login(client)
    path = "/api/v1/llm/propose"
    assert client.post(path, json={}).status_code == 401
    assert (
        client.post(path, json={}, headers=[("x-api-key", KEY)] * 2).status_code == 401
    )
    assert (
        client.post(path, json={"context": {}}, headers={"x-api-key": KEY}).status_code
        == 422
    )
    assert (
        client.post(
            path, json={"context_id": str(uuid4())}, headers={"x-api-key": KEY}
        ).status_code
        == 409
    )
    assert fixture.llm.calls == 0


def test_default_integration_unavailable():
    from app.main import create_app

    app = create_app(
        Settings(),
        security=SecuritySettings(
            auth_enabled=True, admin_auth_secret=ADMIN, llm_gateway_api_key=KEY
        ),
    )
    with TestClient(app, base_url="http://localhost:8000") as client:
        headers = login(client)
        assert client.get("/api/v1/portfolio").status_code == 503
        assert (
            client.post("/api/v1/agent/start", json={}, headers=headers).status_code
            == 503
        )
        assert (
            client.post(
                "/api/v1/llm/propose", json={}, headers={"x-api-key": KEY}
            ).status_code
            == 503
        )


def test_routes_variants_and_large_body(setup):
    client, _, _ = setup
    headers = login(client)
    assert (
        client.post(
            "/api/v1/agent/start",
            content=" " * 4097,
            headers={**headers, "content-type": "application/json"},
        ).status_code
        == 413
    )
    assert (
        client.post("/api/v1/agent/start/", json={}, follow_redirects=False).status_code
        == 403
    )
    assert (
        client.get("/api/v1/portfolio", headers={"host": "evil.example"}).status_code
        == 400
    )
    assert (
        client.post("/api/v1/orders/BUY", json={}, headers=headers).status_code == 404
    )


def test_openapi_security(setup):
    _, _, app = setup
    schema = app.openapi()
    assert schema["paths"]["/api/v1/portfolio"]["get"]["security"] == [
        {"AdminSession": []}
    ]
    assert schema["paths"]["/api/v1/agent/stop"]["post"]["security"] == [
        {"AdminSession": [], "AdminCSRF": []}
    ]
    assert schema["paths"]["/api/v1/llm/propose"]["post"]["security"] == [
        {"GatewayAPIKey": []}
    ]
