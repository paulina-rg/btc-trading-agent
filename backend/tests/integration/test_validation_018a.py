"""Authenticated reconstruction with frozen CPU LSTM and controlled HTTP only."""

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.agent.monitor import Monitor
from app.core.config import Settings
from app.core.security_config import SecuritySettings
from app.db.base import Base
from app.db.session import transaction
from tests.integration.test_agent_api_security import ADMIN, KEY, login
from tests.live_fixtures import assembly


def persisted_tables(agent):
    rows = {}
    with transaction(agent.broker.engine) as session:
        for table in Base.metadata.sorted_tables:
            values = session.execute(select(table)).mappings().all()
            if values:
                rows[table.name] = [dict(row) for row in values]
    return rows


def export(scenario, evidence):
    destination = os.environ.get("VALIDATION_018A_EVIDENCE")
    if destination:
        path = Path(destination) / ("scenario-" + scenario.lower() + ".json")
        assert not path.exists(), "Do not overwrite prior evidence"
        path.write_text(json.dumps(evidence, default=str, indent=2) + "\n", "utf-8")


@pytest.mark.parametrize("scenario", ["HOLD", "BUY", "SL", "TP"])
def test_authenticated_reconstruction(monkeypatch, tmp_path, scenario):
    from app.main import create_app

    env = assembly(
        monkeypatch, tmp_path, action="HOLD_CASH" if scenario == "HOLD" else "BUY"
    )
    agent = env.agent
    app = create_app(
        Settings(),
        security=SecuritySettings(
            auth_enabled=True, admin_auth_secret=ADMIN, llm_gateway_api_key=KEY
        ),
        controlled_agent=agent,
        controlled_background=False,
    )
    evidence = {
        "provenance": "CONTROLLED/SYNTHETIC_TEST",
        "scenario": scenario,
        "forecast": "Frozen original LSTM CPU; synthetic flat candles, no TE",
        "ollama": "httpx.MockTransport; no authentic Qwen inference",
        "database": str(tmp_path / "agent.sqlite3"),
    }
    try:
        with TestClient(app, base_url="http://127.0.0.1:8000") as client:
            assert client.post("/api/v1/agent/start", json={}).status_code == 401
            headers = login(client)
            initial = client.get("/api/v1/dashboard").json()
            assert initial["state"]["status"] == "STOPPED"
            assert (
                client.post("/api/v1/agent/start", json={}, headers=headers).status_code
                == 200
            )
            assert agent.ready
            result = agent.cycle()
            assert result["status"] == (
                "NO_ORDER" if scenario == "HOLD" else "EXECUTED"
            )
            assert agent.cycle()["status"] == "SKIPPED"
            first = client.get("/api/v1/dashboard").json()
            detail = first["latest_decision"]
            assert detail["prediction"]["prediction_id"]
            assert len(detail["tools_observed"]) == 3
            assert first["counts"]["executions"] == (0 if scenario == "HOLD" else 1)
            monitor = None
            if scenario in ("SL", "TP"):
                env.price[0] = "57000" if scenario == "SL" else "65000"
                monitor = Monitor(agent).tick()
                assert monitor["status"] == "EXECUTED", monitor
            after = client.get("/api/v1/dashboard").json()
            assert after["counts"]["executions"] == (
                0 if scenario == "HOLD" else 2 if scenario in ("SL", "TP") else 1
            )
            assert agent.broker.reconcile(agent.identity)["ok"]
            prior = agent.broker.inspect(agent.identity)
            for action in ("pause", "stop"):
                assert (
                    client.post(
                        "/api/v1/agent/" + action, json={}, headers=headers
                    ).status_code
                    == 200
                )
            assert agent.broker.inspect(agent.identity) == prior
            generation = agent.controls.read()["generation"]
            assert agent.startup()["ok"]
            assert agent.controls.read()["state"]["status"] == "STOPPED"
            assert agent.controls.read()["generation"] > generation
            assert agent.broker.inspect(agent.identity) == prior
            calls = len(env.requests)
            for _ in range(3):
                assert client.get("/api/v1/dashboard").status_code == 200
            assert len(env.requests) == calls
            rows = persisted_tables(agent)
            # Security sessions are memory-only, never export cookies or credentials.
            evidence.update(
                initial=initial,
                result=result,
                after_cycle=first,
                monitor=monitor,
                after_monitor=after,
                recovered=client.get("/api/v1/dashboard").json(),
                portfolio=prior,
                tables=rows,
                requests=env.requests,
            )
    finally:
        agent.close()
    export(scenario, evidence)


@pytest.mark.parametrize("scenario", ["SELL", "REJECTION"])
def test_multiday_decision_reconstruction(scenario):
    from tests.agent_fixtures import assembly as controlled

    env = controlled()
    agent = env.agent
    evidence = {
        "provenance": "CONTROLLED/SYNTHETIC_TEST",
        "scenario": scenario,
        "forecast": "Existing synthetic Forecast, not an authentic LSTM prediction",
        "llm": "Existing controlled grounded tool fixture, no Qwen inference",
        "database": str(agent.broker.engine.url.database),
    }
    try:
        if scenario == "SELL":
            opening = agent.cycle()
            assert opening["status"] == "EXECUTED"
            evidence["opening"] = opening
            env.clock.advance(86400)
            env.llm.action = "SELL"
            result = agent.cycle()
            assert result["status"] == "EXECUTED"
            assert agent.broker.inspect(env.identity)["position_id"] is None
        else:
            original = env.market.rules

            def minimum():
                rules = original()
                return type(rules).model_validate(
                    rules.model_dump() | {"min_notional": "60000"}
                )

            env.market.rules = minimum
            before = agent.broker.inspect(env.identity)
            result = agent.cycle()
            assert result["status"] == "REJECTED"
            assert result["reason"] == "MINIMUM_ORDER_NOT_MET"
            after = agent.broker.inspect(env.identity)["portfolio"]
            # A rejected cycle may still persist a legitimate market valuation.
            # Conservation concerns money, quantity and entry cost, not timestamps.
            for field in ("cash", "quantity_btc", "average_entry_price", "equity"):
                assert after[field] == before["portfolio"][field]
            evidence["before_rejection"] = before
        assert agent.broker.reconcile(env.identity)["ok"]
        evidence.update(
            result=result,
            portfolio=agent.broker.inspect(env.identity),
            tables=persisted_tables(agent),
        )
    finally:
        env.boundary.close()
    export(scenario, evidence)
