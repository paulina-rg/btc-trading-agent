"""Reproducible synthetic evidence; no model or network calls."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from threading import Event

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "backend/tests")]
from agent_fixtures import assembly
from app.agent.monitor import Monitor
from app.agent.scheduler import Scheduler
from app.db.agent import AgentEvidence
from app.db.financial import BrokerDaily, BrokerReceipt
from app.db.session import transaction
from sqlalchemy import select


def save(name, value):
    path = ROOT / "docs/evidence" / ("agent-015a-" + name + ".json")
    if path.exists():
        raise RuntimeError("Do not overwrite previous evidence")
    path.write_text(
        json.dumps(
            {
                "stage": "015.A",
                "recorded_at": datetime.now(UTC).isoformat(),
                "provenance": "SYNTHETIC_CONTROLLED_CODE_INTEGRATION",
                "real_inference": False,
                "real_market_requests": False,
                "data": value,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def cycle():
    fixture = assembly()
    try:
        result = fixture.agent.cycle()
        with transaction(fixture.agent.broker.engine) as session:
            evidence = [
                {
                    "run_id": str(row.run_id),
                    "code": row.code,
                    "generation": row.generation,
                    "payload": row.payload,
                }
                for row in session.scalars(
                    select(AgentEvidence).order_by(
                        AgentEvidence.at, AgentEvidence.evidence_id
                    )
                )
            ]
            receipts = [
                {
                    "request_id": str(row.request_id),
                    "result": row.result,
                    "authorization": row.authorization,
                }
                for row in session.scalars(select(BrokerReceipt))
            ]
            daily = [row.evidence for row in session.scalars(select(BrokerDaily))]
        save(
            "cycle",
            {
                "buy": result,
                "events": evidence,
                "receipts": receipts,
                "daily": daily,
                "portfolio": fixture.agent.broker.inspect(fixture.identity),
            },
        )
    finally:
        fixture.boundary.close()


def protection():
    results = {}
    for price in ("57500", "65000", "50000"):
        fixture = assembly()
        try:
            fixture.agent.cycle()
            fixture.market.price = price
            results[price] = {
                "monitor": Monitor(fixture.agent).tick(),
                "portfolio": fixture.agent.broker.inspect(fixture.identity),
            }
        finally:
            fixture.boundary.close()
    save("protection", results)


def scheduler():
    results = {}
    for minute in (4, 5, 6):
        fixture = assembly()
        try:
            fixture.clock.at = fixture.clock.at.replace(hour=0, minute=minute)
            timer = Scheduler(fixture.agent)
            results[str(minute)] = [timer.tick(), timer.tick()]
        finally:
            fixture.boundary.close()
    save("scheduler", results)


def controls():
    fixture = assembly()
    entered, release = Event(), Event()

    def block():
        entered.set()
        if not release.wait(5):
            raise RuntimeError("Synchronization failure")

    fixture.llm.hook = block
    try:
        with ThreadPoolExecutor() as pool:
            future = pool.submit(fixture.agent.cycle)
            if not entered.wait(5):
                raise RuntimeError("Synchronization failure")
            stopped = fixture.agent.controls.change("STOPPED")
            started = fixture.agent.controls.change("RUNNING")
            active = fixture.agent.guard.locked()
            release.set()
            late = future.result(5)
        save(
            "controls",
            {
                "stop": stopped,
                "restart": started,
                "guard_while_pending": active,
                "late_result": late,
                "portfolio": fixture.agent.broker.inspect(fixture.identity),
            },
        )
    finally:
        release.set()
        fixture.boundary.close()


def recovery():
    results = {}
    worker = ROOT / "backend/tests/agent_process_worker.py"
    environment = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(sys.path[:2]),
        "TEMP": str(ROOT / ".cache"),
        "TMP": str(ROOT / ".cache"),
    }
    for scenario in ("committed", "uncommitted", "locked", "inconsistent"):
        commands = [[sys.executable, str(worker), "create", scenario]]
        a = subprocess.run(
            commands[0],
            env=environment,
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        identity = json.loads(a.stdout)["simulation_id"]
        commands.append([sys.executable, str(worker), "restore", identity])
        b = subprocess.run(
            commands[1],
            env=environment,
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        results[scenario] = {
            "commands": commands,
            "exit_codes": [a.returncode, b.returncode],
            "result": json.loads(b.stdout),
            "kind": "TWO_REAL_PYTHON_PROCESSES_SYNTHETIC_FINANCES",
        }
    save("recovery", results)


if __name__ == "__main__":
    cycle()
    protection()
    scheduler()
    controls()
    recovery()
