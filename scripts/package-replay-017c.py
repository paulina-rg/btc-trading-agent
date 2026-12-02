"""Package reviewed source and historical code, excluding private runtime data."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HISTORICAL = ROOT / ".cache/replay-017c/historical-source"
DEST = Path("D:/AI-Dev/audits/017c-20261202")
ZIP = DEST / "btc-trading-agent-review-017c.zip"
INVENTORY = DEST / "btc-trading-agent-review-017c.inventory.json"
EVIDENCE = ROOT / "docs/evidence/replay-017c"
HISTORICAL_ADMIN = {
    "audit-017b.2/administrative-evidence/" + name
    for name in (
        "preflight-authorization-017b.1.2.local.json",
        "preflight-authorization-017b.1.3.local.json",
        "resolution-017b.1.2.local.json",
        "te-authorization-017b.1.2.local.json",
        "te-authorization-017b.1.3.local.json",
    )
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def allowed(name):
    path = Path(name)
    if any(
        p.lower()
        in (
            ".git",
            ".venv",
            "venv",
            "node_modules",
            "__pycache__",
            ".cache",
            ".pytest_cache",
            ".ruff_cache",
            "dist",
            "build",
            ".ollama",
        )
        for p in path.parts
    ):
        return False
    if name.startswith(("data/", ".aws/", ".codex/", ".agents/")):
        return False
    if path.name.startswith(".env") and path.name != ".env.example":
        return False
    if name.lower().endswith(("-wal", "-shm", ".local.json")):
        return False
    if path.suffix.lower() in (
        ".db",
        ".sqlite",
        ".sqlite3",
        ".log",
        ".zip",
        ".tmp",
        ".temp",
        ".key",
        ".pem",
        ".pyc",
        ".parquet",
    ):
        return False
    return not (
        path.suffix.lower() == ".csv"
        and not name.startswith("docs/evidence/replay-017b.3/")
    )


def members():
    names = (
        subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            cwd=ROOT,
        )
        .decode()
        .split("\0")
    )
    return sorted({n for n in names if n and allowed(n)})


def known_secrets():
    values = [
        os.environ.get(k, "") for k in ("ADMIN_AUTH_SECRET", "LLM_GATEWAY_API_KEY")
    ]
    private = ROOT / ".env"
    if private.is_file():
        for line in private.read_text("utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() in ("ADMIN_AUTH_SECRET", "LLM_GATEWAY_API_KEY"):
                values.append(value.strip().strip("\"'"))
    return [v.encode() for v in values if len(v) >= 12]


def checked_bytes(base, name, secrets):
    path = base / name
    if path.is_symlink() or path.resolve() != path.absolute() or not path.is_file():
        raise ValueError("Linked or missing package source")
    data = path.read_bytes()
    if any(v in data for v in secrets):
        raise ValueError(f"Known secret in {name}")
    if re.search(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", data):
        raise ValueError(f"Private key in {name}")
    for pattern in (
        rb"\bgh[pousr]_[A-Za-z0-9]{36,}\b",
        rb"\bgithub_pat_[A-Za-z0-9_]{50,}\b",
        rb"\bsk-proj-[A-Za-z0-9_-]{40,}\b",
        rb"\bAKIA[0-9A-Z]{16}\b",
    ):
        if re.search(pattern, data):
            raise ValueError(f"Credential marker in {name}")
    return data


def main():
    if ZIP.exists() or INVENTORY.exists():
        raise ValueError("Final deliverables already exist; no overwrite")
    for name in ("f01", "replay", "backend", "pip", "ruff", "format"):
        if json.loads((EVIDENCE / f"check-{name}.json").read_bytes())["exit_code"]:
            raise ValueError("Required check failed")
    if not json.loads((EVIDENCE / "preservation-after.json").read_bytes())[
        "originals_equal_before"
    ]:
        raise ValueError("Preservation missing")
    if not json.loads((EVIDENCE / "final-controls.json").read_bytes())[
        "all_controls_passed"
    ]:
        raise ValueError("Final controls missing")
    if shutil.disk_usage("C:/").free < 4 * 1024**3:
        raise ValueError("C below 4 GiB")
    secrets = known_secrets()
    current = {name: checked_bytes(ROOT, name, secrets) for name in members()}
    if ".env.example" not in current:
        raise ValueError("Example template missing")
    for key in ("ADMIN_AUTH_SECRET", "LLM_GATEWAY_API_KEY"):
        if re.search(rf"^{key}=(.+)$", current[".env.example"].decode(), re.MULTILINE):
            raise ValueError("Nonempty secret in template")
    historical = {}
    # Full approved review-source inventory; never includes the results SQLite.
    for path in sorted(HISTORICAL.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            name = path.relative_to(HISTORICAL).as_posix()
            # Only these five already-approved administrative evidence members;
            # never runtime configuration, secrets or newly issued authorization.
            if not allowed(name) and name not in HISTORICAL_ADMIN:
                raise ValueError(f"Forbidden historical review member: {name}")
            historical[name] = checked_bytes(HISTORICAL, name, secrets)
    # Python can create ignored pycache files; select exact approved inventory.
    approved = json.loads(
        Path(
            "D:/AI-Dev/audits/017b.2-20261202-final/btc-trading-agent-review-017b.2.inventory.json"
        ).read_bytes()
    )
    if set(historical) != {r["path"] for r in approved["files"]}:
        raise ValueError("Historical source inventory mismatch")
    for entry in approved["files"]:
        if digest(historical[entry["path"]]) != entry["sha256"]:
            raise ValueError("Historical source hash mismatch")
    diff_name = "docs/evidence/replay-017c/package-differences.json"
    diff = {
        "reference_zip_sha256": (
            "91d535a3ab1ebd9a87bb4d2843d2ecbcb14d40e141c3b9bd119d8c0b3d83077b"
        ),
        "added": sorted((current.keys() - historical.keys()) | {diff_name}),
        "absent_from_current_package": sorted(historical.keys() - current.keys()),
        "modified": [
            {
                "path": name,
                "before_sha256": digest(historical[name]),
                "after_sha256": digest(current[name]),
            }
            for name in sorted(current.keys() & historical.keys())
            if current[name] != historical[name]
        ],
        "identical": sum(
            current[n] == historical[n] for n in current.keys() & historical.keys()
        ),
        "note": (
            "Comparison of package bytes, not a Git diff; "
            "preserves preexisting working-tree changes"
        ),
    }
    data = (json.dumps(diff, ensure_ascii=False, indent=2) + "\n").encode()
    with (ROOT / diff_name).open("xb") as handle:
        handle.write(data)
    current[diff_name] = data
    payload = current | {
        "audit/historical-source/" + n: b for n, b in historical.items()
    }
    if len(payload) != len({n.casefold() for n in payload}):
        raise ValueError("Duplicate package name")
    DEST.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(
        ZIP, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as archive:
        for name, data in sorted(payload.items()):
            archive.writestr(name, data)
    records = []
    with zipfile.ZipFile(ZIP) as archive:
        if archive.testzip() is not None or set(archive.namelist()) != set(payload):
            raise ValueError("Final CRC/membership mismatch")
        for name, expected in sorted(payload.items()):
            actual = archive.read(name)
            if actual != expected or archive.getinfo(name).file_size != len(expected):
                raise ValueError("Final size/bytes/hash mismatch")
            records.append(
                {"path": name, "bytes": len(actual), "sha256": digest(actual)}
            )
    result = {
        "zip": str(ZIP),
        "bytes": ZIP.stat().st_size,
        "sha256": digest(ZIP.read_bytes()),
        "entries": len(records),
        "crc": "OK",
        "all_member_sizes_and_hashes_verified": True,
        "duplicate_members": 0,
        "known_secret_values_checked": len(secrets),
        "private_keys_scan": "passed",
        "common_credential_markers_scan": "passed",
        "forbidden_paths_checked": True,
        "secret_scan_scope": (
            "Known local server secrets + private-key markers + explicit path/type "
            "allow rules; not a proof of absence of every possible secret"
        ),
        "historical_source_members": len(historical),
        "files": records,
        "resources_after": {d: shutil.disk_usage(d).free for d in ("C:/", "D:/")},
    }
    with INVENTORY.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(
        json.dumps(
            {
                "zip": {
                    "path": str(ZIP),
                    "bytes": ZIP.stat().st_size,
                    "sha256": result["sha256"],
                },
                "inventory": {
                    "path": str(INVENTORY),
                    "bytes": INVENTORY.stat().st_size,
                    "sha256": digest(INVENTORY.read_bytes()),
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
