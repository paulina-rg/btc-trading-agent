"""Real isolated controlled ledger, passive security and persisted exact linkage."""

import hashlib
from uuid import uuid4

import pytest
from agent_fixtures import assembly
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.security import COOKIE
from app.core.security_config import SecuritySettings
from app.dashboard.projection import project
from app.db.agent import AgentControl, AgentEvidence
from app.db.models import PredictionRow
from app.db.session import transaction

ADMIN = "Synthetic_Admin_016_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
KEY = "Synthetic_Gateway_016_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
ORIGIN = {"origin": "http://127.0.0.1:5173"}


@pytest.fixture
def setup():
    from app.main import create_app

    fixture = assembly()
    app = create_app(
        Settings(),
        security=SecuritySettings(
            auth_enabled=True, admin_auth_secret=ADMIN, llm_gateway_api_key=KEY
        ),
        clock=fixture.clock.monotonic,
        wall_clock=fixture.clock.now,
        controlled_agent=fixture.agent,
    )
    try:
        with TestClient(app, base_url="http://127.0.0.1:8000") as client:
            yield client, fixture, app
    finally:
        fixture.boundary.close()


def login(client):
    response = client.post("/api/v1/auth/login", headers=ORIGIN, json={"secret": ADMIN})
    assert response.status_code == 200
    return {**ORIGIN, "x-csrf-token": response.json()["csrf_token"]}


@pytest.mark.parametrize("path", ["dashboard", "dashboard/decisions/" + str(uuid4())])
def test_auth_before_parameters(setup, path):
    client, _, _ = setup
    assert client.get("/api/v1/" + path + "?limit=invalid").status_code == 401
    assert client.get("/api/v1/" + path, headers={"x-api-key": KEY}).status_code == 401


@pytest.mark.parametrize("condition", ["expired", "revoked", "absolute"])
def test_polling_does_not_renew_or_revive(setup, condition):
    client, fixture, app = setup
    login(client)
    token = client.cookies.get(COOKIE)
    session, _ = app.state.security.sessions.resolve(token)
    touched = session.touched
    for _ in range(12):
        fixture.clock.advance(100)
        assert client.get("/api/v1/dashboard").status_code == 200
        for resource in ("decisions", "orders", "equity", "events"):
            assert (
                client.get("/api/v1/dashboard/history/" + resource).status_code == 200
            )
        assert session.touched == touched
    if condition == "revoked":
        app.state.security.sessions.revoke(token)
    elif condition == "absolute":
        session.started = fixture.clock.monotonic() - 28800
    else:
        fixture.clock.advance(600)
    assert client.get("/api/v1/dashboard").status_code == 401
    assert client.get("/api/v1/dashboard").status_code == 401


def test_empty_initial_exact_and_immutable(setup):
    client, fixture, _ = setup
    login(client)
    path = fixture.agent.broker.engine.url.database
    before = hashlib.sha256(open(path, "rb").read()).hexdigest()
    fixture.market.acquire = lambda: pytest.fail("External market access")
    fixture.forecast.predict = lambda _: pytest.fail("Unexpected inference")
    response = client.get("/api/v1/dashboard")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["portfolio"]["cash"] == "50000"
    assert data["position_id"] is None and data["protection"] is None
    assert data["latest_decision"] is None and data["observation"] is None
    assert data["counts"] == dict(
        executions=0, completed_cycles=0, decisions=0, equity=1, events=5
    )
    assert data["risk_policy"]["risk_fraction"] == "0.01"
    assert data["portfolio_return"] == "0"
    assert data["equity_method"] == "last_100_chronological"
    assert hashlib.sha256(open(path, "rb").read()).hexdigest() == before


@pytest.mark.parametrize("action", ["BUY", "HOLD_CASH"])
def test_cycle_exact_link_and_restart(setup, action):
    client, fixture, _ = setup
    login(client)
    fixture.agent.controls.change("RUNNING")
    fixture.llm.action = action
    fixture.agent.cycle()
    first = client.get("/api/v1/dashboard").json()
    fixture.agent.last_snapshot = {"candle_date": "2099-01-01", "close": "1"}
    fixture.agent.startup()  # Same controlled persisted DB, no cycle/inference.
    second = client.get("/api/v1/dashboard").json()
    assert second["state"]["status"] == "STOPPED"
    assert first["latest_decision"] == second["latest_decision"]
    assert second["observation"]["snapshot"]["candle_date"] != "2099-01-01"
    assert len(second["observation"]["snapshot"]["returns20"]) == 20
    assert len(second["candles"]) == 21
    d = second["latest_decision"]
    assert d["prediction_link"] == "CONTEXT_PREPARED.run_id"
    assert d["prediction"]["prediction_id"] is not None
    assert second["latest_completed_run"]["run_id"] == d["decision"]["run_id"]
    assert second["counts"]["executions"] == (1 if action == "BUY" else 0)
    assert second["counts"]["completed_cycles"] == 1
    assert bool(second["protection"]) == (action == "BUY")
    assert d["tools_observed"] == [
        "get_market_snapshot",
        "get_portfolio_state",
        "get_reference_signal",
    ]
    assert d["reference"]["signal"] == "CASH"
    response = client.get("/api/v1/dashboard/decisions/" + d["decision"]["decision_id"])
    assert response.status_code == 200 and response.json() == d
    assert fixture.forecast.calls == fixture.llm.calls == 1


def test_latest_prediction_not_implicitly_linked(setup):
    client, fixture, _ = setup
    login(client)
    fixture.agent.controls.change("RUNNING")
    fixture.agent.cycle()
    original = client.get("/api/v1/dashboard").json()["latest_decision"]["prediction"][
        "prediction_id"
    ]
    with transaction(fixture.agent.broker.engine) as session:
        row = session.scalar(select(PredictionRow))
        session.add(
            PredictionRow(
                prediction_id=uuid4(),
                symbol=row.symbol,
                observed_candle_date=row.observed_candle_date,
                target_date=row.target_date,
                predicted_return=-0.9,
                model_version=row.model_version,
                generated_at=row.generated_at,
                inference_ms=None,
                seed_predictions=None,
            )
        )
    assert (
        client.get("/api/v1/dashboard").json()["latest_decision"]["prediction"][
            "prediction_id"
        ]
        == original
    )


def test_portfolio_isolation_and_sanitization(setup):
    client, fixture, _ = setup
    login(client)
    fixture.agent.controls.change("RUNNING")
    fixture.agent.cycle()
    with transaction(fixture.agent.broker.engine) as session:
        row = session.scalar(
            select(AgentEvidence).where(AgentEvidence.code == "CONTEXT_PREPARED")
        )
        row.payload = row.payload | {
            "secret": "SENSITIVE_CANARY_016",
            "thinking": "SENSITIVE_CANARY_016",
        }
        proposal = session.scalar(
            select(AgentEvidence).where(AgentEvidence.code == "PROPOSAL_VALIDATED")
        )
        session.add(
            AgentEvidence(
                evidence_id=uuid4(),
                portfolio_id=fixture.identity.portfolio_id,
                run_id=row.run_id,
                at=row.at,
                code="LIVE_DECISION_READY",
                generation=row.generation,
                payload={
                    "proposal": proposal.payload["proposal"],
                    "context": {"prediction": row.payload["prediction"]},
                    "inference": {
                        "result": {"total_seconds": 1.25},
                        "thinking": "SENSITIVE_CANARY_016",
                    },
                },
            )
        )
    data = client.get("/api/v1/dashboard")
    assert "SENSITIVE_CANARY_016" not in data.text
    assert data.json()["latest_decision"]["llm_seconds"] == 1.25
    assert client.get("/api/v1/dashboard/decisions/" + str(uuid4())).status_code == 404
    assert (
        client.get("/api/v1/dashboard?portfolio_id=" + str(uuid4())).status_code == 422
    )


def test_cooldown_and_recovery(setup):
    client, fixture, _ = setup
    login(client)
    with transaction(fixture.agent.broker.engine) as session:
        control = session.get(AgentControl, fixture.identity.portfolio_id)
        control.cooldown = {
            "review_required": True,
            "until": fixture.clock.at.isoformat(),
        }
        control.recovery_error = "REVIEW_REQUIRED"
    data = client.get("/api/v1/dashboard").json()
    assert (
        data["cooldown"]["review_required"]
        and data["recovery_error"] == "REVIEW_REQUIRED"
    )


@pytest.mark.parametrize("query", ["limit=1", "offset=0", "x=1", "limit=1&limit=2"])
def test_dashboard_rejects_all_query(setup, query):
    client, _, _ = setup
    login(client)
    assert client.get("/api/v1/dashboard?" + query).status_code == 422


def test_disabled_and_context_unavailable():
    from app.main import create_app

    for enabled, expected in [(False, 503), (True, 503)]:
        app = create_app(
            Settings(),
            security=SecuritySettings(
                auth_enabled=enabled, admin_auth_secret=ADMIN, llm_gateway_api_key=KEY
            ),
        )
        with TestClient(app, base_url="http://127.0.0.1:8000") as client:
            if enabled:
                login(client)
            assert client.get("/api/v1/dashboard").status_code == expected
            assert (
                client.get("/api/v1/dashboard/history/events").status_code == expected
            )


def test_openapi_and_security_headers(setup):
    client, _, app = setup
    for path in [
        "/dashboard",
        "/dashboard/decisions/{decision_id}",
        "/dashboard/history/{resource}",
    ]:
        operation = app.openapi()["paths"]["/api/v1" + path]["get"]
        assert operation["security"] == [{"AdminSession": []}]
    response = client.get("/api/v1/dashboard")
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-frame-options"] == "DENY"
    assert (
        client.get("/api/v1/dashboard", headers={"host": "evil.example"}).status_code
        == 400
    )


def test_projection_independent_of_snapshot_memory():
    fixture = assembly()
    try:
        fixture.llm.action = "HOLD_CASH"
        fixture.agent.cycle()
        fixture.agent.last_snapshot = None
        assert project(fixture.agent).latest_decision.decision.result == "NO_ORDER"
        assert project(fixture.agent).observation is not None
    finally:
        fixture.boundary.close()


def test_protective_execution_count_and_exact_pnl(setup):
    from decimal import Decimal

    from app.agent.monitor import Monitor

    client, fixture, _ = setup
    login(client)
    fixture.agent.controls.change("RUNNING")
    fixture.agent.cycle()
    fixture.market.price = "56000"
    fixture.clock.advance(61)
    Monitor(fixture.agent).tick()
    data = client.get("/api/v1/dashboard").json()
    history = client.get("/api/v1/orders").json()["items"]
    assert len(history) == data["counts"]["executions"] == 2
    assert data["counts"]["completed_cycles"] == 1
    assert history[-1]["origin"] == "STOP_LOSS"
    assert data["realized_pnl"] == history[-1]["realized_pnl"]
    assert Decimal(data["realized_pnl"]) < 0
    assert data["position_id"] is None and data["protection"] is None


def test_missing_exact_prediction_reference_is_unavailable(setup):
    from app.db.models import DecisionRow

    client, fixture, _ = setup
    login(client)
    fixture.agent.controls.change("RUNNING")
    fixture.agent.cycle()
    with transaction(fixture.agent.broker.engine) as session:
        context = session.scalar(
            select(AgentEvidence).where(AgentEvidence.code == "CONTEXT_PREPARED")
        )
        context.payload = context.payload | {
            "prediction": {"prediction_id": str(uuid4())}
        }
        row = session.scalar(select(DecisionRow))
        assert row.prediction_id is None
    data = client.get("/api/v1/dashboard").json()
    assert data["latest_decision"]["prediction"] is None
    assert data["latest_decision"]["reference"] is None


def test_foreign_decision_id_not_returned(setup):
    from app.dashboard.projection import detail
    from app.db.models import DecisionRow

    client, fixture, _ = setup
    login(client)
    fixture.agent.controls.change("RUNNING")
    fixture.agent.cycle()
    with transaction(fixture.agent.broker.engine) as session:
        row = session.scalar(select(DecisionRow))
        assert detail(session, row, uuid4()) is None


def test_expiry_during_projection_rechecked_without_renewal(setup, monkeypatch):
    import app.api.routes.dashboard as routes

    client, fixture, _ = setup
    login(client)
    original = routes.project

    def delayed(agent):
        result = original(agent)
        fixture.clock.advance(1801)
        return result

    monkeypatch.setattr(routes, "project", delayed)
    assert client.get("/api/v1/dashboard").status_code == 401


def test_passive_read_without_network_access(setup, monkeypatch):
    import socket

    client, _, _ = setup
    login(client)

    def forbidden(*args, **kwargs):
        pytest.fail("Dashboard attempted external network access")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    assert client.get("/api/v1/dashboard").status_code == 200


def test_launcher_deliberate_and_diagnostic_unchanged():
    from app.db.session import ROOT

    launcher = (ROOT / "scripts/start-live-paper-backend.ps1").read_text(
        encoding="utf8"
    )
    for expected in (
        "--factory",
        "app.agent.live.assembly:create_live_app",
        "--no-access-log",
        "--no-proxy-headers",
        "--workers 1",
        "-AsSecureString",
    ):
        assert expected in launcher
    assert "app.main:app" in (ROOT / "scripts/start-secure-backend.ps1").read_text()


@pytest.mark.parametrize("with_previous_cycle", [False, True])
def test_latest_persisted_acquisition_without_new_decision(setup, with_previous_cycle):
    client, fixture, _ = setup
    login(client)
    if with_previous_cycle:
        fixture.agent.controls.change("RUNNING")
        fixture.llm.action = "HOLD_CASH"
        fixture.agent.cycle()
    fixture.clock.advance(100)
    observation = fixture.market.acquire()  # Synthetic, no financial inference.
    with transaction(fixture.agent.broker.engine) as session:
        session.add(
            AgentEvidence(
                evidence_id=uuid4(),
                portfolio_id=fixture.identity.portfolio_id,
                run_id=None,
                at=fixture.clock.now(),
                code="LIVE_DAILY_ACQUIRED",
                generation=0,
                payload={
                    "snapshot": observation.snapshot.model_dump(mode="json"),
                    "acquired_at": fixture.clock.now().isoformat(),
                    "transport": "SIMULATED_HTTP",
                },
            )
        )
    data = client.get("/api/v1/dashboard").json()
    assert data["observation"]["time_basis"] == "acquired_at"
    assert data["observation"]["source"] == "SYNTHETIC_FIXTURE"
    assert data["observation"]["run_id"] is None
    assert data["counts"]["completed_cycles"] == int(with_previous_cycle)
    assert bool(data["latest_decision"]) == with_previous_cycle


@pytest.mark.parametrize("resource", ["decisions", "orders", "equity", "events"])
def test_passive_histories_match_legacy_without_renewal(setup, resource):
    client, fixture, app = setup
    assert (
        client.get(
            "/api/v1/dashboard/history/" + resource + "?limit=invalid"
        ).status_code
        == 401
    )
    login(client)
    fixture.agent.controls.change("RUNNING")
    fixture.agent.cycle()
    expected = client.get("/api/v1/" + resource + "?limit=1&offset=0").json()
    session, _ = app.state.security.sessions.resolve(client.cookies.get(COOKIE))
    touched = session.touched
    fixture.clock.advance(10)
    response = client.get("/api/v1/dashboard/history/" + resource + "?limit=1&offset=0")
    assert response.status_code == 200, response.text
    data = response.json()
    if resource == "events":
        for item in expected["items"]:
            item["payload"] = {}
    assert data == expected
    assert session.touched == touched


@pytest.mark.parametrize(
    "query",
    [
        "limit=0",
        "limit=101",
        "offset=10001",
        "limit=1.0",
        "limit=1&limit=2",
        "portfolio_id=other",
        "offset=-1",
    ],
)
def test_passive_history_pagination_rejected_without_renewal(setup, query):
    client, fixture, app = setup
    login(client)
    session, _ = app.state.security.sessions.resolve(client.cookies.get(COOKIE))
    touched = session.touched
    fixture.clock.advance(10)
    assert client.get("/api/v1/dashboard/history/events?" + query).status_code == 422
    assert session.touched == touched


def test_expiry_during_passive_history_read(setup, monkeypatch):
    import app.api.routes.dashboard as routes

    client, fixture, _ = setup
    login(client)
    original = routes.read_history

    def delayed(*args):
        result = original(*args)
        fixture.clock.advance(1801)
        return result

    monkeypatch.setattr(routes, "read_history", delayed)
    assert client.get("/api/v1/dashboard/history/events").status_code == 401
