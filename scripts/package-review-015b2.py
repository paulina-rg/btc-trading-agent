"""Package the authorized versionable tree with byte and CRC verification."""

import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    # Prepare inside the workspace; publishing to the requested sibling path is
    # a separate filesystem operation. Never overwrite an earlier review archive.
    destination = ROOT / ".cache/btc-trading-agent-review-015b.2.zip"
    if not (ROOT / "docs/agent-015b.2-review.md").is_file():
        raise RuntimeError("Review report must precede packaging")
    for candidate in (
        destination,
        destination.with_suffix(".zip.sha256"),
        destination.with_suffix(".zip.inventory.json"),
    ):
        if candidate.exists():
            raise RuntimeError("Review output already exists; no overwrite")
    names = (
        subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            cwd=ROOT,
        )
        .decode()
        .strip("\0")
        .split("\0")
    )
    names = sorted(set(names))
    excluded_parts = {
        ".git",
        ".venv",
        "node_modules",
        "dist",
        "__pycache__",
        ".cache",
        ".pytest_cache",
        ".ruff_cache",
        ".ollama",
    }
    excluded_suffixes = {
        ".sqlite3",
        ".sqlite",
        ".db",
        ".exe",
        ".dll",
        ".zip",
        ".log",
        ".tmp",
        ".temp",
        ".key",
        ".pem",
        ".csv",
        ".gguf",
        ".safetensors",
        ".pyc",
    }
    for name in names:
        path = ROOT / name
        if (
            set(path.relative_to(ROOT).parts) & excluded_parts
            or path.suffix.lower() in excluded_suffixes
            or (path.name.startswith(".env") and path.name != ".env.example")
            or path.name.endswith(("-wal", "-shm"))
            or name.startswith("data/runtime/")
            or path.is_symlink()
            or not path.is_file()
        ):
            raise RuntimeError("Unexpected forbidden file in versionable inventory")
    import runpy

    checker = runpy.run_path(str(ROOT / "scripts/verify-llm-git-reproducibility.py"))
    secret_inventory = checker["check_secret_inventory"](
        {name: (ROOT / name).read_bytes() for name in names}
    )
    with zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in names:
            archive.write(ROOT / name, name)
    with zipfile.ZipFile(destination) as archive:
        if archive.testzip() is not None or archive.namelist() != names:
            raise RuntimeError("Archive CRC or inventory mismatch")
        for name in names:
            if archive.read(name) != (ROOT / name).read_bytes():
                raise RuntimeError("Archive byte comparison mismatch")
    result = {
        "requested_path": str(ROOT.parent / destination.name),
        "prepared_path": str(destination),
        "files": len(names),
        "bytes": destination.stat().st_size,
        "crc": "ok",
        "byte_comparison": "all_equal",
        "secret_inventory": secret_inventory,
        "sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
    }
    (ROOT / ".cache/015b2-package-result.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    destination.with_suffix(".zip.sha256").write_text(
        result["sha256"] + "  " + destination.name + "\n", encoding="utf-8"
    )
    inventory = {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in names
    }
    destination.with_suffix(".zip.inventory.json").write_text(
        json.dumps({"archive": result, "members_sha256": inventory}, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
