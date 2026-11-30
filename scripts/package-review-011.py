"""Paquete versionable autorizado; sin secretos, cachÃ©s, bases ni pesos Ollama."""

import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT.parent / "btc-trading-agent-review-011.zip"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stage",
        choices=("011", "011.1", "011.2", "011.3", "011.4", "011.5", "011.6", "011.7"),
        default="011",
    )
    args = parser.parse_args()
    destination = ROOT.parent / f"btc-trading-agent-review-{args.stage}.zip"
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    names = sorted(set(result.stdout.decode("utf-8").strip("\0").split("\0")))
    selected = []
    forbidden_parts = {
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
    forbidden_suffixes = {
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
    }
    for name in names:
        path = ROOT / name
        if (
            set(path.relative_to(ROOT).parts) & forbidden_parts
            or path.suffix.lower() in forbidden_suffixes
            or (path.name.startswith(".env") and path.name != ".env.example")
            or path.name.endswith(("-wal", "-shm"))
            or name.startswith("data/runtime/")
        ):
            raise RuntimeError("Unexpected excluded file in versionable inventory")
        if path.is_symlink() or not path.is_file():
            raise RuntimeError("Expected regular file")
        selected.append((name, path))
    with zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, path in selected:
            archive.write(path, name)
    with zipfile.ZipFile(destination) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("CRC mismatch")
        if archive.namelist() != [name for name, _ in selected]:
            raise RuntimeError("Inventory mismatch")
        for name, path in selected:
            if archive.read(name) != path.read_bytes():
                raise RuntimeError("Byte comparison mismatch")
    print(
        json.dumps(
            {
                "path": str(destination),
                "files": len(selected),
                "bytes": destination.stat().st_size,
                "crc": "ok",
                "byte_comparison": "all_equal",
                "sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
