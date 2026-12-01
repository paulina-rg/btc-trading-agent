"""Offline integration through the new boundary; no real exchange or Qwen calls."""

import pytest
from sqlalchemy import select

from app.agent.errors import AgentError
from app.agent.live.database import LiveDatabase
from app.agent.live.runtime import LiveRuntime
from app.db.agent import AgentEvidence
from app.db.session import ROOT, transaction
from tests.live_fixtures import assembly


@pytest.mark.parametrize("action", ["HOLD_CASH", "BUY"])
def test_first_daily_cycle_is_legitimate_and_cannot_duplicate(
    monkeypatch, tmp_path, action
):
    env = assembly(monkeypatch, tmp_path, action=action)
    agent = env.agent
    try:
        assert agent.controls.read()["state"]["status"] == "STOPPED"
        with pytest.raises(AgentError, match="DEPENDENCY_UNAVAILABLE"):
            agent.controls.change("RUNNING")
        agent.preflight()
        agent.controls.change("RUNNING")
        result = agent.cycle()
        assert result["status"] == (
            "NO_ORDER" if action == "HOLD_CASH" else "EXECUTED"
        ), result
        assert agent.broker.reconcile(agent.identity)["ok"]
        chats = sum(path == "/api/chat" for _, path in env.requests)
        assert chats == 2
        second = agent.cycle()
        assert second["status"] == "SKIPPED", second
        assert sum(path == "/api/chat" for _, path in env.requests) == chats
        agent.controls.change("STOPPED")
        assert agent.controls.read()["state"]["status"] == "STOPPED"
    finally:
        agent.close()


def test_test_adapters_cannot_be_used_on_operational_path():
    boundary = object.__new__(LiveDatabase)
    boundary._active = True
    boundary.path = ROOT / "data/runtime/agent.sqlite3"
    with pytest.raises(AgentError, match="TEST_ADAPTERS_REQUIRE_ISOLATED_DATABASE"):
        LiveRuntime(boundary, resource_reader=lambda: 6 * 1024**3)


def test_model_preflight_alone_and_restart_never_authorize_start(monkeypatch, tmp_path):
    env = assembly(monkeypatch, tmp_path)
    try:
        env.agent.model_preflight()
        with pytest.raises(AgentError, match="DEPENDENCY_UNAVAILABLE"):
            env.agent.controls.change("RUNNING")
        env.agent.market_preflight()
        assert env.agent.available()
        env.agent.startup()
        assert not env.agent.available()
    finally:
        env.agent.close()


@pytest.mark.parametrize("offset", [-0.5, 0.5])
def test_three_new_clock_samples_precede_market_authorization(
    monkeypatch, tmp_path, offset
):
    env = assembly(monkeypatch, tmp_path)
    env.server_offset[0] = offset
    try:
        env.agent.market_preflight()
        assert [path for host, path in env.requests if host == "MEXC_SIMULATED"][
            :3
        ] == ["/api/v3/time"] * 3
        with transaction(env.agent.broker.engine) as session:
            samples = session.scalars(
                select(AgentEvidence).where(AgentEvidence.code == "LIVE_CLOCK_MEASURED")
            ).all()
            assert len(samples) >= 3
            assert all(row.payload["verdict"] == "ACCEPTED" for row in samples)
    finally:
        env.agent.close()


def test_clock_rejection_retains_measured_daily_acquisition(monkeypatch, tmp_path):
    env = assembly(monkeypatch, tmp_path)
    env.server_offset[0] = 60
    try:
        with pytest.raises(AgentError, match="MARKET_CLOCK_COHERENCE_UNVERIFIED"):
            env.agent.market_preflight()
        with transaction(env.agent.broker.engine) as session:
            row = session.scalars(
                select(AgentEvidence).where(AgentEvidence.code == "LIVE_CLOCK_MEASURED")
            ).one()
            assert 59 <= row.payload["lower_seconds"] <= 61
            assert row.payload["verdict"] == "REJECTED"
        assert env.agent.controls.read()["state"]["status"] == "STOPPED"
        assert (
            env.agent.broker.inspect(env.agent.identity)["portfolio"]["cash"] == "50000"
        )
    finally:
        env.agent.close()
