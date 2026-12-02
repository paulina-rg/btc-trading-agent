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
WORK = ROOT / ".cache" / ("replay-017a-verify-" + uuid4().hex)
EVIDENCE = ROOT / "docs/evidence/replay-017a-verification.json"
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
    """Respect the approved raw bytes and Git's existing CRLF normalization."""
    baseline = json.loads(
        (ROOT / "docs/evidence/dashboard-016.2-baseline.json").read_text("utf-8")
    )["sha256"]
    protected = set(
        re.findall(
            r"^/([^\s]+) -text !eol$",
            (ROOT / ".gitattributes").read_text(),
            re.MULTILINE,
        )
    )
    allowed = {
        ".gitignore",
        "README.md",
        "backend/app/risk/engine.py",
        "backend/app/risk/protection.py",
    }
    allowed.update(
        "docs/" + name
        for name in (
            "architecture.md",
            "decisions.md",
            "development-status.md",
            "requirements.md",
            "traceability.md",
            "academic-rubric.md",
            "evaluation-protocol.md",
            "risk-engine.md",
            "paper-broker.md",
            "database-design.md",
            "data-contracts.md",
            "local-development.md",
        )
    )
    tracked = (
        subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        .decode()
        .split("\0")
    )
    changed, eol_only, approved = [], [], []
    frontend = {}
    for name in filter(None, tracked):
        current = (ROOT / name).read_bytes()
        if name.startswith("frontend/"):
            frontend[name] = hashlib.sha256(current).hexdigest() == baseline.get(name)
        if name in allowed:
            continue
        original = subprocess.check_output(["git", "show", "HEAD:" + name], cwd=ROOT)
        if original == current:
            continue
        if name in protected or original.replace(b"\r\n", b"\n") != current.replace(
            b"\r\n", b"\n"
        ):
            changed.append(name)
        elif hashlib.sha256(current).hexdigest() == baseline.get(name):
            approved.append(name)
        else:
            # Unchanged Git content with platform EOL differences. No rewrite.
            eol_only.append(name)
    return {
        "unexpected_tracked_byte_changes": changed,
        "approved_raw_bytes_with_git_eol_normalization": approved,
        "git_content_equal_eol_only": eol_only,
        "frontend_approved_raw_bytes": frontend,
        "protected_paths": len(protected),
        "protected_exact": not any(n in protected for n in changed),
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
    old = EVIDENCE.with_name("replay-017a-preservation-before-eol-reassessment.json")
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
        "stage": "017.A",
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
            "replay": ["tests/unit/test_replay.py"],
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
            (ROOT / "docs/evidence" / ("replay-017a-" + path.name)).write_bytes(
                path.read_bytes()
            )
        report["protocol_fingerprint"] = PIN
        report["source_identity"] = source_identity()
        report.update(preservation())
        report["operational_sha256_after"] = sha(db)
        report["resources_final"] = resources()
        report["verified"] = (
            not report["unexpected_tracked_byte_changes"]
            and report["protected_exact"]
            and all(report["frontend_approved_raw_bytes"].values())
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
