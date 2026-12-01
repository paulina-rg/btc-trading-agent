"""Offline synthetic 015.A.1 verification. No network, installation or inference calls.

Run with the repository Python 3.12. The storage exception was expressly granted
for Prompt 015.A.1; all measurements remain visible instead of treating the floor as met.
"""

import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".cache/agent-015a1-verification"
BACKEND = ROOT / "backend"
EVIDENCE = ROOT / "docs/evidence"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy() | {
        "TMP": str(WORK),
        "TEMP": str(WORK),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    sources = (
        sorted((BACKEND / "app/agent").glob("*.py"))
        + [
            BACKEND / "app/main.py",
            BACKEND / "app/core/security.py",
            BACKEND / "app/api/routes/agent.py",
            BACKEND / "app/api/security_docs.py",
            BACKEND / "app/db/agent.py",
            BACKEND / "migrations/env.py",
            BACKEND / "migrations/versions/b015a0000001_agent_control.py",
            BACKEND / "tests/agent_fixtures.py",
            BACKEND / "tests/agent_process_worker.py",
            BACKEND / "tests/agent_revision_process.py",
        ]
        + sorted((BACKEND / "tests/integration").glob("test_agent*.py"))
    )
    source_hashes = {str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in sources}
    report = {
        "stage": "015.A.1",
        "source_sha256": source_hashes,
        "disk_initial": {"C:/": 3927547904, "D:/": 296490311680},
        "kind": "synthetic controlled simulation verification",
        "storage_exception": "User explicitly approved a storage exception for 015.A.1 after C was measured below 4 GiB",
        "measurement_note": "initial reliable measurement recorded before implementation; explicit exception granted for 015.A.1",
        "measured_at": datetime.now(UTC).isoformat(),
        "disk_before_checks": {d: shutil.disk_usage(d).free for d in ("C:/", "D:/")},
        "python": sys.version,
        "checks": [],
        "versions": {
            n: version(n)
            for n in (
                "pytest",
                "ruff",
                "pydantic",
                "SQLAlchemy",
                "alembic",
                "torch",
                "scikit-learn",
            )
        },
    }

    initial_path = ROOT / ".cache/agent-015a1/initial.json"
    if initial_path.is_file():
        initial = json.loads(initial_path.read_text(encoding="utf-8"))
        report["disk_initial"] = initial["disk_initial"]
        report["storage_exception"] = initial["storage_exception"]

    def save():
        (EVIDENCE / "agent-015a.1-verification.json").write_text(
            json.dumps(report, indent=2), encoding="utf-8"
        )

    def run(label, args, overrides=None, cwd=BACKEND):
        started = perf_counter()
        with (WORK / f"{label}.txt").open("w", encoding="utf-8") as output:
            result = subprocess.run(
                args,
                cwd=cwd,
                env=env | (overrides or {}),
                stdout=output,
                stderr=subprocess.STDOUT,
                check=False,
            )
        data = (WORK / f"{label}.txt").read_text(encoding="utf-8")
        record = {
            "name": label,
            "exit_code": result.returncode,
            "seconds": round(perf_counter() - started, 3),
            "command": [str(arg) for arg in args],
            "summary": re.findall(
                r"[^\n]*(?:passed|failed|warning|detected|head|requirements)[^\n]*",
                data,
            )[-6:],
        }
        report["checks"].append(record)
        save()
        print(json.dumps(record), flush=True)
        if result.returncode:
            raise RuntimeError(f"Verification failed: {label}; inspect local log")

    for label, overrides in (
        ("pytest-full", {}),
        ("pytest-invalid-env", {"APP_ENV": "invalid"}),
        ("pytest-invalid-prefix", {"APP_API_PREFIX": "invalid"}),
    ):
        run(label, [sys.executable, "-m", "pytest", "-q"], overrides)
    paper = [
        str(p.relative_to(BACKEND))
        for p in sorted((BACKEND / "tests/integration").glob("test_paper_*.py"))
    ]
    run("pytest-paper-optimized", [sys.executable, "-O", "-m", "pytest", *paper, "-q"])
    run(
        "pytest-risk-optimized",
        [
            sys.executable,
            "-O",
            "-m",
            "pytest",
            "tests/unit/test_risk.py",
            "tests/unit/test_risk_revision.py",
            "-q",
        ],
    )
    agent_tests = [
        str(p.relative_to(BACKEND))
        for p in sorted((BACKEND / "tests/integration").glob("test_agent*.py"))
    ]
    api_tests = [
        "tests/integration/test_agent_api_security.py",
        "tests/integration/test_agent_execution_history.py",
        "tests/integration/test_agent_failure_revision.py",
        "tests/integration/test_security.py",
        "tests/integration/test_security_revision.py",
    ]
    run(
        "pytest-agent-optimized",
        [sys.executable, "-O", "-m", "pytest", *agent_tests, "-q"],
    )
    run(
        "pytest-api-optimized", [sys.executable, "-O", "-m", "pytest", *api_tests, "-q"]
    )
    run("ruff-check", [sys.executable, "-m", "ruff", "check", "."])
    run("ruff-format", [sys.executable, "-m", "ruff", "format", "--check", "."])
    run(
        "ruff-script",
        [sys.executable, "-m", "ruff", "check", "scripts/verify-agent-015a1.py"],
        cwd=ROOT,
    )
    run(
        "ruff-script-format",
        [
            sys.executable,
            "-m",
            "ruff",
            "format",
            "--check",
            "scripts/verify-agent-015a1.py",
        ],
        cwd=ROOT,
    )
    run("pip-check", [sys.executable, "-m", "pip", "check"])
    database = WORK / (
        "verification-" + datetime.now(UTC).strftime("%Y%m%d%H%M%S") + ".sqlite3"
    )
    run(
        "alembic-upgrade",
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        {"SQLITE_PATH": str(database)},
    )
    run(
        "alembic-check",
        [sys.executable, "-m", "alembic", "check"],
        {"SQLITE_PATH": str(database)},
    )
    with sqlite3.connect(database) as connection:
        report["sqlite"] = {
            "integrity_check": connection.execute("PRAGMA integrity_check").fetchall(),
            "foreign_key_check": connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall(),
        }
    sys.path.insert(0, str(BACKEND))
    from app.agent.config import load_config
    from app.llm.assessment_grounded import assess, paths
    from app.risk.config import load_policy

    report["risk_fingerprint"] = load_policy().fingerprint
    report["operational_policy"] = {
        "id": load_config().policy_id,
        "fingerprint": load_config().fingerprint,
    }
    report["sources_unchanged_during_checks"] = source_hashes == {
        str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in sources
    }
    manifest = json.loads((ROOT / "artifacts/lstm-v1/manifest.json").read_text())
    report["lstm_hashes"] = {
        e["name"]: sha((ROOT / "artifacts/lstm-v1" / e["name"]).read_bytes())
        == e["sha256"]
        for e in manifest["files"]
    }
    protected = re.findall(
        r"^/([^\s]+) -text !eol$", (ROOT / ".gitattributes").read_text(), re.MULTILINE
    )
    report["protected_count"] = len(protected)
    report["protected_bytes_identical_to_head"] = all(
        subprocess.check_output(["git", "show", f"HEAD:{n}"], cwd=ROOT)
        == (ROOT / n).read_bytes()
        for n in protected
    )
    pins = json.loads((ROOT / "docs/evidence/llm-011.7-experiment.json").read_text())[
        "frozen_files_sha256"
    ]
    report["frozen_0117"] = {
        n: sha((ROOT / n).read_bytes()) == h for n, h in pins.items()
    }
    fixture = "backend/tests/fixtures/lstm_parity_2026-11-18.json"
    report["parity_fixture_intact"] = (
        subprocess.check_output(["git", "show", f"HEAD:{fixture}"], cwd=ROOT)
        == (ROOT / fixture).read_bytes()
    )
    report["offline_evaluators"] = {
        suite: assess(*paths(suite)[:2]) for suite in ("compatibility", "known", "new")
    }
    frozen = [
        "config/risk.json",
        "backend/app/risk",
        "backend/tests/unit/test_risk.py",
        "backend/tests/unit/test_risk_revision.py",
        "backend/app/schemas",
        "backend/app/trading",
        "backend/requirements.txt",
        "backend/requirements-dev.txt",
        "backend/migrations/versions/b01400000001_controlled_paper_ledger.py",
        "backend/migrations/versions/b01410000001_causal_paper_clock.py",
        "backend/app/market",
        "backend/app/forecasting",
        "backend/app/llm",
        "backend/app/security",
        "frontend",
        "backend/migrations/versions/e958db89272a_initial_persistence_schema.py",
    ]
    report["frozen_git_diff_empty"] = not subprocess.check_output(
        ["git", "diff", "HEAD", "--", *frozen], cwd=ROOT
    )
    report["head"] = (
        subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
    )
    report["backup_ref"] = (
        subprocess.check_output(
            ["git", "rev-parse", "backup/before-author-correction"], cwd=ROOT
        )
        .decode()
        .strip()
    )
    run(
        "diff-check",
        ["git", "-c", "core.whitespace=cr-at-eol", "diff", "--check"],
        cwd=ROOT,
    )
    import zipfile

    baseline = ROOT.parent / "btc-trading-agent-review-015a.zip"
    expected = "a1f4412c11f8360d47da2823333cc01131dde6ca9b990082873bffef47f005c4"
    if sha(baseline.read_bytes()) != expected:
        raise RuntimeError("Baseline review archive changed")
    allowed = {
        "backend/app/agent/controls.py",
        "backend/app/agent/monitor.py",
        "backend/app/agent/orchestrator.py",
        "backend/app/agent/api_contracts.py",
        "backend/app/api/routes/agent.py",
        "backend/app/api/security_docs.py",
        "backend/tests/agent_fixtures.py",
        "docs/agent-orchestration.md",
        "docs/api-contracts.md",
        "docs/data-contracts.md",
        "docs/security.md",
        "docs/development-status.md",
        "docs/traceability.md",
    }
    with zipfile.ZipFile(baseline) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("Baseline CRC failure")
        changed = sorted(
            n for n in archive.namelist() if archive.read(n) != (ROOT / n).read_bytes()
        )
        if set(changed) - allowed:
            raise RuntimeError(
                "Out-of-scope baseline changes: " + str(set(changed) - allowed)
            )
        report["baseline_015a"] = {
            "sha256": expected,
            "members": len(archive.namelist()),
            "changed": changed,
            "other_members_byte_identical": True,
        }
        report["policies_byte_identical"] = all(
            archive.read(n) == (ROOT / n).read_bytes()
            for n in ("config/risk.json", "config/agent.json")
        )
    report["disk_after_checks"] = {d: shutil.disk_usage(d).free for d in ("C:/", "D:/")}
    report["verified_under_explicit_storage_exception"] = (
        report["policies_byte_identical"]
        and report["operational_policy"]["fingerprint"]
        == "04c7311d50fbf8361dc23371f3b804f688c36f520893bb1c924887ed52544789"
        and report["sources_unchanged_during_checks"]
        and all(c["exit_code"] == 0 for c in report["checks"])
        and all(report["lstm_hashes"].values())
        and len(report["lstm_hashes"]) == 5
        and len(pins) == 12
        and all(report["frozen_0117"].values())
        and len(protected) == 129
        and report["protected_bytes_identical_to_head"]
        and report["parity_fixture_intact"]
        and not any(report["offline_evaluators"].values())
        and report["frozen_git_diff_empty"]
        and report["sqlite"]["integrity_check"] == [("ok",)]
        and not report["sqlite"]["foreign_key_check"]
        and report["risk_fingerprint"]
        == "e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66"
    )
    save()
    if not report["verified_under_explicit_storage_exception"]:
        raise RuntimeError("Final consistency verification failed")


if __name__ == "__main__":
    main()
