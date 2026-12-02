"""Capture final local checks and warning excerpts after mandatory suites finish."""

import hashlib
import json
import runpy
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    evidence = ROOT / "docs/evidence"
    verify = json.loads((evidence / "replay-017a.1-verification.json").read_text())
    scale = json.loads((evidence / "replay-017a.1-scalability.json").read_text())
    if not verify["verified"] or not scale["verified"]:
        raise RuntimeError("Mandatory verification/scale jobs must finish successfully")
    baseline = json.loads((evidence / "replay-017a.1-baseline.json").read_text())[
        "sha256"
    ]
    warnings = {}
    for check in verify["checks"]:
        log = (ROOT / check["log"]).read_text("utf-8", errors="replace")
        start = log.find("warnings summary")
        if start >= 0:
            warnings[check["label"]] = log[start:].splitlines()[:120]
    (evidence / "replay-017a.1-warnings.json").write_text(
        json.dumps(warnings, indent=2) + "\n", encoding="utf-8"
    )

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT).decode().strip()

    diff = subprocess.run(
        ["git", "diff", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    scripts = [str(p.relative_to(ROOT)) for p in ROOT.glob("scripts/*017a1*.py")]
    checks = {}
    for args in (("check", *scripts), ("format", "--check", *scripts)):
        result = subprocess.run(
            [sys.executable, "-m", "ruff", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        checks[args[0]] = {
            "returncode": result.returncode,
            "output": result.stdout + result.stderr,
        }
        if result.returncode:
            raise RuntimeError("Review scripts must satisfy Ruff")
    frozen_zip = ROOT.parent / "btc-trading-agent-review-017a.zip"
    report = {
        "recorded_at": datetime.now(UTC).isoformat(),
        "provenance": "SYNTHETIC_TEST",
        "head": git("rev-parse", "HEAD"),
        "backup": git("rev-parse", "backup/before-author-correction"),
        "staged_paths": git("diff", "--cached", "--name-only").splitlines(),
        "git_diff_check_returncode": diff.returncode,
        "git_diff_check_output": diff.stdout + diff.stderr,
        "operational_database_sha256": sha(ROOT / "data/runtime/agent.sqlite3"),
        "prior_zip_sha256": sha(frozen_zip),
        "modified_relative_to_017a": [
            name for name, digest in baseline.items() if sha(ROOT / name) != digest
        ],
        "new_relative_to_017a": sorted(
            name
            for name in git(
                "ls-files", "--cached", "--others", "--exclude-standard"
            ).splitlines()
            if name not in baseline
        ),
        "review_script_checks": checks,
        "resources_final": runpy.run_path(str(ROOT / "scripts/verify-replay-017a1.py"))[
            "resources"
        ](),
        "no_TE_or_external_inference_or_operational_services": True,
        "no_git_add_commit_push": True,
    }
    assert report["head"] == "9b4c9152fb1e6ccf5eb9c719ad3695abb7ed7e39"
    assert report["backup"] == "2baf983f32506e73fb568d701d967190dbba9085"
    assert not report["staged_paths"] and diff.returncode == 0
    assert report["operational_database_sha256"] == verify["operational_sha256_before"]
    assert (
        report["prior_zip_sha256"]
        == "3599d894c64350e64af6ea62e84edc04a31fb1472d8b3333c4d707c744b6bc06"
    )
    sources = {
        m[p]["runtime_source_fingerprint"]
        for m in scale["measurements"]
        for p in ("first_process", "second_process")
    }
    sys.path.insert(0, str(ROOT / "backend"))
    from app.replay.config import fingerprint

    assert sources == {fingerprint(verify["source_identity"])}
    report["scale_and_verification_source_match"] = True
    (evidence / "replay-017a.1-final-technical.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({k: v for k, v in report.items() if k != "new_relative_to_017a"}))


if __name__ == "__main__":
    main()
