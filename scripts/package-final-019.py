"""Minimal offline preservation checks and full final package, no application runs."""

import ast
import hashlib
import json
import re
import runpy
import shutil
import stat
import subprocess
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/evidence/final-019"
DEST = Path("D:/AI-Dev/audits/019-final-20261202")
P = runpy.run_path(str(ROOT / "scripts/package-replay-017c.py"))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=ROOT).decode().strip()


def verify():
    before = json.loads((OUT / "baseline.json").read_text("utf-8"))
    assert git("rev-parse", "HEAD") == before["head"]
    assert sha((ROOT / ".git/index").read_bytes()) == before["index_sha256"]
    approved_state = json.loads((ROOT / "docs/evidence/validation-018a/baseline.json").read_text("utf-8"))["state"]
    assert git("rev-parse", "backup/before-author-correction") == approved_state["backup"]
    assert git("branch", "--show-current") == approved_state["branch"]
    changes = []
    for name, old_hash in before["files"].items():
        path = ROOT / name
        assert path.is_file(), name
        current = sha(path.read_bytes())
        if current != old_hash:
            assert name.endswith(".md") or name == ".env.example", name
            changes.append({"path": name, "before_sha256": old_hash, "after_sha256": current})
    comparisons = {}
    for location, expected in before["references"].items():
        assert sha(Path(location).read_bytes()) == expected
        with zipfile.ZipFile(location) as archive:
            relevant = [n for n in archive.namelist() if n.startswith(("backend/", "frontend/", "config/", "artifacts/", "scripts/"))]
            differences = [n for n in relevant if not (ROOT / n).is_file() or archive.read(n) != (ROOT / n).read_bytes()]
            assert not differences, differences
            comparisons[location] = {"sha256": expected, "functional_config_artifact_script_members_identical": len(relevant)}
    # Confirm the five-document correction against approved package bytes.
    stages = {}
    for stage in ("018a", "018b"):
        path = Path(f"D:/AI-Dev/audits/{stage}-20261202/btc-trading-agent-review-{stage}.zip")
        with zipfile.ZipFile(path) as archive:
            stages[stage] = {n: sha(archive.read(n)) for n in archive.namelist() if n.endswith(".md")}
    document_delta = sorted(n for n in stages['018b'] if n in stages['018a'] and stages['018a'][n] != stages['018b'][n])
    assert document_delta == ["docs/academic-rubric.md", "docs/decisions.md", "docs/development-status.md", "docs/evaluation-protocol.md", "docs/traceability.md"]
    manifest = json.loads((ROOT / "artifacts/lstm-v1/manifest.json").read_text("utf-8"))
    originals = []
    for entry in manifest["files"]:
        name = entry.get("name", entry.get("filename", entry.get("path")))
        assert sha((ROOT / "artifacts/lstm-v1" / name).read_bytes()) == entry["sha256"]
        originals.append({"name": name, "sha256": entry["sha256"]})
    env = (ROOT / ".env.example").read_text("utf-8")
    assert not re.search(r"^(ADMIN_AUTH_SECRET|LLM_GATEWAY_API_KEY)=.+$", env, re.M)
    assert "AUTH_ENABLED=false" in env
    ignored = subprocess.run(["git", "check-ignore", "--no-index", ".env", "data/runtime/agent.sqlite3", "frontend/node_modules/x", ".venv/x"], cwd=ROOT, capture_output=True, text=True)
    assert ignored.returncode == 0 and len(ignored.stdout.splitlines()) == 4
    changed_names = [x["path"] for x in changes]
    new_docs = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "docs").glob("final-*.md"))
    links = []
    for name in sorted(set(changed_names + new_docs)):
        if not name.endswith(".md"):
            continue
        path = ROOT / name
        content = path.read_text("utf-8")
        targets = re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", content)
        targets += re.findall(r'<img\s+[^>]*src="([^"]+)"', content)
        for target in targets:
            if "://" in target or target.startswith(("#", "mailto:")):
                continue
            target = target.split("#", 1)[0].strip("<>")
            if not target:
                continue
            resolved = (path.parent / target).resolve()
            assert resolved.is_relative_to(ROOT), (name, target)
            assert resolved.is_file() or resolved == OUT / "verification.json", (name, target)
            links.append({"document": name, "target": resolved.relative_to(ROOT).as_posix()})
    diff = subprocess.run(["git", "diff", "--check"], cwd=ROOT, capture_output=True, text=True)
    assert diff.returncode == 0, diff.stdout + diff.stderr
    python_syntax = []
    for name in ("scripts/consolidate-final-019.py", "scripts/package-final-019.py"):
        ast.parse((ROOT / name).read_text("utf-8"), filename=name)
        python_syntax.append(name)
    workflow = (ROOT / ".github/workflows/ci.yml").read_text("utf-8")
    assert "windows-latest" in workflow and "npm.cmd ci" in workflow and "compileall" in workflow
    for name in ("typecheck", "lint", "build"):
        assert f"npm.cmd run {name}" in workflow
    assert not any(word in workflow.lower() for word in ("secrets.", "ollama", "mexc"))
    v = json.loads((OUT / "versions.json").read_text("utf-8"))
    v["git_installed"] = git("--version")
    v["backend_installed"]["pandas"] = "not installed in runtime; not declared"
    (OUT / "versions.json").write_text(json.dumps(v, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    resources = {d: shutil.disk_usage(d)._asdict() for d in ("C:/", "D:/")}
    assert resources["C:/"]["free"] >= 4 * 1024**3
    report = {
        "at_utc": datetime.now(UTC).isoformat(), "stage": "018.C/D + 019; pending external audit",
        "approved_package_comparison": comparisons, "functional_changes": [],
        "all_preexisting_files_preserved_except_authorized_document_edits": True,
        "modified_baseline_documents": changes, "five_document_018b_correction": document_delta,
        "frozen_artifacts_verified": originals,
        "env_example_empty_secrets": True, "gitignore_checks": ignored.stdout.splitlines(),
        "links": links, "link_scope": "Local file existence including HTML images; remote URLs and anchor fragments not validated",
        "screenshots_reviewed": "All seven README images visually inspected; authentic and controlled explicitly labelled; no visible credentials/private secrets; no login capture found",
        "diff_check": {"exit_code": diff.returncode, "stdout": diff.stdout, "stderr": diff.stderr},
        "new_python_syntax_ast": python_syntax,
        "workflow_review": "Manual YAML structure and static command/permission checks; no YAML/actionlint installed, no runner execution, no local installs",
        "ci": "CONFIGURED_PENDING_REMOTE_EXECUTION; reuse 018.A successful local build; Python syntax is not backend functional testing",
        "head": git("rev-parse", "HEAD"), "index_sha256": sha((ROOT / ".git/index").read_bytes()),
        "branch": git("branch", "--show-current"), "backup_ref": git("rev-parse", "backup/before-author-correction"),
        "status": git("status", "--short"), "disks_after_verification": resources,
        "not_performed": ["services", "new inference", "MEXC connections", "TE evaluation", "training", "suites", "local build", "dependencies installation", "git writes", "academic demo"],
    }
    (OUT / "verification.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"functional_changes": 0, "artifacts": len(originals), "links_checked": len(links), "diff_check": 0, "disks": resources}))


def package():
    report = json.loads((OUT / "verification.json").read_text("utf-8"))
    assert report["functional_changes"] == []
    assert shutil.disk_usage("C:/").free >= 4 * 1024**3
    zip_path = DEST / "btc-trading-agent-final.zip"
    inventory_path = DEST / "btc-trading-agent-final.inventory.json"
    assert not zip_path.exists() and not inventory_path.exists(), "Do not overwrite final artifacts"
    secrets = P["known_secrets"]()
    current = {n: P["checked_bytes"](ROOT, n, secrets) for n in P["members"]()}
    assert ".github/workflows/ci.yml" in current and ".env.example" in current
    for link in report["links"]:
        assert link["target"] in current, link
    assert len(current) == len({n.casefold() for n in current})
    for name in current:
        assert not Path(name).is_absolute() and ".." not in Path(name).parts and ":" not in name
        assert not any(part.lower() in ("backup", "backups") for part in Path(name).parts)
    DEST.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(current.items()):
            archive.writestr(name, data)
    records = []
    with zipfile.ZipFile(zip_path) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == set(current)
        for entry in archive.infolist():
            assert not stat.S_ISLNK(entry.external_attr >> 16)
            data = archive.read(entry.filename)
            assert data == current[entry.filename] and len(data) == entry.file_size
            records.append({"path": entry.filename, "bytes": len(data), "sha256": sha(data), "crc32": f"{entry.CRC:08x}"})
    inventory = {
        "zip": str(zip_path), "bytes": zip_path.stat().st_size, "sha256": sha(zip_path.read_bytes()),
        "entries": len(records), "files": records, "crc": "OK", "duplicates": 0,
        "paths_sizes_hashes_verified": True, "all_document_links_and_readme_images_included": True,
        "functional_sources_preserved": True, "incremental": False,
        "external_historical_references": report["approved_package_comparison"],
        "historical_raw_results_zip_sha256_reported": "3e637392e49d025103104e1ed926aa79921d4cbe27dc48cd0ff89ca048255599",
        "excluded": "secrets, real env, SQLite/private backups, git, caches, venv, node_modules, logs, full Ollama models, full raw historical packages",
        "secret_scan": "Known process/env secret values and inherited credential markers; images visually reviewed; not universal proof",
        "disk_after_package": {d: shutil.disk_usage(d)._asdict() for d in ("C:/", "D:/")},
        "final_head": git("rev-parse", "HEAD"), "final_index_sha256": sha((ROOT / ".git/index").read_bytes()),
        "final_git_status": git("status", "--short"),
    }
    assert inventory["disk_after_package"]["C:/"]["free"] >= 4 * 1024**3
    with inventory_path.open("x", encoding="utf-8") as handle:
        json.dump(inventory, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    summary = {"zip": {"path": str(zip_path), "bytes": zip_path.stat().st_size, "sha256": inventory["sha256"]},
               "inventory": {"path": str(inventory_path), "bytes": inventory_path.stat().st_size, "sha256": sha(inventory_path.read_bytes())}}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    if sys.argv[1:] == ["package"]:
        package()
    elif sys.argv[1:] == ["verify"]:
        verify()
    else:
        raise SystemExit("Use verify or package; no services or application tests are run")
