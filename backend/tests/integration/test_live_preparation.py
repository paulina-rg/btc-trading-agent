"""Ordinary authenticated START: real Live composition, isolated mock I/O."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Event

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.agent.controls import Controls
from app.db.financial import _BROKER_WRITE, BrokerDaily
from app.db.models import RunRow
from app.db.session import transaction
from app.llm import resources
from tests.agent_fixtures import Forecast
from tests.integration.test_agent_api_security import ADMIN, KEY, login
from tests.live_fixtures import assembly


@pytest.fixture
def ordinary(monkeypatch, tmp_path):
    from app.agent.live import assembly as factory

    env = assembly(monkeypatch, tmp_path)

    class FixtureClock:
        @property
        def at(self):
            return env.agent.dependencies.clock()

    forecast = Forecast(FixtureClock())
    forecast.initialize = lambda: forecast
    env.agent.dependencies.forecast = forecast
    original_guard = resources.MemoryGuard

    class DeterministicGuard(original_guard):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs, wait=lambda seconds: None)

    monkeypatch.setattr(resources, "MemoryGuard", DeterministicGuard)
    monkeypatch.setenv("AUTH_ENABLED", "true")
    monkeypatch.setenv("ADMIN_AUTH_SECRET", ADMIN)
    monkeypatch.setenv("LLM_GATEWAY_API_KEY", KEY)
    # The same public factory and routes; dependencies were constructed under
    # the mandatory isolated-database test seam. No scheduler is run in controls tests.
    monkeypatch.setattr(factory, "LiveDatabase", lambda key, security: env.boundary)
    monkeypatch.setattr(factory, "LiveRuntime", lambda boundary: env.agent)
    original_create = factory.create_app

    def create(**kwargs):
        return original_create(**(kwargs | {"controlled_background": False}))

    monkeypatch.setattr(factory, "create_app", create)
    app = factory.create_live_app()
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        headers = login(client)
        assert not env.requests  # Lifespan never queries market/models or trades.
        yield client, headers, env


def post(client, headers, action):
    return client.post("/api/v1/agent/" + action, json={}, headers=headers)


def assert_no_finance(client, env):
    assert client.get("/api/v1/orders").json()["items"] == []
    assert env.agent.broker.inspect(env.agent.identity)["portfolio"]["cash"] == "50000"
    assert not any(path == "/api/chat" for _, path in env.requests)


def test_start_prepares_after_lifespan_without_private_preflight(ordinary):
    client, headers, env = ordinary
    assert not client.get("/api/v1/agent/status").json()["dependency_status"]["ready"]
    assert post(client, headers, "start").status_code == 200
    state = client.get("/api/v1/agent/status").json()
    assert state["state"]["status"] == "RUNNING"
    assert state["dependency_status"]["ready"]
    assert_no_finance(client, env)


@pytest.mark.parametrize("action", ["pause", "stop"])
def test_resume_renews_expired_preparation(ordinary, action):
    client, headers, env = ordinary
    assert post(client, headers, "start").status_code == 200
    assert post(client, headers, action).status_code == 200
    # Deterministic aging, not a 31-second sleep or a system clock change.
    env.agent.market_ready_at -= timedelta(seconds=31)
    before = sum(path == "/api/v3/time" for _, path in env.requests)
    assert post(client, headers, "start").status_code == 200
    assert sum(path == "/api/v3/time" for _, path in env.requests) >= before + 3
    assert_no_finance(client, env)


@pytest.mark.parametrize("failure", ["clock", "ram", "ollama", "busy", 418, 429])
def test_start_unavailable_never_activates_or_trades(ordinary, failure):
    client, headers, env = ordinary
    if failure == "clock":
        env.server_offset[0] = 60
    elif failure == "ram":
        env.agent.dependencies.llm.resource_reader = lambda: 0
    elif failure == "ollama":

        def unavailable(request):
            raise httpx.ConnectError("synthetic unavailable")

        env.agent.dependencies.llm.client._http._transport = httpx.MockTransport(
            unavailable
        )
    elif failure == "busy":
        from app.llm.errors import Failure, LLMError

        def busy():
            raise LLMError(Failure.BUSY)

        env.agent.dependencies.llm.verify_identity = busy
    else:
        env.agent.client._http._transport = httpx.MockTransport(
            lambda request: httpx.Response(failure, headers={"Retry-After": "120"})
        )
    response = post(client, headers, "start")
    assert response.status_code == 503
    state = client.get("/api/v1/agent/status").json()
    assert state["state"]["status"] == "STOPPED"
    assert not state["dependency_status"]["ready"]
    assert state["dependency_status"]["last_failure"]
    if failure in (418, 429):
        assert state["cooldown"]
        assert post(client, headers, "start").status_code == 503
    assert_no_finance(client, env)


@pytest.mark.parametrize(
    "action", ["stop", "pause", "concurrent_start", "stop_then_start"]
)
def test_controls_remain_responsive_during_preparation(ordinary, action):
    client, headers, env = ordinary
    entered, release = Event(), Event()
    original = env.agent.dependencies.llm.verify_identity

    def delayed():
        entered.set()
        assert release.wait(5)
        return original()

    env.agent.dependencies.llm.verify_identity = delayed
    with ThreadPoolExecutor(2) as pool:
        pending = pool.submit(post, client, headers, "start")
        assert entered.wait(5)
        try:
            if action == "concurrent_start":
                assert post(client, headers, "start").status_code == 503
            else:
                assert (
                    post(
                        client, headers, "pause" if action == "pause" else "stop"
                    ).status_code
                    == 200
                )
                if action == "stop_then_start":
                    assert post(client, headers, "start").status_code == 503
        finally:
            release.set()
        response = pending.result(timeout=10)
    if action == "concurrent_start":
        assert response.status_code == 200
    else:
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "CONTROL_INVALIDATED"
        assert env.agent.controls.read()["state"]["status"] == (
            "PAUSED" if action == "pause" else "STOPPED"
        )
        env.agent.dependencies.llm.verify_identity = original
        assert post(client, headers, "start").status_code == 200
    assert_no_finance(client, env)


def test_repeated_start_does_not_repeat_preparation(ordinary):
    client, headers, env = ordinary
    first = post(client, headers, "start")
    count = len(env.requests)
    second = post(client, headers, "start")
    assert first.json() == second.json()
    assert len(env.requests) == count
    assert_no_finance(client, env)


def test_rejected_start_does_not_renew_admin_session(ordinary):
    client, headers, env = ordinary
    session = next(iter(client.app.state.security.sessions.active.values()))
    touched = session.touched
    env.server_offset[0] = 60
    assert post(client, headers, "start").status_code == 503
    assert session.touched == touched


def test_session_expired_during_preparation_cannot_activate(ordinary):
    client, headers, env = ordinary
    session = next(iter(client.app.state.security.sessions.active.values()))
    touched = session.touched
    original = env.agent.dependencies.llm.verify_identity

    def expired():
        identity = original()
        client.app.state.security.sessions.clock = lambda: touched + 1801
        return identity

    env.agent.dependencies.llm.verify_identity = expired
    assert post(client, headers, "start").status_code == 401
    assert env.agent.controls.read()["state"]["status"] == "STOPPED"
    assert session.touched == touched


def test_start_keeps_daily_lock_and_balance(ordinary):
    client, headers, env = ordinary
    with transaction(env.agent.broker.engine) as session:
        session.info["broker_write"] = _BROKER_WRITE
        daily = session.scalars(select(BrokerDaily)).one()
        original = daily.evidence
        daily.evidence = original | {
            "locked": True,
            "activated_at": original["observed_at"],
        }
    assert post(client, headers, "start").status_code == 200
    with transaction(env.agent.broker.engine) as session:
        assert session.scalars(select(BrokerDaily)).one().evidence["locked"]
    assert_no_finance(client, env)


def test_preparation_and_resume_do_not_repeat_existing_candle(ordinary):
    client, headers, env = ordinary
    assert post(client, headers, "start").status_code == 200
    assert env.agent.cycle()["status"] == "NO_ORDER"
    chats = sum(path == "/api/chat" for _, path in env.requests)
    assert post(client, headers, "pause").status_code == 200
    env.agent.market_ready_at -= timedelta(seconds=31)
    assert post(client, headers, "start").status_code == 200
    with transaction(env.agent.broker.engine) as session:
        assert len(session.scalars(select(RunRow)).all()) == 1
    assert sum(path == "/api/chat" for _, path in env.requests) == chats


def test_stop_entry_before_start_still_invalidates_at_commit(ordinary, monkeypatch):
    client, headers, env = ordinary
    stop_entered, commit_stop, preparing, finish_preparation = (
        Event() for _ in range(4)
    )
    original_change = Controls.change
    original_models = env.agent.dependencies.llm.verify_identity

    def change(control, status, *args, **kwargs):
        if status == "STOPPED" and not stop_entered.is_set():
            stop_entered.set()
            assert commit_stop.wait(5)
        return original_change(control, status, *args, **kwargs)

    def models():
        preparing.set()
        assert finish_preparation.wait(5)
        return original_models()

    monkeypatch.setattr(Controls, "change", change)
    env.agent.dependencies.llm.verify_identity = models
    with ThreadPoolExecutor(2) as pool:
        stop = pool.submit(post, client, headers, "stop")
        assert stop_entered.wait(5)
        start = pool.submit(post, client, headers, "start")
        try:
            assert preparing.wait(5)
            commit_stop.set()
            assert stop.result(timeout=5).status_code == 200
        finally:
            commit_stop.set()
            finish_preparation.set()
        assert start.result(timeout=10).status_code == 503
    assert env.agent.controls.read()["state"]["status"] == "STOPPED"
