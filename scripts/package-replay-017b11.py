"""Review bundle from explicit Git inventory; never includes private runtime data."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.replay.authentic import resources

DEST = ROOT.parent / "btc-trading-agent-review-017b.1.1.zip"
INVENTORY = DEST.with_suffix(".inventory.json")
CHECKSUM = DEST.with_suffix(".sha256")


def main():
    for path in (DEST, INVENTORY, CHECKSUM):
        if path.exists():
            raise RuntimeError("Review artifact exists; refusing overwrite")
    if not (ROOT / "docs/replay-017b.1.1-review.md").is_file():
        raise RuntimeError("Review report must exist before packaging")
    verification = json.loads(
        (ROOT / "docs/evidence/replay-017b.1.1-verification.json").read_text("utf-8")
    )
    if not verification["verified"]:
        raise RuntimeError("Offline verification incomplete")
    names = (
        subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            cwd=ROOT,
        )
        .decode()
        .split("\0")
    )
    secrets = [
        os.environ.get(key, "") for key in ("ADMIN_AUTH_SECRET", "LLM_GATEWAY_API_KEY")
    ]
    env_file = ROOT / ".env"
    if env_file.is_file():
        for line in env_file.read_text("utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() in ("ADMIN_AUTH_SECRET", "LLM_GATEWAY_API_KEY"):
                secrets.append(value.strip().strip("\"'"))
    secrets = [v.encode() for v in secrets if len(v) >= 12]
    members = []
    for name in sorted(set(filter(None, names))):
        path = ROOT / name
        parts = Path(name).parts
        lower = name.lower()
        forbidden = any(
            part in (".git", ".venv", "node_modules", "dist", "__pycache__", ".cache")
            for part in parts
        )
        forbidden |= lower.startswith(
            ("data/runtime/", "data/experiments/", "data/replay/")
        )
        forbidden |= path.name.startswith(".env") and path.name != ".env.example"
        forbidden |= path.suffix.lower() in (
            ".sqlite3",
            ".sqlite",
            ".db",
            ".log",
            ".zip",
            ".csv",
            ".parquet",
            ".tmp",
            ".temp",
            ".pem",
            ".key",
        )
        forbidden |= lower.endswith(("-wal", "-shm"))
        if forbidden:
            continue
        if path.is_symlink() or path.resolve() != path.absolute() or not path.is_file():
            raise RuntimeError("Unsafe inventory path")
        data = path.read_bytes()
        if any(secret in data for secret in secrets):
            raise RuntimeError("Known secret found; no bundle created")
        members.append((name, data))
    with ZipFile(DEST, "x", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        for name, data in members:
            archive.writestr(name, data)
    inventory = []
    with ZipFile(DEST) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("ZIP CRC failure")
        for name, data in members:
            info = archive.getinfo(name)
            if archive.read(name) != data or (ROOT / name).read_bytes() != data:
                raise RuntimeError("Review/source byte mismatch")
            inventory.append(
                {
                    "path": name,
                    "bytes": len(data),
                    "compressed_bytes": info.compress_size,
                    "crc32": f"{info.CRC:08x}",
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
            )
    digest = hashlib.sha256(DEST.read_bytes()).hexdigest()
    result = {
        "zip": str(DEST),
        "bytes": DEST.stat().st_size,
        "sha256": digest,
        "entries": len(inventory),
        "crc": "OK",
        "byte_equality": True,
        "known_secret_values_checked": len(secrets),
        "private_databases_and_datasets_excluded": True,
        "inventory": inventory,
        "resources_after_pack": resources(),
    }
    INVENTORY.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    CHECKSUM.write_text(digest + "  " + DEST.name + "\n", encoding="ascii")
    print(
        json.dumps(
            {key: value for key, value in result.items() if key != "inventory"},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
