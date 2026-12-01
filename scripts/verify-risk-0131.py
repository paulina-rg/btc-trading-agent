"""Offline review checks for Prompt 013.1; never starts an operational service."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".cache/risk-0131"
BACKEND = ROOT / "backend"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    environment.update(TMP=str(WORK), TEMP=str(WORK), PYTHONDONTWRITEBYTECODE="1")
    report = {
        "kind": "offline synthetic verification; no execution or new market/LLM calls",
        "python": sys.version,
        "disk_initial": {d: shutil.disk_usage(d).free for d in ("C:/", "D:/")},
        "checks": [],
        "versions": {
            name: version(name)
            for name in (
                "pydantic",
                "pytest",
                "ruff",
                "SQLAlchemy",
                "alembic",
                "torch",
                "scikit-learn",
            )
        },
    }
    if report["disk_initial"]["C:/"] < 4 * 1024**3:
        raise RuntimeError("C: below approved 4 GiB floor")
    names = (
        subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        .decode()
        .strip("\0")
        .split("\0")
    )
    initial = {name: sha((ROOT / name).read_bytes()) for name in names}
    backup = (
        subprocess.check_output(
            ["git", "rev-parse", "backup/before-author-correction"], cwd=ROOT
        )
        .decode()
        .strip()
    )
    (WORK / "baseline.json").write_text(json.dumps(initial, indent=2), encoding="utf-8")

    def run(label, command, overrides=None, cwd=BACKEND):
        env = {**environment, **(overrides or {})}
        started = perf_counter()
        with (WORK / f"{label}.txt").open("w", encoding="utf-8") as output:
            result = subprocess.run(
                command,
                cwd=cwd,
                env=env,
                stdout=output,
                stderr=subprocess.STDOUT,
                check=False,
            )
        text = (WORK / f"{label}.txt").read_text(encoding="utf-8")
        record = {
            "name": label,
            "exit_code": result.returncode,
            "seconds": round(perf_counter() - started, 3),
        }
        summary = re.findall(r"[^\n]*(?:passed|failed|warning)[^\n]*", text)
        record["summary"] = summary[-4:]
        report["checks"].append(record)
        print(json.dumps(record), flush=True)

    for label, overrides in (
        ("pytest-normal", {}),
        ("pytest-invalid-env", {"APP_ENV": "invalid"}),
        ("pytest-invalid-prefix", {"APP_API_PREFIX": "invalid"}),
    ):
        run(label, [sys.executable, "-m", "pytest", "-q"], overrides)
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
    run("pip-check", [sys.executable, "-m", "pip", "check"])
    # Existing frozen diagnostic includes artifact verification, historical parity,
    # temporary DB migration/check, integrity_check and foreign_key_check.
    run("forecasting-parity", [sys.executable, "-m", "app.forecasting.diagnostics"])
    parity = json.loads((WORK / "forecasting-parity.txt").read_text(encoding="utf-8"))
    report["parity"] = parity
    sys.path.insert(0, str(BACKEND))
    from app.llm.assessment_grounded import assess, paths

    report["evaluators"] = {}
    for suite in ("compatibility", "known", "new"):
        source, review, _ = paths(suite)
        report["evaluators"][suite] = assess(source, review)
    protected = re.findall(
        r"^/([^\s]+) -text !eol$", (ROOT / ".gitattributes").read_text(), re.MULTILINE
    )
    # Byte anchors in Git are authoritative for explicitly -text files.
    report["protected_count"] = len(protected)
    report["protected_identical_to_head"] = all(
        subprocess.check_output(["git", "show", f"HEAD:{name}"], cwd=ROOT)
        == (ROOT / name).read_bytes()
        for name in protected
    )
    experiment = json.loads(
        (ROOT / "docs/evidence/llm-011.7-experiment.json").read_text()
    )
    pins = experiment["frozen_files_sha256"]
    report["experiment_hashes"] = {
        name: sha((ROOT / name).read_bytes()) == expected
        for name, expected in pins.items()
    }
    report["tracked_bytes_unchanged_during_verification"] = all(
        sha((ROOT / name).read_bytes()) == expected
        for name, expected in initial.items()
    )
    report["backup_ref_intact"] = (
        backup
        == subprocess.check_output(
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
    report["disk_final"] = {d: shutil.disk_usage(d).free for d in ("C:/", "D:/")}
    report["verified"] = (
        all(item["exit_code"] == 0 for item in report["checks"])
        and parity.get("verified") is True
        and report["protected_count"] == 129
        and report["protected_identical_to_head"]
        and len(pins) == 12
        and all(report["experiment_hashes"].values())
        and not any(report["evaluators"].values())
        and report["tracked_bytes_unchanged_during_verification"]
        and report["backup_ref_intact"]
        and report["disk_final"]["C:/"] >= 4 * 1024**3
    )
    (ROOT / "docs/evidence/risk-013.1-verification.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return 0 if report["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
