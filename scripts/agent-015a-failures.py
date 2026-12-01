"""Nine controlled academic cases; no real models/market or financial HTTP inputs."""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "backend/tests")]
from agent_fixtures import assembly
from app.db.agent import AgentEvidence
from app.db.session import transaction
from app.llm.errors import Failure, LLMError
from sqlalchemy import select


def simulate(case):
    f = assembly()
    try:
        if case == "CP-01":
            f.market.fail = True
        elif case == "CP-02":
            original = f.market.acquire

            def stale():
                data = original()
                data.candles = data.candles[:-1]
                return data

            f.market.acquire = stale
        elif case in ("CP-03", "CP-04"):

            def unavailable(context):
                raise LLMError(Failure.UNAVAILABLE if case == "CP-03" else Failure.JSON)

            f.llm.propose = unavailable
        elif case == "CP-06":
            original = f.market.rules

            def minimum():
                rule = original()
                return type(rule).model_validate(
                    rule.model_dump() | {"min_notional": "60000"}
                )

            f.market.rules = minimum
        elif case == "CP-07":
            first = f.agent.cycle()
            if first["status"] != "EXECUTED":
                raise RuntimeError("Setup failed")
        result = f.agent.cycle()
        with transaction(f.agent.broker.engine) as session:
            events = [
                row.code
                for row in session.scalars(
                    select(AgentEvidence).order_by(
                        AgentEvidence.at, AgentEvidence.evidence_id
                    )
                )
            ]
        return {
            "result": result,
            "events": events,
            "control": f.agent.controls.read(),
            "portfolio": f.agent.broker.inspect(f.identity),
        }
    finally:
        f.boundary.close()


def main():
    result = {
        case: simulate(case)
        for case in ("CP-01", "CP-02", "CP-03", "CP-04", "CP-06", "CP-07")
    }
    from app.core.config import Settings
    from app.core.security_config import SecuritySettings
    from app.main import create_app
    from fastapi.testclient import TestClient

    admin = "Synthetic_Admin_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
    key = "Synthetic_Gateway_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
    f = assembly()
    app = create_app(
        Settings(),
        security=SecuritySettings(
            auth_enabled=True, admin_auth_secret=admin, llm_gateway_api_key=key
        ),
        controlled_agent=f.agent,
    )
    try:
        with TestClient(app, base_url="http://localhost:8000") as client:
            rejected = client.post(
                "/api/v1/llm/propose", json={}, headers={"x-api-key": "incorrect"}
            )
            result["CP-05"] = {
                "http_status": rejected.status_code,
                "message": rejected.json(),
                "events": list(app.state.security.events),
                "llm_calls": f.llm.calls,
            }
            origin = {"origin": "http://localhost:8000"}
            login = client.post(
                "/api/v1/auth/login", json={"secret": admin}, headers=origin
            )
            headers = {**origin, "x-csrf-token": login.json()["csrf_token"]}
            client.post("/api/v1/agent/start", json={}, headers=headers)
            stopped = client.post("/api/v1/agent/stop", json={}, headers=headers)
            result["CP-09"] = {
                "http_status": stopped.status_code,
                "control": stopped.json(),
                "late_cycle": f.agent.cycle(),
                "portfolio": f.agent.broker.inspect(f.identity),
            }
    finally:
        f.boundary.close()
    recovery = json.loads((ROOT / "docs/evidence/agent-015a-recovery.json").read_text())
    result["CP-08"] = {
        "source": "agent-015a-recovery.json",
        "actual_process_cases": {
            key: {
                "exit_codes": value["exit_codes"],
                "recovery": value["result"]["recovery"],
                "status": value["result"]["control"]["state"]["status"],
            }
            for key, value in recovery["data"].items()
        },
    }
    destination = ROOT / "docs/evidence/agent-015a-failure-cases.json"
    if destination.exists():
        raise RuntimeError("Do not overwrite evidence")
    destination.write_text(
        json.dumps(
            {
                "stage": "015.A",
                "recorded_at": datetime.now(UTC).isoformat(),
                "provenance": "CONTROLLED_FIXTURES_AND_REAL_OWNED_TEST_PROCESSES",
                "real_inference": False,
                "cp06_note": "60000 USDT synthetic minimum exceeds 50000 available; real risk/broker reject MINIMUM_ORDER_NOT_MET without resetting cash or pausing.",
                "cases": result,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
