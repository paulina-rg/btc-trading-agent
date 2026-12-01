"""Existing authentication around the new Live Paper composition, offline."""

from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.security_config import SecuritySettings
from tests.integration.test_agent_api_security import ADMIN, KEY, login
from tests.live_fixtures import assembly


def test_live_controls_and_gateway_keep_independent_authority(monkeypatch, tmp_path):
    from app.main import create_app

    env = assembly(monkeypatch, tmp_path)
    env.agent.preflight()
    app = create_app(
        Settings(),
        security=SecuritySettings(
            auth_enabled=True, admin_auth_secret=ADMIN, llm_gateway_api_key=KEY
        ),
        controlled_agent=env.agent,
    )
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        assert client.get("/api/v1/portfolio").status_code == 401
        assert (
            client.post(
                "/api/v1/llm/propose",
                json={"context_id": str(uuid4())},
                headers={"x-api-key": "wrong"},
            ).status_code
            == 401
        )
        headers = login(client)
        # Lifespan invalidates old evidence; ordinary START now prepares again.
        assert not env.agent.ready
        assert (
            client.post("/api/v1/agent/start", json={}, headers=headers).status_code
            == 200
        )
        assert (
            client.get("/api/v1/agent/status").json()["provenance"] == "LIVE_PAPER_015B"
        )
        assert (
            client.post(
                "/api/v1/llm/propose",
                json={"context_id": str(uuid4())},
                headers={"x-api-key": KEY},
            ).status_code
            == 409
        )
        assert (
            client.post("/api/v1/agent/buy", json={}, headers=headers).status_code
            == 404
        )
        assert (
            client.post("/api/v1/agent/pause", json={}, headers=headers).status_code
            == 200
        )
        assert (
            client.post("/api/v1/agent/stop", json={}, headers=headers).status_code
            == 200
        )
        assert client.get("/api/v1/orders").json()["items"] == []
    assert not env.boundary._active
