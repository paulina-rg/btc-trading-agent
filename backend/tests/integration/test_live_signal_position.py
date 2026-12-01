"""Two synthetic UTC days, never a system clock change or real inference."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Event

import pytest
from sqlalchemy import select

from app.agent.errors import AgentError
from app.agent.live import database, runtime
from app.agent.monitor import Monitor
from app.db.financial import BrokerReceipt
from app.db.session import transaction
from app.market.errors import Failure, MarketError
from tests.agent_fixtures import Forecast
from tests.live_fixtures import assembly


def fixture_days(monkeypatch, tmp_path):
    offset = [-1]

    class FixtureDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.now(tz) + timedelta(days=offset[0])

    monkeypatch.setattr(database, "datetime", FixtureDateTime)
    monkeypatch.setattr(runtime, "datetime", FixtureDateTime)
    env = assembly(monkeypatch, tmp_path, action="BUY")
    env.day_offset[0] = -1
    env.clock_offset = offset
    agent = env.agent

    class FixtureClock:
        @property
        def at(self):
            return agent.dependencies.clock()

    forecast = Forecast(FixtureClock())
    forecast.initialize = lambda: forecast
    agent.dependencies.forecast = forecast
    agent.dependencies.llm.service.wall_clock = agent.dependencies.clock
    return env


def next_fixture_day(env):
    env.day_offset[0] = 0
    env.clock_offset[0] = 0


def test_monitor_prepares_new_day_before_scheduler_without_inference(
    monkeypatch, tmp_path
):
    env = fixture_days(monkeypatch, tmp_path)
    agent = env.agent
    try:
        agent.preflight()
        agent.controls.change("RUNNING")
        assert agent.cycle()["status"] == "EXECUTED"
        next_fixture_day(env)
        chats = sum(path == "/api/chat" for _, path in env.requests)
        result = Monitor(agent).tick()
        assert result["status"] == "REJECTED", result
        assert result["reason"] == "NO_PROTECTIVE_CONDITION"
        assert agent.controls.read()["state"]["status"] == "RUNNING"
        assert sum(path == "/api/chat" for _, path in env.requests) == chats
        assert agent.broker.reconcile(agent.identity)["ok"]
    finally:
        agent.close()


@pytest.mark.parametrize(
    "minute,failure,expected",
    [
        (1, Failure.STALE, "WAITING_DAILY_REFERENCE"),
        (4, Failure.STALE, "WAITING_DAILY_REFERENCE"),
        (5, Failure.STALE, "FAILED"),
        (1, Failure.STRUCTURE, "FAILED"),
        (1, Failure.RATE_LIMIT, "FAILED"),
        (1, Failure.BANNED, "FAILED"),
    ],
)
def test_midnight_missing_close_has_bounded_wait(
    monkeypatch, tmp_path, minute, failure, expected
):
    env = fixture_days(monkeypatch, tmp_path)
    agent = env.agent
    try:
        agent.preflight()
        agent.controls.change("RUNNING")
        assert agent.cycle()["status"] == "EXECUTED"
        next_fixture_day(env)
        original_clock = agent.dependencies.clock
        original_acquire = agent.dependencies.market.acquire
        at = agent.dependencies.clock().replace(hour=0, minute=minute)
        agent.dependencies.clock = lambda: at

        def unavailable():
            raise MarketError(
                failure, retry_after=120 if failure == Failure.RATE_LIMIT else None
            )

        agent.dependencies.market.acquire = unavailable
        before = agent.broker.inspect(agent.identity)["portfolio"]
        result = Monitor(agent).tick()
        assert result["status"] == expected, result
        assert agent.broker.inspect(agent.identity)["portfolio"] == before
        if expected == "WAITING_DAILY_REFERENCE":
            assert agent.controls.read()["state"]["status"] == "RUNNING"
            assert Monitor(agent).tick()["status"] == expected
            if minute == 1:
                agent.dependencies.clock = original_clock
                agent.dependencies.market.acquire = original_acquire
                env.price[0] = "57000"
                assert Monitor(agent).tick()["status"] == "EXECUTED"
                assert agent.broker.reconcile(agent.identity)["ok"]
        else:
            assert agent.controls.read()["state"]["status"] == "PAUSED"
    finally:
        agent.close()


@pytest.mark.parametrize("stop", [False, True])
def test_daily_preparation_coalesces_and_stop_invalidates(monkeypatch, tmp_path, stop):
    env = fixture_days(monkeypatch, tmp_path)
    agent = env.agent
    entered, release = Event(), Event()
    try:
        agent.preflight()
        agent.controls.change("RUNNING")
        assert agent.cycle()["status"] == "EXECUTED"
        next_fixture_day(env)
        original = agent.dependencies.market.acquire
        calls = []

        def acquire():
            calls.append(1)
            entered.set()
            assert release.wait(5)
            return original()

        agent.dependencies.market.acquire = acquire
        generation = agent.controls.read()["generation"]
        with ThreadPoolExecutor(2) as pool:
            first = pool.submit(agent._prepare_daily, generation, observation=True)
            assert entered.wait(5)
            second = pool.submit(agent._prepare_daily, generation, observation=True)
            if stop:
                agent.controls.change("STOPPED")
            release.set()
            if stop:
                for future in (first, second):
                    with pytest.raises(AgentError, match="CONTROL_INVALIDATED"):
                        future.result(timeout=10)
            else:
                assert first.result(timeout=10) is None
                assert second.result(timeout=10) is None
        assert len(calls) == 1
        assert agent.broker.reconcile(agent.identity)["ok"]
    finally:
        release.set()
        agent.close()


@pytest.mark.parametrize("scenario", ["SELL", "PROTECTION_PRIORITY", "MONITOR_RACE"])
def test_signal_with_position_and_protection_priority(monkeypatch, tmp_path, scenario):
    env = fixture_days(monkeypatch, tmp_path)
    agent = env.agent
    try:
        agent.preflight()
        agent.controls.change("RUNNING")
        assert agent.cycle()["status"] == "EXECUTED"
        next_fixture_day(env)
        env.action[0] = "SELL" if scenario == "SELL" else "HOLD_POSITION"
        if scenario != "SELL":
            env.price[0] = "57000"
        if scenario == "MONITOR_RACE":
            original = agent._dispatch_request

            def dispatch(request, generation, signature, *, duration=None):
                assert Monitor(agent).tick()["status"] == "EXECUTED"
                return original(request, generation, signature, duration=duration)

            agent._dispatch_request = dispatch
        outcome = agent.cycle()
        if scenario != "MONITOR_RACE":
            assert outcome["status"] == "EXECUTED", outcome
        else:
            assert outcome["status"] in ("FAILED", "CANCELLED"), outcome
        with transaction(agent.broker.engine) as session:
            sells = list(
                session.scalars(
                    select(BrokerReceipt).where(BrokerReceipt.side == "SELL")
                )
            )
            assert len(sells) == 1
            assert sells[0].origin == (
                "SIGNAL_EXIT" if scenario == "SELL" else "STOP_LOSS"
            )
        assert agent.broker.inspect(agent.identity)["portfolio"]["quantity_btc"] == "0"
        assert agent.broker.reconcile(agent.identity)["ok"]
    finally:
        agent.close()
