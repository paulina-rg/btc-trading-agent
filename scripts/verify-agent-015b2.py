"""Offline verification only. No server, network, installations or model downloads."""

import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
STAMP = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
WORK = ROOT / ".cache" / f"agent-015b.2-verification-{STAMP}"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    WORK.mkdir(parents=True, exist_ok=False)
    env = os.environ.copy() | {
        "TEMP": str(WORK),
        "TMP": str(WORK),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PIP_CACHE_DIR": "D:/pip_cache",
        "TORCH_HOME": "D:/AI-Dev/cache/torch",
    }
    report = {
        "stage": "015.B.2",
        "kind": "OFFLINE_VERIFICATION",
        "started_at": datetime.now(UTC).isoformat(),
        "python": sys.version,
        "checks": [],
        "verified": False,
    }
    sources = sorted((BACKEND / "app").rglob("*.py")) + sorted(
        (BACKEND / "tests").rglob("*.py")
    )
    sources += [
        ROOT / "scripts/check-agent-015b1.py",
        ROOT / "scripts/real-agent-015b1.py",
        ROOT / "scripts/recover-agent-015b1.py",
        Path(__file__).resolve(),
    ]
    sources += sorted((ROOT / "config").glob("*.json"))
    initial_hashes = {str(p.relative_to(ROOT)): sha(p) for p in sources}
    report["source_sha256"] = initial_hashes

    def resources():
        result = {d: shutil.disk_usage(d).free for d in ("C:/", "D:/")}
        if result["C:/"] < 4294967296:
            raise RuntimeError("STORAGE_BELOW_MINIMUM")
        return result

    def run(label, args, overrides=None, cwd=BACKEND):
        disk = resources()
        started = perf_counter()
        log = WORK / f"{label}.txt"
        with log.open("w", encoding="utf-8") as output:
            completed = subprocess.run(
                args,
                cwd=cwd,
                env=env | (overrides or {}),
                stdout=output,
                stderr=subprocess.STDOUT,
                check=False,
            )
        data = log.read_text(encoding="utf-8")
        record = {
            "name": label,
            "exit_code": completed.returncode,
            "seconds": round(perf_counter() - started, 3),
            "resources_before": disk,
            "summary": re.findall(
                r"[^\n]*(?:passed|failed|warning|requirements|detected|head)[^\n]*",
                data,
            )[-8:],
            "local_log": str(log.relative_to(ROOT)),
        }
        report["checks"].append(record)
        print(json.dumps(record), flush=True)
        if completed.returncode:
            raise RuntimeError(f"CHECK_FAILED:{label}")

    def tests(pattern, directory="integration"):
        return [
            str(p.relative_to(BACKEND))
            for p in sorted((BACKEND / "tests" / directory).glob(pattern))
        ]

    try:
        report["resources_initial"] = resources()
        for label, overrides in (
            ("pytest-full", {}),
            ("pytest-invalid-env", {"APP_ENV": "invalid"}),
            ("pytest-invalid-prefix", {"APP_API_PREFIX": "invalid"}),
        ):
            run(label, [sys.executable, "-m", "pytest", "-q"], overrides)
        suites = {
            "live": tests("test_live*.py") + tests("test_live*.py", "unit"),
            "agent": tests("test_agent*.py"),
            "api": [
                "tests/integration/" + name
                for name in (
                    "test_agent_api_security.py",
                    "test_agent_execution_history.py",
                    "test_agent_failure_revision.py",
                    "test_security.py",
                    "test_security_revision.py",
                )
            ],
            "paper": tests("test_paper*.py"),
            "risk": ["tests/unit/test_risk.py", "tests/unit/test_risk_revision.py"],
        }
        for label, paths in suites.items():
            run(
                f"pytest-{label}-optimized",
                [sys.executable, "-O", "-m", "pytest", *paths, "-q"],
            )
        run("ruff-check", [sys.executable, "-m", "ruff", "check", "."])
        run("ruff-format", [sys.executable, "-m", "ruff", "format", "--check", "."])
        run("pip-check", [sys.executable, "-m", "pip", "check"])
        database = WORK / "verification.sqlite3"
        for label, args in (
            ("alembic-upgrade", ["upgrade", "head"]),
            ("alembic-check", ["check"]),
        ):
            run(
                label,
                [sys.executable, "-m", "alembic", *args],
                {"SQLITE_PATH": str(database)},
            )
        with sqlite3.connect(database) as connection:
            report["sqlite"] = {
                "integrity_check": connection.execute(
                    "PRAGMA integrity_check"
                ).fetchall(),
                "foreign_key_check": connection.execute(
                    "PRAGMA foreign_key_check"
                ).fetchall(),
            }
        sys.path.insert(0, str(BACKEND))
        from app.agent.live.activation import load_activation
        from app.llm.assessment_grounded import assess, paths

        report["activation"] = load_activation().model_dump(mode="json")
        protected = re.findall(
            r"^/([^\s]+) -text !eol$",
            (ROOT / ".gitattributes").read_text(),
            re.MULTILINE,
        )
        report["protected_count"] = len(protected)
        report["protected_bytes_unchanged"] = all(
            subprocess.check_output(["git", "show", f"HEAD:{name}"], cwd=ROOT)
            == (ROOT / name).read_bytes()
            for name in protected
        )
        pins = json.loads(
            (ROOT / "docs/evidence/llm-011.7-experiment.json").read_text()
        )["frozen_files_sha256"]
        report["frozen_0117"] = {
            name: sha(ROOT / name) == value for name, value in pins.items()
        }
        manifest = json.loads((ROOT / "artifacts/lstm-v1/manifest.json").read_text())
        report["lstm_hashes"] = {
            e["name"]: sha(ROOT / "artifacts/lstm-v1" / e["name"]) == e["sha256"]
            for e in manifest["files"]
        }
        frozen = [
            "config/risk.json",
            "config/agent.json",
            "artifacts",
            "frontend",
            "backend/app/llm",
            "backend/app/forecasting",
            "backend/app/schemas",
            "backend/requirements.txt",
            "backend/requirements-dev.txt",
            "backend/migrations/versions",
            "backend/tests/fixtures/lstm_parity_2026-11-18.json",
        ]
        report["frozen_diff_empty"] = not subprocess.check_output(
            ["git", "diff", "HEAD", "--", *frozen], cwd=ROOT
        )
        from app.agent.live.clock import policy as clock_policy

        baseline = json.loads((ROOT / ".cache/agent-015b2/baseline.json").read_text())
        pinned = [
            name
            for name in baseline["sha256"]
            if (
                name.startswith(
                    (
                        "backend/app/trading/",
                        "backend/app/risk/",
                        "backend/app/forecasting/",
                        "backend/app/llm/",
                        "backend/app/schemas/",
                        "backend/migrations/",
                        "frontend/",
                        "artifacts/",
                        "docs/evidence/agent-015b-",
                        "docs/evidence/agent-015b.1-",
                    )
                )
                or name
                in (
                    "config/risk.json",
                    "config/agent.json",
                    "config/agent-clock-v1.json",
                    "backend/requirements.txt",
                    "backend/requirements-dev.txt",
                    "docs/agent-015b-review.md",
                    "docs/agent-015b.1-review.md",
                    "backend/tests/fixtures/lstm_parity_2026-11-18.json",
                )
            )
        ]
        report["preservation_015b2"] = {
            name: sha(ROOT / name) == baseline["sha256"][name] for name in pinned
        }
        report["operational_database_unchanged"] = (
            sha(ROOT / "data/runtime/agent.sqlite3") == baseline["database_sha256"]
        )
        report["policy_fingerprints"] = {
            "risk": report["activation"]["risk_fingerprint"],
            "agent": report["activation"]["agent_fingerprint"],
            "clock": clock_policy()["fingerprint"],
        }
        if (
            not all(report["preservation_015b2"].values())
            or not report["operational_database_unchanged"]
        ):
            raise RuntimeError("015B2_PRESERVATION_FAILED")

        report["offline_evaluators"] = {
            suite: assess(*paths(suite)[:2])
            for suite in ("compatibility", "known", "new")
        }
        report["sources_unchanged_during_checks"] = initial_hashes == {
            str(p.relative_to(ROOT)): sha(p) for p in sources
        }
        run(
            "diff-check",
            ["git", "-c", "core.whitespace=cr-at-eol", "diff", "--check"],
            cwd=ROOT,
        )
        report["verified"] = bool(
            report["protected_count"] == 129
            and report["protected_bytes_unchanged"]
            and all(report["frozen_0117"].values())
            and all(report["lstm_hashes"].values())
            and report["frozen_diff_empty"]
            and report["sources_unchanged_during_checks"]
            and report["sqlite"]["integrity_check"] == [("ok",)]
            and not report["sqlite"]["foreign_key_check"]
        )
        if not report["verified"]:
            raise RuntimeError("FINAL_INVARIANT_FAILED")
    except Exception as error:
        report["error"] = (
            str(error) if isinstance(error, RuntimeError) else type(error).__name__
        )
        raise
    finally:
        report["resources_final"] = {
            d: shutil.disk_usage(d).free for d in ("C:/", "D:/")
        }
        report["finished_at"] = datetime.now(UTC).isoformat()
        destination = ROOT / "docs/evidence" / f"agent-015b.2-verification-{STAMP}.json"
        with destination.open("x", encoding="utf-8") as output:
            json.dump(report, output, indent=2)
            output.write("\n")
        print(str(destination), flush=True)


if __name__ == "__main__":
    main()
