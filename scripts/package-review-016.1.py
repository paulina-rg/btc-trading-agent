"""Review archive only: explicit destination, exclusions and byte verification."""

import hashlib
import json
import os
import shutil
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT.parent / "btc-trading-agent-review-016.1.zip"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    if TARGET.exists():
        raise RuntimeError("Review archive already exists; previous ZIP preserved")
    if shutil.disk_usage("C:/").free < 4294967296:
        raise RuntimeError("C_STORAGE_BELOW_MINIMUM")
    if not (ROOT / "docs/dashboard-016.1-review.md").is_file():
        raise RuntimeError("Create final review report before packaging")
    certification = json.loads(
        (ROOT / "docs/evidence/dashboard-016.1-final.json").read_text(encoding="utf8")
    )
    if not certification.get("verified"):
        raise RuntimeError("Final checks must pass before packaging")
    raw = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT,
    )
    names = sorted(set(raw.decode("utf8").strip("\0").split("\0")))
    known = [
        os.environ[key].encode()
        for key in ("ADMIN_AUTH_SECRET", "LLM_GATEWAY_API_KEY")
        if os.environ.get(key)
    ]
    inventory = []
    excluded = []
    bad_parts = {
        ".git",
        ".venv",
        "node_modules",
        "dist",
        ".cache",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".codex",
        ".aws",
        ".agents",
    }
    for name in names:
        path = ROOT / name
        parts = Path(name).parts
        forbidden = (
            bool(set(parts) & bad_parts)
            or path.suffix.lower()
            in {
                ".db",
                ".db3",
                ".sqlite",
                ".sqlite3",
                ".zip",
                ".log",
                ".bak",
                ".tmp",
                ".pyc",
            }
            or name.endswith(("-wal", "-shm", "-journal"))
            or path.name == ".env"
            or (path.name.startswith(".env.") and path.name != ".env.example")
            or (parts[0] == "data" and path.name != "README.md")
            or "backup" in path.name.lower()
        )
        if forbidden or not path.is_file():
            excluded.append(name)
            continue
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
            raise RuntimeError("Archive source escapes checkout")
        content = path.read_bytes()
        if any(secret in content for secret in known):
            raise RuntimeError("KNOWN_SECRET_IN_ARCHIVE_SOURCE")
        inventory.append(
            {"path": name, "bytes": len(content), "sha256": digest(content)}
        )
    with zipfile.ZipFile(TARGET, "x", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for entry in inventory:
            content = (ROOT / entry["path"]).read_bytes()
            if digest(content) != entry["sha256"]:
                raise RuntimeError("Source changed during packaging")
            archive.writestr(entry["path"], content)
    with zipfile.ZipFile(TARGET) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("ZIP_CRC_FAILED")
        if set(archive.namelist()) != {entry["path"] for entry in inventory}:
            raise RuntimeError("ZIP_INVENTORY_MISMATCH")
        for entry in inventory:
            content = archive.read(entry["path"])
            if content != (ROOT / entry["path"]).read_bytes():
                raise RuntimeError("ZIP_BYTE_MISMATCH")
            if any(secret in content for secret in known):
                raise RuntimeError("KNOWN_SECRET_IN_ZIP")
    checksum = digest(TARGET.read_bytes())
    report = {
        "archive": TARGET.name,
        "sha256": checksum,
        "crc_ok": True,
        "byte_equality": True,
        "entries": inventory,
        "excluded": excluded,
        "known_environment_secrets_scanned": len(known),
        "secret_scan_scope": "Known process environment secrets; filename exclusions. Browser credentials remained memory-only and no login form was captured.",
        "resources_final": {
            drive: shutil.disk_usage(drive).free for drive in ("C:/", "D:/")
        },
    }
    TARGET.with_suffix(".inventory.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    TARGET.with_suffix(".sha256").write_text(
        checksum + "  " + TARGET.name + "\n", encoding="ascii"
    )
    print(
        json.dumps(
            {
                "path": str(TARGET),
                "sha256": checksum,
                "members": len(inventory),
                "crc_ok": True,
                "byte_equality": True,
            }
        )
    )


if __name__ == "__main__":
    main()
