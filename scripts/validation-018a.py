"""Read-only baseline and recorded controlled checks for Prompt 018.A."""

import hashlib
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
import time
import zipfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/evidence/validation-018a"
CACHE = ROOT / ".cache/validation-018a"
BASE = Path("D:/AI-Dev/audits/017c-20261202")
PYTHON = ROOT / ".venv/Scripts/python.exe"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / (name + ".json")
    if path.exists():
        raise FileExistsError(path)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", "utf-8")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf-8")


def state():
    index = ROOT / ".git/index"
    processes = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            (
                "Get-Process python,pythonw,node,ollama,chrome "
                "-ErrorAction SilentlyContinue | "
                "Select-Object ProcessName,Id | ConvertTo-Json -Compress"
            ),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    return {
        "at": datetime.now(UTC).isoformat(),
        "python": sys.version,
        "platform": platform.platform(),
        "branch": git("branch", "--show-current").strip(),
        "head": git("rev-parse", "HEAD").strip(),
        "backup": git("rev-parse", "backup/before-author-correction").strip(),
        "index_sha256": sha(index.read_bytes()),
        "status": git("status", "--porcelain=v1", "--untracked-files=all").splitlines(),
        "cached_diff": git("diff", "--cached", "--name-status"),
        "disk": {d: shutil.disk_usage(d)._asdict() for d in ("C:/", "D:/")},
        "processes": processes.stdout.strip(),
    }


def protected():
    # Byte reads only: no SQLite connection, checkpoint or write to any real database.
    paths = set()
    for pattern in ("artifacts/**/*", "data/**/*", "docs/evidence/**/*"):
        paths.update(p for p in ROOT.glob(pattern) if p.is_file())
    return {
        str(p.relative_to(ROOT)).replace("\\", "/"): sha(p.read_bytes())
        for p in sorted(paths)
        if not p.is_relative_to(OUT)
    }


def baseline():
    initial = state()
    assert initial["head"] == "30ca85342797df35cf69ab0e1118de0025f4856b"
    assert initial["disk"]["C:/"]["free"] >= 4 * 1024**3
    refs = {
        "btc-trading-agent-review-017c.zip": "95c482fdf6efbe6be445c706d7deb6a25815a3ee007d20fd78738f925117c038",
        "btc-trading-agent-review-017c.inventory.json": "710979e5eeec1f9ae58ce813bfdd308214b1b72ce6777ae6a15778aca423e0f9",
    }
    for name, expected in refs.items():
        assert sha((BASE / name).read_bytes()) == expected
    inv = json.loads(
        (BASE / "btc-trading-agent-review-017c.inventory.json").read_text()
    )
    differences = []
    with zipfile.ZipFile(BASE / "btc-trading-agent-review-017c.zip") as z:
        names = z.namelist()
        assert len(names) == len({n.casefold() for n in names}) == 1504
        assert z.testzip() is None
        assert set(names) == {f["path"] for f in inv["files"]}
        for item in inv["files"]:
            name = item["path"]
            p = Path(name)
            assert not p.is_absolute() and ".." not in p.parts and ":" not in name
            assert not stat.S_ISLNK(z.getinfo(name).external_attr >> 16)
            data = z.read(name)
            assert len(data) == item["bytes"] and sha(data) == item["sha256"]
            if not name.startswith(("audit/", "evidence/")):
                local = ROOT / name
                if not local.is_file() or local.read_bytes() != data:
                    differences.append(name)
        historical = [n for n in names if n.startswith("audit/historical-source/")]
        assert len(historical) == 742
    assert not differences, differences
    save(
        "baseline",
        {
            "state": initial,
            "references": refs,
            "members_verified": 1504,
            "historical_members": 742,
            "root_differences": differences,
            "protected": protected(),
            "inventory": inv["files"],
            "external_approval": "Communicated by responsible in Prompt 018.A; "
            "ChatGPT independent checks are not new Codex executions.",
        },
    )


def run(name, command, cwd=ROOT):
    CACHE.mkdir(parents=True, exist_ok=True)
    env = os.environ | {
        "TEMP": str(CACHE),
        "TMP": str(CACHE),
        "PYTHONDONTWRITEBYTECODE": "1",
        "CUDA_VISIBLE_DEVICES": "",
        "VALIDATION_018A_EVIDENCE": str(OUT),
    }
    start = datetime.now(UTC).isoformat()
    before = time.perf_counter()
    completed = subprocess.run(
        command,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    save(
        "check-" + name,
        {
            "command": list(map(str, command)),
            "cwd": str(cwd),
            "started_at": start,
            "seconds": time.perf_counter() - before,
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        },
    )
    summary = completed.stdout[-1200:].encode("ascii", "backslashreplace").decode()
    print(name, completed.returncode, summary, flush=True)
    return completed.returncode


def finish():
    before = json.loads((OUT / "baseline.json").read_text("utf-8"))
    after = state()
    current = protected()
    changed = [p for p, h in before["protected"].items() if current.get(p) != h]
    assert not changed, changed
    assert after["head"] == before["state"]["head"]
    assert after["backup"] == before["state"]["backup"]
    assert after["index_sha256"] == before["state"]["index_sha256"]
    assert after["disk"]["C:/"]["free"] >= 4 * 1024**3
    save(
        "preservation-after",
        {
            "state": after,
            "protected_count": len(current),
            "changed": changed,
            "all_originals_preserved": True,
        },
    )


def checks():
    commands = [
        ("pip", [str(PYTHON), "-m", "pip", "check"], ROOT),
        ("ruff", [str(PYTHON), "-m", "ruff", "check", "backend", "scripts"], ROOT),
        (
            "format",
            [str(PYTHON), "-m", "ruff", "format", "--check", "backend", "scripts"],
            ROOT,
        ),
        ("frontend-typecheck", ["npm.cmd", "run", "typecheck"], ROOT / "frontend"),
        ("frontend-lint", ["npm.cmd", "run", "lint"], ROOT / "frontend"),
        ("frontend-build", ["npm.cmd", "run", "build"], ROOT / "frontend"),
        (
            "frontend-tests",
            [
                "node",
                "--import",
                "./tests/register.mjs",
                "--test",
                "tests/dashboard.test.mjs",
                "tests/control-revision.test.mjs",
            ],
            ROOT / "frontend",
        ),
    ]
    for name, command, cwd in commands:
        run(name, command, cwd)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if sys.argv[1] == "baseline":
        baseline()
    elif sys.argv[1] == "finish":
        finish()
    elif sys.argv[1] == "checks":
        checks()
    elif sys.argv[1] == "run":
        raise SystemExit(run(sys.argv[2], sys.argv[3:]))
