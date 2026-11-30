"""Offline index checkout certification; never starts Ollama or changes the index."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args, input_data=None):
    return subprocess.check_output(
        ["git", *args], cwd=ROOT, input=input_data, stderr=subprocess.PIPE
    )


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def index_blobs():
    entries = []
    for row in git("ls-files", "--stage", "-z").split(b"\0"):
        if not row:
            continue
        metadata, name = row.split(b"\t", 1)
        mode, oid, stage = metadata.split()
        if stage != b"0" or mode == b"120000":
            raise ValueError("Unmerged index or symlink is not certifiable")
        entries.append((name.decode("utf-8"), oid))
    stream = git(
        "cat-file", "--batch", input_data=b"\n".join(o for _, o in entries) + b"\n"
    )
    offset, blobs = 0, {}
    for name, expected_oid in entries:
        end = stream.index(b"\n", offset)
        oid, kind, size = stream[offset:end].split()
        if oid != expected_oid or kind != b"blob":
            raise ValueError("Unexpected Git object")
        offset = end + 1
        count = int(size)
        blobs[name] = stream[offset : offset + count]
        offset += count + 1
    return blobs


def protection_inventory(blobs):
    protected = []
    for line in blobs[".gitattributes"].decode("utf-8-sig").splitlines():
        match = re.fullmatch(r"/([^\s]+) -text !eol", line)
        if match:
            protected.append(match[1])
    if len(protected) != len(set(protected)):
        raise ValueError("Duplicate byte-protection rules")
    return sorted(protected)


def check_secret_inventory(blobs):
    forbidden_parts = {".git", ".venv", ".cache", "node_modules", "__pycache__"}
    forbidden_suffixes = {
        ".exe",
        ".dll",
        ".msi",
        ".zip",
        ".gguf",
        ".safetensors",
        ".db",
        ".sqlite",
        ".sqlite3",
        ".log",
        ".key",
        ".pem",
    }
    patterns = [
        rb"sk-[A-Za-z0-9]{24,}",
        rb"gh[pousr]_[A-Za-z0-9]{24,}",
        rb"AKIA[0-9A-Z]{16}",
        rb"-----BEGIN(?: RSA)? PRIVATE KEY-----",
    ]
    for name, raw in blobs.items():
        path = Path(name)
        if (
            set(path.parts) & forbidden_parts
            or path.suffix.lower() in forbidden_suffixes
            or (path.name.startswith(".env") and path.name != ".env.example")
            or path.name.endswith(("-wal", "-shm"))
        ):
            raise ValueError(f"Excluded index path: {name}")
        if path.suffix not in (".pt", ".joblib") and any(
            re.search(pattern, raw) for pattern in patterns
        ):
            raise ValueError(f"Possible secret pattern in {name}; contents not printed")
    return {
        "excluded_paths": 0,
        "known_secret_patterns": 0,
        "scope": "Index path inventory and known token/private-key patterns; combined with manual scoped diff review, not a universal secret detector.",
    }


def historical_references(blobs):
    references = []

    def walk(value, source):
        if isinstance(value, dict):
            for key, item in value.items():
                if (
                    key in blobs
                    and "/" in key
                    and isinstance(item, str)
                    and re.fullmatch(r"[0-9a-f]{64}", item)
                ):
                    record = {
                        "manifest": source,
                        "path": key,
                        "expected_sha256": item,
                        "current_sha256": sha(blobs[key]),
                    }
                    if record["current_sha256"] == item:
                        record["classification"] = "current_match"
                    else:
                        stage = re.search(r"llm-(011(?:\.\d+)?)-", source)
                        archive = (
                            ROOT.parent / f"btc-trading-agent-review-{stage[1]}.zip"
                        )
                        if not archive.is_file():
                            raise ValueError(
                                "Historical archive unavailable for changed source"
                            )
                        with zipfile.ZipFile(archive) as saved:
                            if sha(saved.read(key)) != item:
                                raise ValueError(
                                    "Historical source hash not found in its archive"
                                )
                        record["classification"] = (
                            "legitimate_historical_version_verified_in_zip"
                        )
                        record["archive"] = archive.name
                    references.append(record)
                walk(item, source)
        elif isinstance(value, list):
            for item in value:
                walk(item, source)

    for name, raw in blobs.items():
        if name.startswith("docs/evidence/llm-") and name.endswith(".json"):
            walk(json.loads(raw.decode("utf-8-sig")), name)
    return references


def hash_links(blobs):
    hashes = {}
    for name, raw in blobs.items():
        hashes.setdefault(sha(raw), []).append(name)
    links = []

    def walk(value, source):
        if isinstance(value, dict):
            for key, item in value.items():
                if key in ("source_sha256", "rubric_sha256"):
                    targets = hashes.get(item, [])
                    if not targets:
                        raise ValueError(f"Unresolved SHA reference in {source}: {key}")
                    links.append(
                        {
                            "source": source,
                            "field": key,
                            "sha256": item,
                            "targets": targets,
                        }
                    )
                walk(item, source)
        elif isinstance(value, list):
            for item in value:
                walk(item, source)

    for name, raw in blobs.items():
        if name.startswith("docs/evidence/llm-") and name.endswith(".json"):
            walk(json.loads(raw.decode("utf-8-sig")), name)
    return links


def certify(snapshot):
    blobs = index_blobs()
    protected = protection_inventory(blobs)
    if not snapshot.is_absolute() or snapshot.drive.lower() != "d:":
        raise ValueError("Snapshot must be an absolute D: directory")
    if snapshot.exists():
        raise ValueError("Use a fresh snapshot directory; no deletion or overwrite")
    if ROOT not in snapshot.parents or ".cache" not in snapshot.parts:
        raise ValueError("Snapshot must be isolated under this workspace .cache")
    snapshot.mkdir(parents=True)
    git(
        "-c",
        "core.autocrlf=true",
        "checkout-index",
        "--all",
        f"--prefix={snapshot.as_posix()}/",
    )
    for name in protected:
        if name not in blobs or (snapshot / name).read_bytes() != blobs[name]:
            raise ValueError(f"Index/checkout mismatch for protected {name}")
        if (ROOT / name).read_bytes() != blobs[name]:
            raise ValueError(f"Working tree/index mismatch for protected {name}")
    experiment = read_json(snapshot / "docs/evidence/llm-011.7-experiment.json")
    pins = experiment["frozen_files_sha256"]
    if len(pins) != 12:
        raise ValueError("Expected exactly 12 current experimental hashes")
    for name, digest in pins.items():
        if sha((snapshot / name).read_bytes()) != digest:
            raise ValueError(f"Current experimental pin failed: {name}")
    historical = historical_references(blobs)
    links = hash_links(blobs)
    manifest = read_json(snapshot / "artifacts/lstm-v1/manifest.json")
    artifacts = {}
    for entry in manifest["files"]:
        name = f"artifacts/lstm-v1/{entry['name']}"
        if sha((snapshot / name).read_bytes()) != entry["sha256"]:
            raise ValueError(f"Original LSTM artifact mismatch: {name}")
        artifacts[name] = entry["sha256"]
    # Find the approved parity fixture by the forecasting contract, not a guessed name.
    from importlib.util import module_from_spec, spec_from_file_location

    spec = spec_from_file_location(
        "snapshot_forecast_config", snapshot / "backend/app/forecasting/config.py"
    )
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    if {entry["name"]: entry["sha256"] for entry in manifest["files"]} != module.HASHES:
        raise ValueError("LSTM manifest disagrees with independent approved anchors")
    fixture = Path(module.FIXTURE)
    if sha(fixture.read_bytes()) != module.FIXTURE_HASH:
        raise ValueError("Parity fixture hash mismatch")
    parity = fixture.relative_to(snapshot).as_posix()
    environment = os.environ.copy()
    environment.update(
        PYTHONPATH=str(snapshot / "backend"),
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONNOUSERSITE="1",
    )
    evaluations = []
    for suite in ("compatibility", "known", "new"):
        args = [
            sys.executable,
            "-m",
            "app.llm.diagnostics",
            "--methodology",
            "011.7",
            "--assess",
            f"../docs/evidence/llm-011.7-{suite}.json",
            "--review",
            f"../docs/evidence/llm-011.7-{suite}-review.json",
        ]
        result = subprocess.run(
            args,
            check=False,
            cwd=snapshot / "backend",
            env=environment,
            capture_output=True,
            text=True,
            timeout=60,
        )
        evaluations.append(
            {
                "suite": suite,
                "exit_code": result.returncode,
                "stdout": result.stdout.strip(),
                "stderr": result.stderr.strip(),
            }
        )
        if result.returncode:
            raise ValueError(f"Saved evaluator failed in index copy: {suite}")
    return {
        "index_paths": sorted(blobs),
        "index_file_count": len(blobs),
        "protected_paths": protected,
        "protected_count": len(protected),
        "protected_sha256": {n: sha(blobs[n]) for n in protected},
        "checkout_core_autocrlf_process_override": "true; no Git config modified",
        "current_experiment_hashes": pins,
        "current_experiment_hashes_passed": 12,
        "historical_path_references": historical,
        "source_and_rubric_links": links,
        "lstms": artifacts,
        "parity_fixture": {"path": parity, "sha256": module.FIXTURE_HASH},
        "evaluators": evaluations,
        "secret_checks": check_secret_inventory(blobs),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if ROOT not in output.parents or output.exists():
        parser.error("Output must be a new workspace file")
    report = {
        "stage": "011.8",
        "generated_at": datetime.now(UTC).isoformat(),
        "verification_only_no_new_inference": True,
        "ollama_started": False,
        "index_modified_by_utility": False,
        "snapshot": str(args.snapshot.resolve()),
        "python": sys.version,
        "interpreter": sys.executable,
        "pass": False,
    }
    try:
        report.update(certify(args.snapshot.resolve()))
        report["pass"] = True
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
        zipfile.BadZipFile,
    ) as error:
        report["failure"] = f"{type(error).__name__}: {error}"
    with output.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(
        json.dumps(
            {
                "pass": report["pass"],
                "output": str(output),
                "failure": report.get("failure"),
            },
            ensure_ascii=True,
        )
    )
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
