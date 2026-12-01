"""One explicitly authorized real Paper check, then authenticated STOP and exit.

Requires an unchanged successful offline verification. No dependency installation,
model download, exchange credentials, private endpoint or real order is supported.
"""

import hashlib
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def launch_logged(command, log_path, environment, *, on_started=None, timeout=60):
    """Wait for the launcher, not EOF held by its long-lived Windows child."""
    with log_path.open("x", encoding="utf-8") as output:
        process = subprocess.Popen(
            command,
            cwd=ROOT,
            stdout=output,
            stderr=subprocess.STDOUT,
            text=True,
            env=environment,
        )
        if on_started is not None:
            on_started(process)
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.terminate()  # Only the Popen child created by this function.
            process.wait(timeout=10)
            raise
    return process


def main():
    import httpx
    import uvicorn
    from app.agent.live.activation import storage_guard
    from app.agent.live.processes import owned_record
    from app.llm.resources import available_physical_bytes

    storage_guard()
    reports = sorted((ROOT / "docs/evidence").glob("agent-015b.1-verification-*.json"))
    if not reports:
        raise RuntimeError("OFFLINE_VERIFICATION_REQUIRED")
    verified = json.loads(reports[-1].read_text())
    if not verified.get("verified") or not verified.get("source_sha256"):
        raise RuntimeError("OFFLINE_VERIFICATION_REQUIRED")
    for name, digest in verified["source_sha256"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError("SOURCE_CHANGED_AFTER_OFFLINE_VERIFICATION")
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    output = ROOT / "docs/evidence" / f"agent-015b.1-real-check-{stamp}.json"
    report = {
        "stage": "015.B.1",
        "started_at": datetime.now(UTC).isoformat(),
        "offline_verification": reports[-1].name,
        "cycle": {"status": "NOT_EXECUTED"},
        "phases": {},
        "gateway": "Internal invocation of the same ProposalGate and LLMService; no HTTP gateway request claimed",
        "ollama_started_by_this_check": False,
    }
    app = runtime = server = server_thread = client = None
    own_ollama = False
    own_record = None
    launcher_pid = None
    launcher_started = None
    prior = {
        name: os.environ.get(name)
        for name in ("AUTH_ENABLED", "ADMIN_AUTH_SECRET", "LLM_GATEWAY_API_KEY")
    }
    admin, gateway = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    headers = None

    def launch(application):
        nonlocal server, server_thread, client
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 8000))
        server = uvicorn.Server(
            uvicorn.Config(
                application,
                host="127.0.0.1",
                port=8000,
                workers=1,
                reload=False,
                proxy_headers=False,
                access_log=False,
                log_level="warning",
            )
        )
        server_thread = threading.Thread(target=server.run, name="015b-owned-backend")
        server_thread.start()
        deadline = time.monotonic() + 20
        while not server.started:
            if not server_thread.is_alive() or time.monotonic() > deadline:
                raise RuntimeError("BACKEND_START_FAILED")
            time.sleep(0.05)
        client = httpx.Client(
            base_url="http://127.0.0.1:8000", trust_env=False, timeout=10
        )
        response = client.post(
            "/api/v1/auth/login",
            json={"secret": admin},
            headers={"origin": "http://127.0.0.1:5173"},
        )
        response.raise_for_status()
        return {
            "origin": "http://127.0.0.1:5173",
            "x-csrf-token": response.json()["csrf_token"],
        }

    def stop_server():
        nonlocal client
        if client is not None:
            client.close()
            client = None
        if server is not None:
            server.should_exit = True
        if server_thread is not None:
            server_thread.join(30)
            if server_thread.is_alive():
                raise RuntimeError("OWN_BACKEND_STILL_ACTIVE")

    def control(action):
        response = client.post("/api/v1/agent/" + action, json={}, headers=headers)
        response.raise_for_status()
        return response.json()

    try:
        os.environ.update(
            AUTH_ENABLED="true", ADMIN_AUTH_SECRET=admin, LLM_GATEWAY_API_KEY=gateway
        )
        from app.agent.live.assembly import create_live_app
        from app.db.agent import AgentEvidence
        from app.db.models import RunRow
        from app.db.repositories import RunRepository
        from app.db.session import transaction
        from sqlalchemy import select

        report["resources_initial"] = {
            "C_free_bytes": storage_guard(),
            "ram_available_bytes": available_physical_bytes(),
        }
        app = create_live_app()
        runtime = app.state.agent
        runtime.startup()
        report["phases"]["D"] = runtime.market_preflight()
        # Start only the approved existing installation, after market preflight.
        # Its script rejects preexisting socket/process records and sets CPU/cloud
        # policy only for its own process. No pulling/downloading is performed.
        process_record = Path("D:/AI-Dev/ollama/logs/btc-agent-process.json")
        if process_record.exists():
            raise RuntimeError("PREEXISTING_OLLAMA_PROCESS_RECORD_REQUIRES_REVIEW")
        launcher_started = datetime.now(UTC)

        def remember_launcher(process):
            nonlocal launcher_pid
            launcher_pid = process.pid

        launcher_log = ROOT / ".cache" / f"agent-015b.1-launcher-{stamp}.log"
        report["launcher_log_local_only"] = str(launcher_log.relative_to(ROOT))
        try:
            started = launch_logged(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-File",
                    str(ROOT / "scripts/start-ollama.ps1"),
                ],
                launcher_log,
                {
                    key: value
                    for key, value in os.environ.items()
                    if key
                    not in ("ADMIN_AUTH_SECRET", "LLM_GATEWAY_API_KEY", "AUTH_ENABLED")
                },
                on_started=remember_launcher,
            )
        finally:
            if process_record.exists() and launcher_pid is not None:
                candidate = json.loads(process_record.read_text(encoding="utf-8-sig"))
                own_ollama = owned_record(candidate, launcher_pid, launcher_started)
                own_record = candidate if own_ollama else None
        report["ollama_started_by_this_check"] = own_ollama
        if started.returncode:
            raise RuntimeError("APPROVED_OLLAMA_START_FAILED")
        if not own_ollama:
            raise RuntimeError("OLLAMA_PROCESS_OWNERSHIP_UNVERIFIED")
        report["phases"]["E"] = runtime.model_preflight()
        headers = launch(app)
        report["phases"]["post_lifespan_preflight"] = runtime.preflight()
        with transaction(runtime.broker.engine) as session:
            previous = list(
                session.scalars(
                    select(RunRow).where(
                        RunRow.portfolio_id == runtime.identity.portfolio_id
                    )
                )
            )
        if any(
            str(row.candle_date) == report["phases"]["D"]["snapshot"]["candle_date"]
            for row in previous
        ):
            raise RuntimeError("EXISTING_CANDLE_ATTEMPT_REQUIRES_REVIEW")
        report["start"] = control("start")
        deadline = time.monotonic() + 240
        terminal = None
        while time.monotonic() < deadline:
            with transaction(runtime.broker.engine) as session:
                rows = list(
                    session.scalars(
                        select(RunRow)
                        .where(RunRow.portfolio_id == runtime.identity.portfolio_id)
                        .order_by(RunRow.started_at.desc())
                    )
                )
                if rows and rows[0].status != "IN_PROGRESS":
                    terminal = (
                        RunRepository(session)
                        .get(rows[0].run_id)
                        .model_dump(mode="json")
                    )
            if terminal is not None:
                break
            if runtime.controls.read()["state"]["status"] != "RUNNING":
                break
            time.sleep(0.2)
        report["cycle"] = terminal or {
            "status": "NOT_COMPLETED",
            "reason": "No eligible completed cycle before bounded deadline",
        }
        if terminal is not None and terminal["status"] == "COMPLETED":
            observed_after = datetime.now(UTC)
            monitor_deadline = time.monotonic() + 65
            while time.monotonic() < monitor_deadline:
                with transaction(runtime.broker.engine) as session:
                    tick = session.scalars(
                        select(AgentEvidence).where(
                            AgentEvidence.portfolio_id == runtime.identity.portfolio_id,
                            AgentEvidence.at >= observed_after,
                            AgentEvidence.code.in_(
                                ("MONITOR_OBSERVED", "MONITOR_NO_POSITION")
                            ),
                        )
                    ).first()
                    if tick is not None:
                        report["monitor"] = {
                            "code": tick.code,
                            "at": tick.at.isoformat(),
                            "payload": tick.payload,
                        }
                        break
                if runtime.controls.read()["state"]["status"] != "RUNNING":
                    break
                time.sleep(0.2)
        report["pause"] = control("pause")
        report["stop"] = control("stop")
        report["financial_before_restart"] = runtime.broker.inspect(runtime.identity)
        report["control_before_restart"] = runtime.controls.read()
        # Read-only monitor evidence is observed for one nominal interval only
        # when the actual cycle completed. No artificial position is introduced.
        with transaction(runtime.broker.engine) as session:
            report["events"] = [
                {
                    "id": str(row.evidence_id),
                    "code": row.code,
                    "at": row.at.isoformat(),
                    "generation": row.generation,
                    "run_id": None if row.run_id is None else str(row.run_id),
                    "payload": row.payload,
                }
                for row in session.scalars(
                    select(AgentEvidence)
                    .where(AgentEvidence.portfolio_id == runtime.identity.portfolio_id)
                    .order_by(AgentEvidence.at)
                )
            ]
        identity = runtime.identity
        stop_server()
        app = create_live_app()
        runtime = app.state.agent
        headers = launch(app)
        report["financial_after_restart"] = runtime.broker.inspect(identity)
        report["control_after_restart"] = runtime.controls.read()
        report["recovery_kind"] = "APPLICATION_LIFESPAN_RECREATION_SAME_PROCESS"
        report["recovery_equal"] = (
            report["financial_after_restart"] == report["financial_before_restart"]
        )
        report["final_stop"] = control("stop")
        report["reconciled"] = runtime.broker.reconcile(identity)
        report["pending_contexts_usable"] = (
            0 if runtime.controls.read()["state"]["status"] == "STOPPED" else None
        )
    except Exception as error:  # noqa: BLE001 -- sanitize failure and always stop owned services
        category = getattr(error, "failure", getattr(error, "category", None))
        report["failure_category"] = getattr(category, "value", None)
        report["failure"] = (
            str(error)
            if isinstance(error, RuntimeError)
            else getattr(error, "code", type(error).__name__)
        )
    finally:
        if client is not None and headers is not None:
            try:
                report["cleanup_stop"] = control("stop")
            except Exception as error:  # noqa: BLE001 -- cleanup must preserve evidence
                report["cleanup_stop_error"] = type(error).__name__
        try:
            stop_server()
        except RuntimeError as error:
            report["backend_cleanup_error"] = str(error)
        if runtime is not None and runtime.boundary._active:
            runtime.shutdown()
            report["final_control"] = runtime.controls.read()
            report["final_financial"] = runtime.broker.inspect(runtime.identity)
            with transaction(runtime.broker.engine) as session:
                report["events"] = [
                    {
                        "code": row.code,
                        "at": row.at.isoformat(),
                        "generation": row.generation,
                        "payload": row.payload,
                    }
                    for row in session.scalars(
                        select(AgentEvidence)
                        .where(
                            AgentEvidence.portfolio_id == runtime.identity.portfolio_id
                        )
                        .order_by(AgentEvidence.at)
                    )
                ]
            from dataclasses import asdict

            report["market_requests"] = json.loads(
                json.dumps(
                    [asdict(item) for item in runtime.client.metadata], default=str
                )
            )
            runtime.close()
        if own_ollama:
            current = (
                json.loads(process_record.read_text(encoding="utf-8-sig"))
                if process_record.exists()
                else None
            )
            if current != own_record or not owned_record(
                current, launcher_pid, launcher_started
            ):
                report["cleanup_error"] = "OLLAMA_OWNERSHIP_CHANGED_REFUSING_STOP"
            else:
                stopped = subprocess.run(
                    [
                        "powershell.exe",
                        "-NoProfile",
                        "-File",
                        str(ROOT / "scripts/stop-ollama.ps1"),
                    ],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                report["owned_ollama_stopped"] = stopped.returncode == 0
        for name, value in prior.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        report["finished_at"] = datetime.now(UTC).isoformat()
        report["resources_final"] = {
            "C_free_bytes": shutil.disk_usage("C:/").free,
            "ram_available_bytes": available_physical_bytes(),
        }
        with output.open("x", encoding="utf-8") as destination:
            json.dump(report, destination, indent=2)
            destination.write("\n")
        print(output)
    return 1 if report.get("failure") or report.get("cleanup_error") else 0


if __name__ == "__main__":
    raise SystemExit(main())
