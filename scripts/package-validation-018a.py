"""Package current 018.A sources; reference verified 017.C historical tree externally."""

import json
import re
import runpy
import shutil
import stat
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V = runpy.run_path(str(ROOT / "scripts/validation-018a.py"))
P = runpy.run_path(str(ROOT / "scripts/package-replay-017c.py"))
OUT, sha, save = (V[k] for k in ("OUT", "sha", "save"))
DEST = Path("D:/AI-Dev/audits/018a-20261202")


def controls():
    # Reserve this generated report so its own documented link can be checked.
    # No prior result may be replaced. Final contents are written after assertions.
    control_path = OUT / "final-controls.json"
    with control_path.open("x", encoding="utf-8") as handle:
        handle.write('{"status":"IN_PROGRESS"}\n')
    before = json.loads((OUT / "baseline.json").read_text("utf-8"))
    protected_sources = []
    changes = []
    for entry in before["inventory"]:
        name = entry["path"]
        if name.startswith("audit/"):
            continue
        current = ROOT / name
        if not current.is_file() or sha(current.read_bytes()) != entry["sha256"]:
            changes.append(name)
        elif name.startswith(("backend/", "frontend/", "config/", "artifacts/")):
            protected_sources.append(name)
    assert all(n.endswith(".md") for n in changes), changes
    names = [
        "README.md",
        *changes,
        "docs/validation-018a-review.md",
        "docs/evidence/validation-018a/coverage-plan.md",
    ]
    missing = []
    count = 0
    for name in sorted(set(names)):
        path = ROOT / name
        for target in re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", path.read_text("utf-8")):
            if "://" in target or target.startswith(("#", "mailto:")):
                continue
            relative = target.split("#", 1)[0].strip("<>")
            if relative:
                count += 1
                if not (path.parent / relative).exists():
                    missing.append([name, target])
    result = subprocess.run(
        ["git", "--no-optional-locks", "diff", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert not missing and result.returncode == 0
    control_path.write_text(
        json.dumps(
            {
                "approved_sources_unchanged": protected_sources,
                "changed_approved_members": changes,
                "local_links_checked": count,
                "missing_links": missing,
                "link_scope": "Local files, not remote URLs or anchors",
                "git_diff_check": {
                    "returncode": result.returncode,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                },
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        "utf-8",
    )


def package():
    zip_path = DEST / "btc-trading-agent-review-018a.zip"
    inventory_path = DEST / "btc-trading-agent-review-018a.inventory.json"
    assert not zip_path.exists() and not inventory_path.exists()
    assert shutil.disk_usage("C:/").free >= 4 * 1024**3
    before = json.loads((OUT / "baseline.json").read_text("utf-8"))
    for name, expected in before["references"].items():
        assert sha((V["BASE"] / name).read_bytes()) == expected
    assert json.loads((OUT / "preservation-after.json").read_text())[
        "all_originals_preserved"
    ]
    secrets = P["known_secrets"]()
    current = {n: P["checked_bytes"](ROOT, n, secrets) for n in P["members"]()}
    assert ".env.example" in current
    old = {
        x["path"]: x for x in before["inventory"] if not x["path"].startswith("audit/")
    }
    differences = {
        "reference": before["references"],
        "historical_source": "742 members remain in approved external 017.C ZIP "
        "under audit/historical-source/, not duplicated in 018.A",
        "added": sorted(
            (current.keys() - old.keys())
            | {
                "docs/evidence/validation-018a/final-controls.json",
                "docs/evidence/validation-018a/package-differences.json",
            }
        ),
        "removed": sorted(old.keys() - current.keys()),
        "modified": [
            {
                "path": n,
                "before_sha256": old[n]["sha256"],
                "after_sha256": sha(current[n]),
            }
            for n in sorted(current.keys() & old.keys())
            if sha(current[n]) != old[n]["sha256"]
        ],
        "identical": sum(
            sha(current[n]) == old[n]["sha256"] for n in current.keys() & old.keys()
        ),
    }
    save("package-differences", differences)
    controls()
    control_name = "docs/evidence/validation-018a/final-controls.json"
    current[control_name] = (ROOT / control_name).read_bytes()
    name = "docs/evidence/validation-018a/package-differences.json"
    current[name] = (ROOT / name).read_bytes()
    assert len(current) == len({n.casefold() for n in current})
    for name in current:
        path = Path(name)
        assert not path.is_absolute() and ".." not in path.parts and ":" not in name
    DEST.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(current.items()):
            archive.writestr(name, data)
    records = []
    with zipfile.ZipFile(zip_path) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == set(current)
        for info in archive.infolist():
            assert not stat.S_ISLNK(info.external_attr >> 16)
            data = archive.read(info.filename)
            assert data == current[info.filename] and len(data) == info.file_size
            records.append(
                {"path": info.filename, "bytes": len(data), "sha256": sha(data)}
            )
    report = {
        "zip": str(zip_path),
        "bytes": zip_path.stat().st_size,
        "sha256": sha(zip_path.read_bytes()),
        "entries": len(records),
        "files": records,
        "crc": "OK",
        "duplicates": 0,
        "paths_links_sizes_hashes_verified": True,
        "exclusions": "Operational/historical databases, data/, caches, environments, "
        "node_modules, .git, secrets, logs, full Ollama models; "
        "same allow rules and credential-marker scan as approved 017.C packager",
        "known_secret_values_checked": len(secrets),
        "external_sources_required": before["references"],
        "secret_scan_limit": "Known secrets and markers only, not universal proof",
        "disk_after": {d: shutil.disk_usage(d)._asdict() for d in ("C:/", "D:/")},
    }
    with inventory_path.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(
        json.dumps(
            {
                "zip": {
                    "path": str(zip_path),
                    "bytes": report["bytes"],
                    "sha256": report["sha256"],
                },
                "inventory": {
                    "path": str(inventory_path),
                    "bytes": inventory_path.stat().st_size,
                    "sha256": sha(inventory_path.read_bytes()),
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    import sys

    {"controls": controls, "package": package}[sys.argv[1]]()
