"""Record official Windows checks once, stopping after an unexpected failure."""

import argparse
import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/evidence/replay-017c"


def main(static_only=False):
    checks = [
        ("f01", ["-m", "pytest", "tests/unit/test_replay_provenance.py", "-q"]),
        (
            "replay",
            ["-m", "pytest", "tests/unit", "-k", "replay and not provenance", "-q"],
        ),
        ("backend", ["-m", "pytest", "-q"]),
        ("pip", ["-m", "pip", "check"]),
        (
            "ruff",
            [
                "-m",
                "ruff",
                "check",
                ".",
                "../scripts/consolidate-replay-017c.py",
                "../scripts/audit-replay-017c-history.py",
                "../scripts/check-replay-017c.py",
                "../scripts/package-replay-017c.py",
            ],
        ),
        (
            "format",
            [
                "-m",
                "ruff",
                "format",
                "--check",
                ".",
                "../scripts/consolidate-replay-017c.py",
                "../scripts/audit-replay-017c-history.py",
                "../scripts/check-replay-017c.py",
                "../scripts/package-replay-017c.py",
            ],
        ),
    ]
    if static_only:
        checks = checks[-2:]
    environment = dict(os.environ)
    temp = ROOT / ".cache/replay-017c/test-temp"
    temp.mkdir(exist_ok=True)
    environment.update(TEMP=str(temp), TMP=str(temp), PYTHONIOENCODING="utf-8")
    for name, arguments in checks:
        target = EVIDENCE / f"check-{name}.json"
        if target.exists():
            raise ValueError(f"Check already recorded: {name}")
        started = perf_counter()
        result = subprocess.run(
            [sys.executable, *arguments],
            check=False,
            cwd=ROOT / "backend",
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
        )
        evidence = {
            "command": [sys.executable, *arguments],
            "cwd": str(ROOT / "backend"),
            "at": datetime.now(UTC).isoformat(),
            "seconds": perf_counter() - started,
            "exit_code": result.returncode,
            "output": result.stdout,
            "temp_on_d": str(temp),
        }
        with target.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps(evidence, indent=2) + "\n")
        print(
            name,
            result.returncode,
            evidence["seconds"],
            result.stdout[-1600:],
            flush=True,
        )
        if result.returncode:
            sys.exit(result.returncode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--static-only", action="store_true")
    main(static_only=parser.parse_args().static_only)
