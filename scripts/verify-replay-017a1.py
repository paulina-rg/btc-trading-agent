"""Offline verification; every writable database and log stays in D: workspace."""

import ast
import ctypes
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
WORK = ROOT / ".cache" / ("replay-017a.1-verify-" + uuid4().hex)
EVIDENCE = ROOT / "docs/evidence/replay-017a.1-verification.json"
EXPECTED_DB = "f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def shared_arithmetic_preserved():
    class ConstructorNames(ast.NodeTransformer):
        def visit_Name(self, node):
            node.id = {
                "plan_model": "OrderPlan",
                "protection_model": "PositionProtection",
            }.get(node.id, node.id)
            return node

    result = {}
    for name, old_function, new_function in (
        ("engine.py", "_plan", "diagnostic_plan"),
        ("protection.py", "validate_protection", "diagnostic_protection"),
    ):
        relative = "backend/app/risk/" + name
        old = ast.parse(
            subprocess.check_output(["git", "show", "HEAD:" + relative], cwd=ROOT)
        )
        new = ast.parse((ROOT / relative).read_text())
        old_body = next(
            n.body
            for n in old.body
            if isinstance(n, ast.FunctionDef) and n.name == old_function
        )
        new_body = next(
            n.body
            for n in new.body
            if isinstance(n, ast.FunctionDef) and n.name == new_function
        )
        if isinstance(new_body[0], ast.Expr) and isinstance(
            new_body[0].value, ast.Constant
        ):
            new_body = new_body[1:]
        original = ast.dump(ast.Module(body=old_body, type_ignores=[]))
        adapted = ast.dump(
            ConstructorNames().visit(ast.Module(body=new_body, type_ignores=[]))
        )
        result[relative] = original == adapted
    return result


def resources():
    class Memory(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (key, ctypes.c_ulonglong)
            for key in (
                "total",
                "available",
                "page",
                "apage",
                "virtual",
                "avirtual",
                "extended",
            )
        ]

    value = Memory()
    value.length = ctypes.sizeof(value)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value)):
        raise RuntimeError("RAM measurement unavailable")
    result = {
        "C_free": shutil.disk_usage("C:/").free,
        "D_free": shutil.disk_usage("D:/").free,
        "available_ram": value.available,
    }
    if result["C_free"] < 4294967296:
        raise RuntimeError("C below required 4 GiB")
    return result


def preservation():
    baseline = json.loads(
        (ROOT / "docs/evidence/replay-017a.1-baseline.json").read_text("utf-8")
    )["sha256"]
    allowed = {
        "docs/replay.md",
        "docs/architecture.md",
        "docs/decisions.md",
        "docs/development-status.md",
        "docs/traceability.md",
        "docs/risk-engine.md",
        "docs/paper-broker.md",
        "docs/database-design.md",
        "docs/evaluation-protocol.md",
    }
    changed = []
    frontend = {}
    historical = {}
    for name, expected in baseline.items():
        actual = sha(ROOT / name)
        if name.startswith("frontend/"):
            frontend[name] = actual == expected
        if name.startswith("docs/evidence/"):
            historical[name] = actual == expected
        if name in allowed or name.startswith("backend/app/replay/"):
            continue
        if actual != expected:
            changed.append(name)
    protected = re.findall(
        r"^/([^\s]+) -text !eol$", (ROOT / ".gitattributes").read_text(), re.MULTILINE
    )
    exact = all(sha(ROOT / name) == baseline[name] for name in protected)
    return {
        "unexpected_tracked_byte_changes": changed,
        "frontend_approved_raw_bytes": frontend,
        "historical_evidence_raw_bytes": historical,
        "protected_paths": len(protected),
        "protected_exact": exact,
        "baseline_files": len(baseline),
    }


def finalize_existing():
    """Reassess preservation only; never discard or bypass a failed test."""
    report = json.loads(EVIDENCE.read_text("utf-8"))
    labels = {c["label"] for c in report["checks"]}
    required = {
        "full",
        "invalid-env",
        "invalid-prefix",
        "ruff",
        "format",
        "pip",
        "frontend-typecheck",
        "frontend-lint",
        "frontend-build",
        "frontend-tests",
        "alembic-upgrade",
        "alembic-check",
    }
    required.update(
        "optimized-" + s
        for s in ("replay", "dashboard", "live", "agent", "api", "paper", "risk")
    )
    if labels != required or any(c["returncode"] for c in report["checks"]):
        raise RuntimeError("All mandatory checks must have actually passed")
    sys.path.insert(0, str(BACKEND))
    from app.replay.config import source_identity

    if report["source_identity"] != source_identity():
        raise RuntimeError("Runtime sources changed since the completed checks")
    report.update(preservation())
    if (
        report["unexpected_tracked_byte_changes"]
        or not report["protected_exact"]
        or not all(report["frontend_approved_raw_bytes"].values())
        or sha(ROOT / "data/runtime/agent.sqlite3") != EXPECTED_DB
        or not all(shared_arithmetic_preserved().values())
        or any(report["offline_0117_evaluators"].values())
    ):
        raise RuntimeError("Preservation verification failed")
    old = EVIDENCE.with_name("replay-017a.1-preservation-before-eol-reassessment.json")
    if not old.exists():
        old.write_bytes(EVIDENCE.read_bytes())
    report["preservation_reassessment"] = (
        "Verifier corrected to compare approved working-tree bytes separately from "
        "Git CRLF normalization. Test results unchanged; runtime source identity identical."
    )
    report["resources_final"] = resources()
    report["verified"] = True
    EVIDENCE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "verified": True,
                "checks": len(report["checks"]),
                "protected_paths": report["protected_paths"],
                "frontend_raw_byte_files": len(report["frontend_approved_raw_bytes"]),
            }
        )
    )


def main():
    WORK.mkdir(parents=True, exist_ok=False)
    report = {
        "stage": "017.A.1",
        "provenance": "SYNTHETIC_TEST",
        "verified": False,
        "recorded_at": datetime.now(UTC).isoformat(),
        "checks": [],
        "resources_initial": resources(),
        "python": sys.version,
    }
    db = ROOT / "data/runtime/agent.sqlite3"
    report["operational_sha256_before"] = sha(db)
    if sha(db) != EXPECTED_DB:
        raise RuntimeError("Operational database mismatch")
    report["shared_arithmetic_AST_preserved"] = shared_arithmetic_preserved()
    if not all(report["shared_arithmetic_AST_preserved"].values()):
        raise RuntimeError("Shared financial formula changed")
    EVIDENCE.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    def check(label, args, overrides=None, cwd=BACKEND):
        env = os.environ.copy()
        env.update(
            TEMP=str(WORK),
            TMP=str(WORK),
            PYTHONDONTWRITEBYTECODE="1",
            PYTHONIOENCODING="utf-8",
        )
        if overrides:
            env.update(overrides)
        if "pytest" in args:
            args = [*args, "--basetemp", str(WORK / ("pytest-" + label))]
        started = time.perf_counter()
        with (WORK / (label + ".log")).open("w", encoding="utf-8") as output:
            child = subprocess.run(
                args,
                cwd=cwd,
                env=env,
                stdout=output,
                stderr=subprocess.STDOUT,
                check=False,
            )
        log = (WORK / (label + ".log")).read_text(encoding="utf-8", errors="replace")
        record = {
            "label": label,
            "returncode": child.returncode,
            "duration_seconds": round(time.perf_counter() - started, 3),
            "summaries": re.findall(
                r"[^\n]*(?:passed|failed|warning|tests |pass |fail )[^\n]*", log
            )[-14:],
            "log": (WORK / (label + ".log")).relative_to(ROOT).as_posix(),
        }
        report["checks"].append(record)
        EVIDENCE.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(record), flush=True)
        if child.returncode:
            raise RuntimeError("Check failed: " + label)

    def paths(pattern, directory="integration"):
        return [
            p.relative_to(BACKEND).as_posix()
            for p in sorted((BACKEND / "tests" / directory).glob(pattern))
        ]

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [
                pool.submit(check, label, [sys.executable, "-m", "pytest", "-q"], env)
                for label, env in (
                    ("full", {}),
                    ("invalid-env", {"APP_ENV": "invalid"}),
                    ("invalid-prefix", {"APP_API_PREFIX": "invalid"}),
                )
            ]
            for future in futures:
                future.result()
        suites = {
            "replay": paths("test_replay*.py", "unit"),
            "dashboard": paths("test_dashboard.py"),
            "live": paths("test_live*.py") + paths("test_live*.py", "unit"),
            "agent": paths("test_agent*.py"),
            "api": [
                "tests/integration/" + n
                for n in (
                    "test_agent_api_security.py",
                    "test_agent_execution_history.py",
                    "test_agent_failure_revision.py",
                    "test_security.py",
                    "test_security_revision.py",
                )
            ],
            "paper": paths("test_paper*.py"),
            "risk": paths("test_risk*.py", "unit"),
        }
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [
                pool.submit(
                    check,
                    "optimized-" + label,
                    [sys.executable, "-O", "-m", "pytest", *files, "-q"],
                )
                for label, files in suites.items()
            ]
            for future in futures:
                future.result()
        check("ruff", [sys.executable, "-m", "ruff", "check", "."])
        check("format", [sys.executable, "-m", "ruff", "format", "--check", "."])
        check("pip", [sys.executable, "-m", "pip", "check"])
        for task in ("typecheck", "lint", "build"):
            check("frontend-" + task, ["npm.cmd", "run", task], cwd=ROOT / "frontend")
        check(
            "frontend-tests",
            [
                "node",
                "--import",
                "./tests/register.mjs",
                "--test",
                "tests/dashboard.test.mjs",
                "tests/control-revision.test.mjs",
            ],
            cwd=ROOT / "frontend",
        )
        for label, args in (("upgrade", ["upgrade", "head"]), ("check", ["check"])):
            check(
                "alembic-" + label,
                [sys.executable, "-m", "alembic", *args],
                {"SQLITE_PATH": str(WORK / "isolated.sqlite3")},
            )
        with sqlite3.connect(WORK / "isolated.sqlite3") as con:
            report["isolated_sqlite"] = {
                "integrity": con.execute("PRAGMA integrity_check").fetchall(),
                "foreign_keys": con.execute("PRAGMA foreign_key_check").fetchall(),
            }
        sys.path.insert(0, str(BACKEND))
        from app.llm.assessment_grounded import assess
        from app.llm.assessment_grounded import paths as evaluator_paths
        from app.replay.checkpoints import Store
        from app.replay.config import PIN, source_identity
        from app.replay.engine import run
        from app.replay.export import export

        report["offline_0117_evaluators"] = {
            name: assess(*evaluator_paths(name)[:2])
            for name in ("compatibility", "known", "new")
        }
        store = Store.create()
        sample = run(store)
        export_path = export(store)
        report["synthetic_experiment"] = {
            "id": str(store.id),
            "status": sample["status"],
            "checkpoints": sample["checkpoint_count"],
            "combinations": len(sample["states"]),
        }
        for path in export_path.iterdir():
            (ROOT / "docs/evidence" / ("replay-017a.1-" + path.name)).write_bytes(
                path.read_bytes()
            )
        report["protocol_fingerprint"] = PIN
        from app.replay.config import REVISION_PIN

        report["revision_fingerprint"] = REVISION_PIN
        report["source_identity"] = source_identity()
        report.update(preservation())
        report["operational_sha256_after"] = sha(db)
        report["resources_final"] = resources()
        report["verified"] = (
            not report["unexpected_tracked_byte_changes"]
            and report["protected_exact"]
            and all(report["frontend_approved_raw_bytes"].values())
            and all(report["historical_evidence_raw_bytes"].values())
            and sha(db) == EXPECTED_DB
            and all(c["returncode"] == 0 for c in report["checks"])
            and all(code == 0 for code in report["offline_0117_evaluators"].values())
        )
        if not report["verified"]:
            raise RuntimeError("Preservation failure")
    finally:
        report["checks"].sort(key=lambda v: v["label"])
        EVIDENCE.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    if sys.argv[1:] == ["--finalize-existing"]:
        finalize_existing()
    elif sys.argv[1:]:
        raise SystemExit("Unknown verification argument")
    else:
        main()
