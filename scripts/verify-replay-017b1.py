"""Offline 017.B.1 verification. Never starts TE, MEXC or Ollama."""

import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
WORK = ROOT / ".cache" / ("replay-017b1-" + uuid4().hex)
EVIDENCE = ROOT / "docs/evidence/replay-017b.1-verification.json"
WALLET = "f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    global WORK
    sys.path.insert(0, str(BACKEND))
    from app.llm.assessment_grounded import assess, paths
    from app.replay.authentic import resources
    from app.replay.config import (
        fingerprint,
        load_config,
        load_revision,
        source_identity,
    )

    finalize = sys.argv[1:] == ["--finalize-existing"]
    if sys.argv[1:] and not finalize:
        raise ValueError("Unknown verification argument")
    report = {
        "stage": "017.B.1",
        "verified": False,
        "recorded_at": datetime.now(UTC).isoformat(),
        "checks": [],
        "resources_initial": resources(),
        "operational_sha256_before": sha(ROOT / "data/runtime/agent.sqlite3"),
    }
    if finalize:
        report = json.loads(EVIDENCE.read_text("utf-8"))
        WORK = (ROOT / report["checks"][0]["log"]).parent
    else:
        WORK.mkdir(parents=True)
    if report["operational_sha256_before"] != WALLET:
        raise RuntimeError("Operational identity mismatch")

    def save():
        EVIDENCE.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    def check(label, arguments, cwd=BACKEND, expected=0):
        if finalize:
            previous = next(c for c in report["checks"] if c["label"] == label)
            if previous["returncode"] != expected:
                raise RuntimeError("Cannot finalize a failing check")
            return (ROOT / previous["log"]).read_text("utf-8")
        env = dict(
            os.environ,
            TEMP=str(WORK),
            TMP=str(WORK),
            PYTHONIOENCODING="utf-8",
            PYTHONDONTWRITEBYTECODE="1",
        )
        if "pytest" in arguments:
            arguments += ["--basetemp", str(WORK / label)]
        started = time.monotonic()
        path = WORK / (label + ".log")
        with path.open("w", encoding="utf-8") as output:
            result = subprocess.run(
                arguments,
                cwd=cwd,
                env=env,
                stdout=output,
                stderr=subprocess.STDOUT,
                check=False,
            )
        log = path.read_text("utf-8", errors="replace")
        value = {
            "label": label,
            "returncode": result.returncode,
            "expected_returncode": expected,
            "seconds": round(time.monotonic() - started, 3),
            "summaries": re.findall(
                r"[^\n]*(?:passed|failed|warning|formatted|All checks|No broken)[^\n]*",
                log,
            )[-12:],
            "log": path.relative_to(ROOT).as_posix(),
        }
        report["checks"].append(value)
        save()
        print(json.dumps(value), flush=True)
        if result.returncode != expected:
            raise RuntimeError("Verification failed: " + label)
        return log

    try:
        check("backend-full-once", [sys.executable, "-m", "pytest", "-q"])
        files = [
            str(p.relative_to(BACKEND))
            for p in sorted((BACKEND / "tests/unit").glob("test_replay*.py"))
        ]
        files += [
            "tests/unit/test_llm_grounded.py",
            "tests/unit/test_forecasting.py",
            "tests/integration/test_forecasting_persistence.py",
            "tests/integration/test_forecasting_diagnostic_certification.py",
        ]
        check(
            "optimized-replay-grounded-forecast",
            [sys.executable, "-O", "-m", "pytest", "-q", *files],
        )
        check("ruff", [sys.executable, "-m", "ruff", "check", "."])
        check("format", [sys.executable, "-m", "ruff", "format", "--check", "."])
        check("pip", [sys.executable, "-m", "pip", "check"])
        check("diff", ["git", "diff", "--check"], ROOT)
        report["protocol_fingerprints"] = [
            fingerprint(load_config()),
            fingerprint(load_revision()),
        ]
        baseline = json.loads(
            (ROOT / "docs/evidence/replay-017a.1-baseline.json").read_text("utf-8")
        )["sha256"]
        protected = re.findall(
            r"^/([^\s]+) -text !eol$",
            (ROOT / ".gitattributes").read_text(),
            re.MULTILINE,
        )
        report["protected_paths"] = len(protected)
        prior = json.loads(
            (ROOT / "docs/evidence/replay-017a.1-verification.json").read_text("utf-8")
        )["source_identity"]["files"]
        report["protected_exact"] = all(sha(ROOT / n) == prior[n] for n in protected)
        report["frontend_byte_exact"] = all(
            sha(ROOT / n) == h for n, h in baseline.items() if n.startswith("frontend/")
        )
        frozen = json.loads(
            (ROOT / "docs/evidence/llm-011.7-experiment.json").read_text("utf-8")
        )["frozen_files_sha256"]
        report["twelve_frozen_hashes"] = {
            n: sha(ROOT / n) == h for n, h in frozen.items()
        }
        report["original_model_source_identity"] = source_identity()
        report["offline_0117_evaluators"] = {
            n: assess(*paths(n)[:2]) for n in ("compatibility", "known", "new")
        }
        report["isolated_sqlite"] = []
        for path in (WORK / "backend-full-once").glob(
            "test_controlled_composition_re*/data/experiments/*/replay.sqlite3"
        ):
            with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as con:
                report["isolated_sqlite"].append(
                    {
                        "integrity": con.execute("PRAGMA integrity_check").fetchone()[
                            0
                        ],
                        "foreign_keys": con.execute(
                            "PRAGMA foreign_key_check"
                        ).fetchall(),
                    }
                )
        report["operational_sha256_after"] = sha(ROOT / "data/runtime/agent.sqlite3")
        report["backup_commit"] = subprocess.check_output(
            ["git", "rev-parse", "backup/before-author-correction"], cwd=ROOT, text=True
        ).strip()
        report["resources_final"] = resources()
        report["te_predictions"] = 0
        report["new_ollama_inferences"] = 0
        report["verified"] = (
            report["operational_sha256_after"] == WALLET
            and report["protected_paths"] == 129
            and report["protected_exact"]
            and report["frontend_byte_exact"]
            and len(frozen) == 12
            and all(report["twelve_frozen_hashes"].values())
            and all(v == 0 for v in report["offline_0117_evaluators"].values())
            and bool(report["isolated_sqlite"])
            and all(
                r["integrity"] == "ok" and not r["foreign_keys"]
                for r in report["isolated_sqlite"]
            )
        )
        if not report["verified"]:
            raise RuntimeError("Preservation verification incomplete")
    finally:
        save()


if __name__ == "__main__":
    main()
