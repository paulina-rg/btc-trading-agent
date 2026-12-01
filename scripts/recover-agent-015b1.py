"""Separate process recovery of the same wallet; never starts a new cycle."""

import json
import os
import secrets
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def main():
    from fastapi.testclient import TestClient

    prior = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    secret = secrets.token_urlsafe(32)
    os.environ.update(
        AUTH_ENABLED="true",
        ADMIN_AUTH_SECRET=secret,
        LLM_GATEWAY_API_KEY=secrets.token_urlsafe(32),
    )
    from app.agent.live.assembly import create_live_app

    app = create_live_app()
    runtime = app.state.agent
    report = {
        "kind": "FULL_PYTHON_PROCESS_RECOVERY",
        "pid": os.getpid(),
        "prior_evidence": Path(sys.argv[1]).name,
        "new_cycle_started": False,
    }
    try:
        with TestClient(app, base_url="http://127.0.0.1:8000") as client:
            response = client.post(
                "/api/v1/auth/login",
                json={"secret": secret},
                headers={"origin": "http://127.0.0.1:5173"},
            )
            response.raise_for_status()
            headers = {
                "origin": "http://127.0.0.1:5173",
                "x-csrf-token": response.json()["csrf_token"],
            }
            response = client.get("/api/v1/agent/status", headers=headers)
            response.raise_for_status()
            report["status"] = response.json()
            report["financial"] = runtime.broker.inspect(runtime.identity)
            previous = prior.get(
                "final_financial", prior.get("financial_after_restart")
            )
            report["same_financial_state"] = report["financial"] == previous
            report["reconciliation"] = runtime.broker.reconcile(runtime.identity)
            response = client.post("/api/v1/agent/stop", json={}, headers=headers)
            response.raise_for_status()
            report["stop"] = response.json()
            report["verified"] = (
                report["same_financial_state"]
                and report["reconciliation"]["ok"]
                and report["status"]["state"]["status"] == "STOPPED"
                and not runtime.ready
            )
    finally:
        if runtime.boundary._active:
            runtime.shutdown()
            runtime.close()
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
        path = ROOT / "docs/evidence" / f"agent-015b.1-process-recovery-{stamp}.json"
        with path.open("x", encoding="utf-8") as output:
            json.dump(report, output, indent=2)
    return 0 if report.get("verified") else 1


if __name__ == "__main__":
    raise SystemExit(main())
