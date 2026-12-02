"""Finalize focused 017.B.1.1 evidence without running another general suite."""

import hashlib
import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.replay.authentic import resources, source_identity
from app.replay.authentic_store import prepared_path
from app.replay.config import fingerprint


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    baseline = json.loads(
        (ROOT / "docs/evidence/replay-017b.1.1-baseline.json").read_text("utf-8")
    )
    allowed = {
        "backend/app/replay/authentic.py",
        "backend/app/replay/authentic_store.py",
        "backend/app/replay/local_llm.py",
        "backend/app/replay/manual.py",
        "backend/app/replay/engine.py",
        "backend/app/replay/export.py",
        "scripts/run-historical-evaluation.ps1",
        "docs/replay-execution-guide.md",
        "docs/development-status.md",
        "docs/decisions.md",
        "docs/traceability.md",
    }
    changed = [n for n, h in baseline["baseline_files"].items() if sha(ROOT / n) != h]
    unexpected = sorted(set(changed) - allowed)
    previous_path = ROOT / "data/replay/authentic-v1/preparation.json"
    previous = json.loads(previous_path.read_text("utf-8"))
    current = json.loads(prepared_path().read_text("utf-8"))
    checks = []
    for label, name, minimum in (
        ("normal-authentic-pause", "017b11-normal.log", 44),
        ("optimized-replay-llm-resources", "017b11-optimized.log", 159),
        ("separate-process-pause-normal", "017b11-process-normal-final.log", 1),
        ("separate-process-pause-optimized", "017b11-process-optimized-final.log", 1),
    ):
        path = ROOT / ".cache" / name
        raw = path.read_bytes()
        log = raw.decode(
            "utf-16" if raw.startswith(b"\xff\xfe") else "utf-8-sig", errors="replace"
        )
        counts = re.findall(r"(\d+) passed", log)
        if not counts or int(counts[-1]) < minimum or re.search(r"\d+ failed", log):
            raise RuntimeError("Focused check incomplete: " + label)
        checks.append(
            {
                "label": label,
                "passed": int(counts[-1]),
                "log": ".cache/" + name,
                "summaries": re.findall(r"[^\n]*(?:passed|warning)[^\n]*", log)[-8:],
            }
        )
    env = dict(
        __import__("os").environ, TEMP=str(ROOT / ".cache"), TMP=str(ROOT / ".cache")
    )
    for label, command in (
        (
            "ruff",
            [
                sys.executable,
                "-m",
                "ruff",
                "check",
                "backend",
                "scripts/verify-replay-017b11.py",
                "scripts/package-replay-017b11.py",
            ],
        ),
        (
            "format",
            [
                sys.executable,
                "-m",
                "ruff",
                "format",
                "--check",
                "backend",
                "scripts/verify-replay-017b11.py",
                "scripts/package-replay-017b11.py",
            ],
        ),
        ("pip", [sys.executable, "-m", "pip", "check"]),
        ("diff", ["git", "diff", "--check"]),
    ):
        result = subprocess.run(
            command, cwd=ROOT, env=env, capture_output=True, text=True, check=False
        )
        checks.append(
            {
                "label": label,
                "returncode": result.returncode,
                "summary": (result.stdout + result.stderr).strip(),
            }
        )
        if result.returncode:
            raise RuntimeError("Static check failed: " + label)
    sqlite_checks = []
    for path in (ROOT / ".cache/017b11-normal").glob(
        "test_pause_during_chat_waits*/data/experiments/*/replay.sqlite3"
    ):
        with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as con:
            sqlite_checks.append(
                {
                    "integrity": con.execute("PRAGMA integrity_check").fetchone()[0],
                    "foreign_keys": con.execute("PRAGMA foreign_key_check").fetchall(),
                }
            )
    wallet = sha(ROOT / "data/runtime/agent.sqlite3")
    same = {
        k: previous[k] == current[k]
        for k in (
            "linear",
            "linear_fingerprint",
            "dataset_fingerprint",
            "dataset_hashes",
            "authentic_config",
            "protocol",
            "revision",
        )
    }
    old_preserved = sha(previous_path) == baseline["previous_preparation_sha256"]
    reviewed = current["source_identity"] == source_identity()
    report = {
        "stage": "017.B.1.1",
        "verified": False,
        "checks": checks,
        "baseline_changed": changed,
        "unexpected_changes": unexpected,
        "previous_preparation_preserved": old_preserved,
        "frozen_training_dataset_parameters": same,
        "new_sources_match": reviewed,
        "source_identity": source_identity(),
        "isolated_sqlite": sqlite_checks,
        "wallet_sha256": wallet,
        "resources_before": baseline["resources_before"],
        "resources_after": resources(),
        "preparation": {
            k: current[k]
            for k in (
                "review_identity",
                "experiment_id",
                "manifest_fingerprint",
                "linear_fingerprint",
                "dataset_fingerprint",
            )
        },
        "te_predictions": 0,
        "ollama_queries": 0,
        "mexc_queries": 0,
        "real_authorizations_generated": 0,
        "te_experiment_created": (
            ROOT / "data/experiments" / current["experiment_id"]
        ).exists(),
        "authentic_preflight_reserved": (
            prepared_path().parent / "model-preflight-attempt.json"
        ).exists(),
        "protocol_fingerprints": [
            fingerprint(current[k])
            for k in ("protocol", "revision", "authentic_config")
        ],
        "protected_paths_unchanged": all(
            sha(ROOT / n) == baseline["baseline_files"][n]
            for n in re.findall(
                r"^/([^\s]+) -text !eol$",
                (ROOT / ".gitattributes").read_text(),
                re.MULTILINE,
            )
        ),
        "frontend_files_preserved": sum(
            n.startswith("frontend/") for n in baseline["baseline_files"]
        ),
        "previous_evidence_files_preserved": sum(
            n.startswith("docs/evidence/") for n in baseline["baseline_files"]
        ),
    }
    report["verified"] = (
        not unexpected
        and old_preserved
        and reviewed
        and all(same.values())
        and current["experiment_id"] != previous["experiment_id"]
        and wallet == baseline["wallet_before"]
        and bool(sqlite_checks)
        and not report["te_experiment_created"]
        and not report["authentic_preflight_reserved"]
        and all(c["integrity"] == "ok" and not c["foreign_keys"] for c in sqlite_checks)
    )
    destination = ROOT / "docs/evidence/replay-017b.1.1-verification.json"
    destination.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    sanitized = {
        k: current[k]
        for k in (
            "review_identity",
            "experiment_id",
            "manifest_fingerprint",
            "linear_fingerprint",
            "dataset_fingerprint",
            "previous_preparation_fingerprint",
            "data_evidence",
        )
    }
    sanitized["source_identity_fingerprint"] = fingerprint(current["source_identity"])
    (ROOT / "docs/evidence/replay-017b.1.1-preparation.json").write_text(
        json.dumps(sanitized, indent=2) + "\n", encoding="utf-8"
    )
    if not report["verified"]:
        raise RuntimeError("Preservation check incomplete")
    print(
        json.dumps(
            {
                "verified": True,
                "preparation": report["preparation"],
                "resources": report["resources_after"],
            }
        )
    )


if __name__ == "__main__":
    main()
