"""Parent waits for full backend Python exit before separate recovery process."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    worker = subprocess.run(
        [sys.executable, str(ROOT / "scripts/real-agent-015b1.py")],
        cwd=ROOT,
        check=False,
    )
    reports = sorted((ROOT / "docs/evidence").glob("agent-015b.1-real-check-*.json"))
    if not reports:
        return worker.returncode or 1
    report = json.loads(reports[-1].read_text(encoding="utf-8"))
    if "D" not in report["phases"]:
        return worker.returncode or 1
    # The first Python process has exited, releasing all its memory/contexts.
    recovery = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/recover-agent-015b1.py"),
            str(reports[-1]),
        ],
        cwd=ROOT,
        check=False,
    )
    return worker.returncode or recovery.returncode


if __name__ == "__main__":
    raise SystemExit(main())
