"""Certify final sources, preservation and checks without repeating unchanged tests."""

import ctypes
import hashlib
import json
import shutil
import socket
import sqlite3
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    evidence = ROOT / "docs/evidence"
    source = Path(sys.argv[1]).resolve()
    verification = json.loads(source.read_text(encoding="utf8"))
    if not source.is_relative_to(evidence):
        raise RuntimeError("Verification must be a local evidence artifact")
    required = {
        "pytest-full",
        "pytest-invalid-env",
        "pytest-invalid-prefix",
        "pytest-dashboard-optimized",
        "pytest-live-optimized",
        "pytest-agent-optimized",
        "pytest-api-optimized",
        "pytest-paper-optimized",
        "pytest-risk-optimized",
        "ruff-check",
        "ruff-format",
        "pip-check",
        "alembic-upgrade",
        "alembic-check",
    }
    checks = {check["name"]: check for check in verification["checks"]}
    if required - checks.keys() or any(c["exit_code"] for c in checks.values()):
        raise RuntimeError("Incomplete or failing verification")
    drift = [
        name
        for name, value in verification["source_sha256"].items()
        if sha(ROOT / name) != value
    ]
    if any(not name.replace("\\", "/").startswith("frontend/src/") for name in drift):
        raise RuntimeError("Backend or verifier changed during checks")
    if verification.get("error") not in (None, "FINAL_INVARIANT_FAILED"):
        raise RuntimeError("Unexpected verification failure")
    if not drift and not verification.get("verified"):
        raise RuntimeError("General verification did not certify unchanged sources")
    for key in (
        "protected_bytes_unchanged",
        "frozen_diff_empty",
        "operational_database_unchanged",
    ):
        if not verification.get(key):
            raise RuntimeError("Preservation failed: " + key)
    for key in ("frozen_0117", "lstm_hashes", "preservation_016"):
        if not all(verification[key].values()):
            raise RuntimeError("Frozen hashes failed: " + key)
    baseline = json.loads(
        (evidence / "dashboard-016.1-baseline.json").read_text(encoding="utf8")
    )
    permitted_files = {
        "docs/dashboard.md",
        "docs/architecture.md",
        "docs/decisions.md",
        "docs/development-status.md",
        "docs/traceability.md",
        "docs/api-contracts.md",
        "docs/security.md",
        "frontend/src/features/system/controlState.ts",
        "frontend/src/features/system/AgentControls.tsx",
        "frontend/src/features/auth/session.ts",
        "frontend/src/app/AppShell.tsx",
        "frontend/src/hooks/useDashboard.ts",
        "frontend/src/features/dashboard/Overview.tsx",
        "frontend/src/App.css",
        "frontend/tests/dashboard.test.mjs",
    }
    frozen = {
        name: sha(ROOT / name) == value
        for name, value in baseline["sha256"].items()
        if name not in permitted_files
    }
    for name in ("frontend/package.json", "frontend/package-lock.json"):
        frozen[name] = sha(ROOT / name) == baseline["sha256"][name]
    if not all(frozen.values()):
        raise RuntimeError("Unexpected change outside authorized source files")
    frontend_checks = [
        c for c in verification["checks"] if c["name"].startswith("frontend-")
    ]
    if len(frontend_checks) != 4 or drift:
        raise RuntimeError("Final frontend sources must equal verified sources")
    browser = json.loads(
        (evidence / "dashboard-016.1-browser.json").read_text(encoding="utf8")
    )
    if not browser["verified"] or not browser["services_stopped"]:
        raise RuntimeError("Browser verification incomplete")
    database = ROOT / "data/runtime/agent.sqlite3"
    if sha(database) != baseline["wallet_sha256"]:
        raise RuntimeError("Operational wallet changed")
    with sqlite3.connect(
        database.resolve().as_uri() + "?mode=ro", uri=True
    ) as connection:
        wallet = {
            "sha256": sha(database),
            "read_only": True,
            "state": connection.execute("select status from agent_state").fetchone()[0],
            "portfolio": connection.execute(
                "select cash,quantity_btc from portfolios"
            ).fetchall(),
            "counts": {
                table: connection.execute("select count(*) from " + table).fetchone()[0]
                for table in (
                    "predictions",
                    "decisions",
                    "agent_runs",
                    "broker_receipts",
                    "paper_orders",
                )
            },
            "integrity_check": connection.execute("pragma integrity_check").fetchall(),
            "foreign_key_check": connection.execute(
                "pragma foreign_key_check"
            ).fetchall(),
        }
    if (
        wallet["state"] != "STOPPED"
        or wallet["portfolio"] != [("50000", "0")]
        or wallet["counts"]
        != {
            "predictions": 1,
            "decisions": 1,
            "agent_runs": 1,
            "broker_receipts": 1,
            "paper_orders": 0,
        }
        or wallet["integrity_check"] != [("ok",)]
        or wallet["foreign_key_check"]
    ):
        raise RuntimeError("Operational wallet read-only state differs from baseline")
    ports = {}
    for port in (8000, 5173, 9224):
        with socket.socket() as listener:
            try:
                listener.bind(("127.0.0.1", port))
                ports[str(port)] = "available"
            except OSError:
                ports[str(port)] = "occupied"
    if any(value != "available" for value in ports.values()):
        raise RuntimeError("Test service port remains occupied")
    memory = type(
        "Memory",
        (ctypes.Structure,),
        {
            "_fields_": [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)]
            + [
                (key, ctypes.c_ulonglong)
                for key in (
                    "total",
                    "available",
                    "page",
                    "availpage",
                    "virtual",
                    "availvirtual",
                    "extended",
                )
            ]
        },
    )()
    memory.length = ctypes.sizeof(memory)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
    report = {
        "stage": "016.1",
        "verified": True,
        "at": datetime.now(UTC).isoformat(),
        "verification_artifact": source.name,
        "backend_sources_unchanged_during_all_checks": True,
        "frontend_changes_after_general_checks": drift,
        "source_invariant_note": (
            "Frontend-only drift reviewed and final frontend checks repeated. "
            "Backend and verifier bytes remained identical; no failing tests waived."
            if drift
            else "All source bytes remained identical during general checks."
        ),
        "backend_checks": verification["checks"],
        "frontend_final": frontend_checks,
        "preserved_baseline_files": frozen,
        "wallet_final": wallet,
        "resources_final": {
            "C_free_bytes": shutil.disk_usage("C:/").free,
            "D_free_bytes": shutil.disk_usage("D:/").free,
            "ram_available_bytes": memory.available,
            "ram_total_bytes": memory.total,
        },
        "service_ports": ports,
        "browser_verified": True,
        "source_sha256_final": {
            name: sha(ROOT / name) for name in verification["source_sha256"]
        },
        "git_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "git_branch": subprocess.check_output(
            ["git", "branch", "--show-current"], cwd=ROOT, text=True
        ).strip(),
    }
    if report["resources_final"]["C_free_bytes"] < 4294967296:
        raise RuntimeError("C_STORAGE_BELOW_MINIMUM")
    if report["git_head"] != baseline["head"] or report["git_branch"] != "main":
        raise RuntimeError("Git revision or branch changed")
    report["staged_files"] = subprocess.check_output(
        ["git", "diff", "--cached", "--name-only"], cwd=ROOT, text=True
    ).splitlines()
    if report["staged_files"]:
        raise RuntimeError("Unexpected staged files")
    report["browser_runner_sha256"] = sha(ROOT / "scripts/dashboard-016.1-browser.mjs")
    report["zip_016_sha256"] = sha(ROOT.parent / "btc-trading-agent-review-016.zip")
    if (
        report["zip_016_sha256"]
        != "69c738782eb6ed1cc0c2c26195a0a798672bf7c73ff1bf7a514bd98ccc4f74cb"
    ):
        raise RuntimeError("Historical ZIP changed")
    (evidence / "dashboard-016.1-final.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    print(
        json.dumps(
            {
                "verified": True,
                "backend_checks": len(checks),
                "frontend_checks": len(frontend_checks),
                "wallet_unchanged": True,
            }
        )
    )


if __name__ == "__main__":
    main()
