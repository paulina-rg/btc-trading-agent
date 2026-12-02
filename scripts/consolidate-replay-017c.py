"""Offline 017.C evidence controls. Never starts or resumes an experiment."""

import argparse
import hashlib
import json
import re
import shutil
import stat
import subprocess
import zipfile
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".cache/replay-017c"
EVIDENCE = ROOT / "docs/evidence/replay-017c"
AUDITS = Path("D:/AI-Dev/audits")
EXPERIMENT = "9cd7309c-74a5-5df5-baf9-ba4cc5e0d307"
REVIEW = "9e03b1c252b74d7dd0bde50db657322e1331aa1646361a9e67d059dfc2bdb74f"
MANIFEST = "57971188501602127716436052d0abfb5f56f19f79303233dbbf75c92cf393d0"
REFERENCES = {
    "017b.2-20261202-final/btc-trading-agent-results-017b.2.zip": (
        "3e637392e49d025103104e1ed926aa79921d4cbe27dc48cd0ff89ca048255599"
    ),
    "017b.2-20261202-final/btc-trading-agent-results-017b.2.inventory.json": (
        "75b7945a69a904a4be157d4f76cf6a8f7c0c10113e92fdcca6567e737fe3ea95"
    ),
    "017b.2-20261202-final/btc-trading-agent-review-017b.2.zip": (
        "91d535a3ab1ebd9a87bb4d2843d2ecbcb14d40e141c3b9bd119d8c0b3d83077b"
    ),
    "017b.2-20261202-final/btc-trading-agent-review-017b.2.inventory.json": (
        "9adbcafcaa8f83827776f117bae940fabd4eb24ef713e9ad99795da83c814c7f"
    ),
    "017b.3-20261202/btc-trading-agent-analysis-017b.3.zip": (
        "aa0420445d06d3fc172e593371c34e116c8e5f78f3e86262e1ae30af799e21d8"
    ),
    "017b.3-20261202/Informe_017_B_3_Evaluacion_Historica.pdf": (
        "a2c871f837251ac13e8efa3442835fac84e2c9048c90da5434ad5caef804b7fc"
    ),
}
INTERNAL_INVENTORY = "e5cee9696b87332c650374fccee027c3c63a46c9357ee9cc3bb55c9286591308"
CANONICAL_PDF = "146f0992e483882f4bd5cc7bfa1ae5182fee276210800422463cd264b95ba3f5"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_record(path):
    hasher = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            hasher.update(block)
    return {"bytes": path.stat().st_size, "sha256": hasher.hexdigest()}


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
    # Existing evidence is never silently replaced.
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Evidence already exists: {path}")
    else:
        with path.open("xb") as handle:
            handle.write(data)


def git(*args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", *args], cwd=ROOT
    ).decode("utf-8")


def state():
    return {
        "head": git("rev-parse", "HEAD").strip(),
        "branch": git("branch", "--show-current").strip(),
        "index": git("diff", "--cached", "--name-status"),
        "index_sha256": file_record(ROOT / ".git/index")["sha256"],
        "status": git("status", "--porcelain=v1"),
        "free_bytes": {d: shutil.disk_usage(d).free for d in ("C:/", "D:/")},
    }


def validate_archive(archive, records):
    names = archive.namelist()
    if len(names) != len(set(names)) or len(names) != len(
        {n.casefold() for n in names}
    ):
        raise ValueError("Duplicate ZIP member")
    for info in archive.infolist():
        path = PurePosixPath(info.filename)
        if (
            path.is_absolute()
            or any(p in ("", ".", "..") or p.endswith((".", " ")) for p in path.parts)
            or "\\" in info.filename
            or ":" in info.filename
            or stat.S_ISLNK(info.external_attr >> 16)
            or info.is_dir()
        ):
            raise ValueError("Unsafe ZIP member")
    if archive.testzip() is not None:
        raise ValueError("ZIP CRC mismatch")
    expected = {r["path"] for r in records}
    if set(names) != expected and set(names) != expected | {"inventory.json"}:
        raise ValueError("ZIP inventory membership mismatch")
    for record in records:
        data = archive.read(record["path"])
        if len(data) != record["bytes"] or digest(data) != record["sha256"]:
            raise ValueError(f"ZIP member mismatch: {record['path']}")


def extract(archive, destination):
    if destination.exists():
        raise ValueError("Extraction destination already exists")
    destination.mkdir(parents=True)
    for name in archive.namelist():
        target = destination / name
        if not target.resolve().is_relative_to(destination.resolve()):
            raise ValueError("Extraction escapes destination")
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as handle:
            handle.write(archive.read(name))


def originals():
    paths = [AUDITS / name for name in REFERENCES]
    for base in (ROOT / "data/experiments", ROOT / "data/replay"):
        paths.extend(p for p in base.rglob("*") if p.is_file())
    paths.extend((ROOT / "artifacts/lstm-v1").rglob("*"))
    return {str(p): file_record(p) for p in sorted(set(paths)) if p.is_file()}


def prepare():
    initial = state()
    if initial["free_bytes"]["C:/"] < 4 * 1024**3:
        raise ValueError("C below 4 GiB")
    for name, expected in REFERENCES.items():
        if file_record(AUDITS / name)["sha256"] != expected:
            raise ValueError(f"External reference mismatch: {name}")
    source_path = AUDITS / "017b.2-20261202-final/btc-trading-agent-review-017b.2.zip"
    result_path = AUDITS / "017b.2-20261202-final/btc-trading-agent-results-017b.2.zip"
    analysis_path = AUDITS / "017b.3-20261202/btc-trading-agent-analysis-017b.3.zip"
    with (
        zipfile.ZipFile(source_path) as source,
        zipfile.ZipFile(result_path) as result,
        zipfile.ZipFile(analysis_path) as analysis,
    ):
        for archive, path in ((source, source_path), (result, result_path)):
            inv = json.loads(path.with_suffix(".inventory.json").read_bytes())
            validate_archive(archive, inv["files"])
        if digest(analysis.read("inventory.json")) != INTERNAL_INVENTORY:
            raise ValueError("Analysis inventory mismatch")
        inv = json.loads(analysis.read("inventory.json"))
        validate_archive(analysis, inv["files"])
        if (
            inv["experiment_id"] != EXPERIMENT
            or inv["provenance"] != "AUTHENTIC_HISTORICAL_REPLAY"
        ):
            raise ValueError("Analysis identity mismatch")
        if (
            digest(analysis.read("Informe_017_B_3_Evaluacion_Historica.pdf"))
            != CANONICAL_PDF
        ):
            raise ValueError("Canonical PDF mismatch")
        manifest = json.loads(result.read("completed-experiment/manifest.json"))
        if (
            manifest["experiment_id"],
            manifest["review_identity"],
            manifest["manifest_fingerprint"],
        ) != (EXPERIMENT, REVIEW, MANIFEST):
            raise ValueError("Historical identity mismatch")
        protected = manifest["source_identity"]["files"]
        for name, expected in protected.items():
            if (
                digest(source.read(name)) != expected
                or file_record(ROOT / name)["sha256"] != expected
            ):
                raise ValueError(f"Historical code mismatch: {name}")
        before = originals()
        # All inputs and identities passed before any extraction or integration.
        extract(source, WORK / "historical-source")
        extract(result, WORK / "historical-results")
        extract(analysis, WORK / "analysis")
        original_comparison = json.loads(
            result.read("completed-experiment/export/comparison.json")
        )
        corrected = json.loads(analysis.read("comparison-017b.2-audited.json"))
        for scenario in ("OFFICIAL", "SENSITIVITY"):
            if original_comparison[scenario]["provenance"] != "SYNTHETIC_TEST":
                raise ValueError("Unexpected historical comparison")
            original_comparison[scenario]["provenance"] = "AUTHENTIC_HISTORICAL_REPLAY"
        if original_comparison != corrected:
            raise ValueError("Audited comparison changed more than two labels")
        save(
            EVIDENCE / "baseline.json",
            {
                "recorded_at": datetime.now(UTC).isoformat(),
                "repository": initial,
                "originals": before,
                "protected_files": protected,
                "protected_files_verified": len(protected),
                "manifest_fingerprint": MANIFEST,
                "review_identity": REVIEW,
                "experiment_id": EXPERIMENT,
                "references_017c_r01": REFERENCES,
                "analysis_internal_inventory_sha256": INTERNAL_INVENTORY,
                "comparison_only_two_provenance_labels_changed": True,
                "crc_sizes_hashes_paths_duplicates_verified": {
                    "review": 742,
                    "results": 57,
                    "analysis": 12,
                },
                "pdf_resolution": {
                    "reference": "017.C-R01",
                    "canonical_pdf_sha256": CANONICAL_PDF,
                    "external_pdf_preserved": True,
                    "independent_report": (
                        "2178 differing bytes confined to PDF object 27 "
                        "application/c2pa; "
                        "no cryptographic C2PA verification claimed"
                    ),
                    "codex_check": (
                        "Exact hashes verified; independent PDF-object "
                        "diagnosis not repeated"
                    ),
                },
            },
        )
        save(EVIDENCE / "historical-manifest.json", manifest)
    print("Prepared: references, archives, 280 protected files, comparison verified")


def finish():
    baseline = json.loads((EVIDENCE / "baseline.json").read_bytes())
    after = originals()
    if after != baseline["originals"]:
        raise ValueError("Original evidence changed")
    historical = WORK / "historical-source"
    for name, expected in baseline["protected_files"].items():
        if file_record(historical / name)["sha256"] != expected:
            raise ValueError("Preserved historical source mismatch")
    changes = [
        name
        for name, expected in baseline["protected_files"].items()
        if file_record(ROOT / name)["sha256"] != expected
    ]
    if changes != ["backend/app/replay/metrics.py"]:
        raise ValueError(f"Unexpected protected changes: {changes}")
    final = state()
    initial = baseline["repository"]
    for key in ("head", "branch", "index", "index_sha256"):
        if initial[key] != final[key]:
            raise ValueError(f"Git identity/index changed: {key}")
    if final["free_bytes"]["C:/"] < 4 * 1024**3:
        raise ValueError("C below 4 GiB")
    save(
        EVIDENCE / "preservation-after.json",
        {
            "repository": final,
            "originals": after,
            "originals_equal_before": True,
            "historical_protected_verified": 280,
            "current_protected_changes": changes,
            "metrics_before": baseline["protected_files"][changes[0]],
            "metrics_after": file_record(ROOT / changes[0])["sha256"],
        },
    )
    print("Original evidence and all historical protected bytes preserved")


def controls():
    names = (
        "README.md",
        "docs/development-status.md",
        "docs/decisions.md",
        "docs/traceability.md",
        "docs/evaluation-protocol.md",
        "docs/academic-rubric.md",
        "docs/replay.md",
        "docs/replay-execution-guide.md",
        "docs/replay-017c-review.md",
    )
    links = 0
    missing = []
    for name in names:
        path = ROOT / name
        for _, target in re.findall(
            r"!?\[([^\]]*)\]\(([^)]+)\)", path.read_text("utf-8")
        ):
            if "://" in target or target.startswith(("#", "mailto:")):
                continue
            relative = target.split("#", 1)[0].strip("<>")
            if relative:
                links += 1
                if not (path.parent / relative).exists():
                    missing.append([name, target])
    result = subprocess.run(
        ["git", "--no-optional-locks", "diff", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if missing or result.returncode:
        raise ValueError(f"Final controls failed: {missing}; {result.stderr}")
    baseline = json.loads((EVIDENCE / "baseline.json").read_bytes())
    path = "backend/app/replay/metrics.py"
    historical = (WORK / "historical-source" / path).read_bytes()
    current = (ROOT / path).read_bytes()
    if current != historical.replace(
        b'"provenance": "SYNTHETIC_TEST",', b'"provenance": left["provenance"],'
    ):
        raise ValueError(
            "Functional correction differs from authorized one-line change"
        )
    if originals() != baseline["originals"]:
        raise ValueError("Original evidence changed during final controls")
    save(
        EVIDENCE / "final-controls.json",
        {
            "local_links_checked": links,
            "missing": missing,
            "link_scope": (
                "File targets in all nine affected documents; "
                "URL/anchor contents not checked"
            ),
            "git_diff_check": {
                "exit_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
            },
            "metrics_bytewise_one_line_only": True,
            "original_files_preserved": len(baseline["originals"]),
            "all_controls_passed": True,
            "repository_before_pack": state(),
        },
    )
    print(f"Final controls passed: {links} local links, diff, original bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "finish", "controls"))
    action = parser.parse_args().action
    {"prepare": prepare, "finish": finish, "controls": controls}[action]()
