"""Offline protective execution and reopening of the new operational boundary."""

import pytest

from app.agent.monitor import Monitor
from app.db.financial import BrokerDaily
from app.db.session import transaction
from tests.live_fixtures import assembly


@pytest.mark.parametrize(
    ("price", "status", "executed"),
    [
        ("57000", "RUNNING", True),
        ("65000", "RUNNING", True),
        ("50000", "RUNNING", False),
        ("57000", "PAUSED", False),
        ("57000", "STOPPED", False),
        ("60000", "RUNNING", False),
    ],
)
def test_protection_respects_controls_and_daily_lock(
    monkeypatch, tmp_path, price, status, executed
):
    env = assembly(monkeypatch, tmp_path, action="BUY")
    agent = env.agent
    try:
        agent.preflight()
        agent.controls.change("RUNNING")
        assert agent.cycle()["status"] == "EXECUTED"
        chats = sum(path == "/api/chat" for _, path in env.requests)
        env.price[0] = price
        agent.controls.change(status)
        result = Monitor(agent).tick()
        assert (result["status"] == "EXECUTED") is executed, result
        assert sum(path == "/api/chat" for _, path in env.requests) == chats
        portfolio = agent.broker.inspect(agent.identity)
        assert (portfolio["portfolio"]["quantity_btc"] == "0") is executed
        assert portfolio["reconciliation"]["ok"], portfolio
    finally:
        agent.close()


def test_reopen_preserves_position_and_invalidates_old_generation(
    monkeypatch, tmp_path
):
    first = assembly(monkeypatch, tmp_path, action="BUY")
    first.agent.preflight()
    first.agent.controls.change("RUNNING")
    assert first.agent.cycle()["status"] == "EXECUTED"
    before = first.agent.broker.inspect(first.agent.identity)
    generation = first.agent.controls.read()["generation"]
    identity = first.agent.identity
    first.agent.close()
    second = assembly(monkeypatch, tmp_path)
    try:
        assert second.agent.identity == identity
        assert second.agent.controls.read()["state"]["status"] == "STOPPED"
        assert second.agent.controls.read()["generation"] > generation
        assert second.agent.broker.inspect(identity) == before
        second.agent.preflight()
        second.agent.controls.change("RUNNING")
        assert second.agent.cycle()["status"] == "SKIPPED"
        assert not any(path == "/api/chat" for _, path in second.requests)
    finally:
        second.agent.close()


def test_daily_lock_survives_reopen_without_resetting_funds(monkeypatch, tmp_path):
    first = assembly(monkeypatch, tmp_path, action="BUY")
    first.agent.preflight()
    first.agent.controls.change("RUNNING")
    assert first.agent.cycle()["status"] == "EXECUTED"
    first.price[0] = "50000"
    assert Monitor(first.agent).tick()["status"] == "REJECTED"
    before = first.agent.broker.inspect(first.agent.identity)
    identity = first.agent.identity
    day = first.agent.dependencies.clock().date()
    with transaction(first.agent.broker.engine) as session:
        original = session.get(BrokerDaily, (identity.portfolio_id, day)).evidence
        assert original["locked"] is True
    first.agent.close()
    second = assembly(monkeypatch, tmp_path)
    try:
        assert second.agent.broker.inspect(identity) == before
        with transaction(second.agent.broker.engine) as session:
            assert (
                session.get(BrokerDaily, (identity.portfolio_id, day)).evidence
                == original
            )
        assert second.agent.controls.read()["state"]["status"] == "STOPPED"
    finally:
        second.agent.close()
