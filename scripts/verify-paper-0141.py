"""Offline synthetic 014.1 verification. No network, installation or inference calls.

Run with the repository Python 3.12. The storage exception was expressly granted
for Prompt 014.1; all measurements remain visible instead of treating the floor as met.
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
WORK = ROOT / ".cache/paper-0141-verification"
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
    report = {
        "stage": "014.1",
        "kind": "synthetic controlled simulation verification",
        "storage_exception": "explicit instruction to ignore storage limit for this task",
        "measurement_note": "initial reliable measurement recorded before implementation; explicit exception granted for 014.1",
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

    initial_path = ROOT / ".cache/paper-0141/initial.json"
    if initial_path.is_file():
        initial = json.loads(initial_path.read_text(encoding="utf-8"))
        report["disk_initial"] = initial["disk_initial"]
        report["storage_exception"] = initial["storage_exception"]

    def save():
        (EVIDENCE / "paper-014.1-verification.json").write_text(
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
    run("ruff-check", [sys.executable, "-m", "ruff", "check", "."])
    run("ruff-format", [sys.executable, "-m", "ruff", "format", "--check", "."])
    run(
        "ruff-script",
        [sys.executable, "-m", "ruff", "check", "scripts/verify-paper-0141.py"],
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
            "scripts/verify-paper-0141.py",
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
    from app.llm.assessment_grounded import assess, paths
    from app.risk.config import load_policy

    report["risk_fingerprint"] = load_policy().fingerprint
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

    baseline = ROOT.parent / "btc-trading-agent-review-014.zip"
    expected_baseline = (
        "7a30c6be18a818ce92caa5276acfbbbd62e4a37b284633b51e01c262ed17bf40"
    )
    allowed = {
        "backend/app/db/financial.py",
        "backend/app/trading/contracts.py",
        "backend/app/trading/service.py",
        "backend/app/trading/reconciliation.py",
        "backend/tests/paper_fixtures.py",
        "backend/tests/integration/test_paper_broker.py",
        "backend/tests/integration/test_paper_boundaries.py",
        "backend/tests/integration/test_paper_extended.py",
        "docs/paper-broker.md",
        "docs/development-status.md",
        "docs/data-contracts.md",
        "docs/database-design.md",
        "docs/evaluation-protocol.md",
        "docs/traceability.md",
    }
    if sha(baseline.read_bytes()) != expected_baseline:
        raise RuntimeError("Original 014 review archive changed")
    with zipfile.ZipFile(baseline) as archive:
        if archive.testzip() is not None or len(archive.namelist()) != 349:
            raise RuntimeError("Invalid baseline ZIP")
        changed = [
            n for n in archive.namelist() if (ROOT / n).read_bytes() != archive.read(n)
        ]
    report["baseline_014"] = {
        "sha256": expected_baseline,
        "members": 349,
        "changed_files": sorted(changed),
        "all_other_files_byte_identical": True,
    }
    if set(changed) - allowed:
        raise RuntimeError(
            "Unapproved 014 baseline modification: " + str(set(changed) - allowed)
        )
    report["disk_after_checks"] = {d: shutil.disk_usage(d).free for d in ("C:/", "D:/")}
    report["verified_under_explicit_storage_exception"] = (
        all(c["exit_code"] == 0 for c in report["checks"])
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
