"""Actual controlled corrections and process evidence; no network/model calls."""

import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "backend/tests")]
    from agent_fixtures import assembly
    from app.agent.monitor import Monitor
    from app.core.config import Settings
    from app.core.security_config import SecuritySettings
    from app.db.agent import AgentEvidence
    from app.db.models import RunRow
    from app.db.session import transaction
    from app.main import create_app
    from app.market.errors import Failure, MarketError
    from fastapi.testclient import TestClient
    from sqlalchemy import select

    def capture(f):
        with transaction(f.agent.broker.engine) as session:
            events = [
                {
                    "code": e.code,
                    "generation": e.generation,
                    "run_id": str(e.run_id),
                    "payload": e.payload,
                }
                for e in session.scalars(
                    select(AgentEvidence).order_by(
                        AgentEvidence.at, AgentEvidence.evidence_id
                    )
                )
            ]
            runs = [
                {"run_id": str(r.run_id), "status": r.status.value}
                for r in session.scalars(select(RunRow))
            ]
        return {
            "control": f.agent.controls.read(),
            "events": events,
            "runs": runs,
            "financial_state": f.agent.broker.inspect(f.identity),
        }

    results = {}
    for stage in ("quote", "rules"):
        for name, error in (
            ("418", MarketError(Failure.BANNED)),
            ("429", MarketError(Failure.RATE_LIMIT, retry_after=120)),
        ):
            f = assembly()
            try:
                f.agent.cycle()

                def blocked(failure=error):
                    raise failure

                setattr(f.market, stage, blocked)
                results[stage + "_" + name] = {
                    "result": Monitor(f.agent).tick(),
                    **capture(f),
                }
            finally:
                f.boundary.close()
    f = assembly()
    try:

        def late():
            f.agent.controls.change("STOPPED")
            f.agent.controls.change("RUNNING")
            raise OSError("controlled old-generation dependency failure")

        f.llm.hook = late
        results["late_error_after_restart"] = {"result": f.agent.cycle(), **capture(f)}
    finally:
        f.boundary.close()
    f = assembly(scenario="SENSITIVITY")
    try:
        admin = "Synthetic_Admin_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
        key = "Synthetic_Gateway_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
        app = create_app(
            Settings(),
            security=SecuritySettings(
                auth_enabled=True, admin_auth_secret=admin, llm_gateway_api_key=key
            ),
            controlled_agent=f.agent,
        )
        with TestClient(app, base_url="http://localhost:8000") as client:
            client.post(
                "/api/v1/auth/login",
                json={"secret": admin},
                headers={"origin": "http://localhost:8000"},
            )
            f.agent.controls.change("RUNNING")
            buy = f.agent.cycle()
            f.clock.advance(60)
            f.market.price = "65000"
            protection = Monitor(f.agent).tick()
            history = client.get("/api/v1/orders")
            results["authenticated_buy_take_profit"] = {
                "buy": buy,
                "protection": protection,
                "http_status": history.status_code,
                "history": history.json(),
                **capture(f),
            }
    finally:
        f.boundary.close()
    env = os.environ | {
        "PYTHONPATH": os.pathsep.join(sys.path[:2]),
        "TEMP": str(ROOT / ".cache"),
        "TMP": str(ROOT / ".cache"),
    }
    worker = ROOT / "backend/tests/agent_revision_process.py"
    processes = {}
    for scenario in ("banned", "rate", "history"):
        command_a = [sys.executable, str(worker), "create", scenario]
        a = subprocess.run(
            command_a, env=env, text=True, capture_output=True, check=True, timeout=30
        )
        first = json.loads(a.stdout)
        command_b = [sys.executable, str(worker), "restore", first["simulation_id"]]
        b = subprocess.run(
            command_b, env=env, text=True, capture_output=True, check=True, timeout=30
        )
        processes[scenario] = {
            "commands": [command_a, command_b],
            "exit_codes": [a.returncode, b.returncode],
            "before": first,
            "after": json.loads(b.stdout),
        }
    path = ROOT / "docs/evidence/agent-015a.1-corrections.json"
    with path.open("x", encoding="utf-8") as stream:
        json.dump(
            {
                "stage": "015.A.1",
                "recorded_at": datetime.now(UTC).isoformat(),
                "provenance": "CONTROLLED_REAL_CODE_AND_OWNED_PROCESS_TESTS",
                "real_inference": False,
                "real_market_queries": False,
                "corrections": results,
                "processes": processes,
            },
            stream,
            indent=2,
        )
    print(
        json.dumps(
            {"correction_cases": len(results), "two_process_cases": len(processes)}
        )
    )


if __name__ == "__main__":
    main()
