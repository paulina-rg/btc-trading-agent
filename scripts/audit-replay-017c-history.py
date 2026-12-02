"""Audit the isolated 017.B.2 copy with its original code, read-only SQLite."""

import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".cache/replay-017c"
HISTORICAL = WORK / "historical-source"
RESULTS = WORK / "historical-results"
sys.path.insert(0, str(HISTORICAL / "backend"))


def main():
    from app.replay.academic import AcademicData
    from app.replay.authentic import source_identity
    from app.replay.authentic_store import AuthenticStore
    from app.replay.config import canonical
    from app.replay.engine import inspect
    from app.replay.metrics import paired

    started = perf_counter()
    manifest = json.loads((RESULTS / "completed-experiment/manifest.json").read_bytes())
    if manifest["source_identity"] != source_identity():
        raise ValueError("Historical source/dependency mismatch")
    academic = AcademicData(
        RESULTS / "source-data/Avance_1_Capitulo_7.zip",
        RESULTS / "source-data/BTCUSDT_daily_processed_extended.csv",
    )
    store = AuthenticStore(manifest["experiment_id"])
    store.directory = RESULTS / "completed-experiment"
    store.path = store.directory / "replay.sqlite3"
    store.manifest_path = store.directory / "manifest.json"
    store._rows = tuple(
        canonical(c.model_dump(mode="json")) for c in academic.replay_candles()
    )
    # inspect uses connect(write=False): URI mode=ro + query_only=ON.
    # iter_events checks original source/dependencies, blobs and both hash chains.
    report = inspect(store)
    if report["status"] != "COMPLETED_AUTHENTIC" or report["checkpoint_count"] != 48600:
        raise ValueError("Historical status/coverage mismatch")
    coverage = {
        key: len(state["daily_history"]) for key, state in report["states"].items()
    }
    if len(coverage) != 10 or set(coverage.values()) != {486} or report["failures"]:
        raise ValueError("Historical coverage/failures mismatch")
    comparisons = json.loads((store.directory / "export/comparison.json").read_bytes())
    metrics = json.loads((store.directory / "export/metrics.json").read_bytes())
    for scenario in ("OFFICIAL", "SENSITIVITY"):
        left, right = (
            metrics["combinations"][f"{strategy}:{scenario}"]
            for strategy in ("LLM_AGENT", "LSTM_REFERENCE")
        )
        for key, value in paired(left, right).items():
            if comparisons[scenario][key] != value:
                raise ValueError("Historical comparison implementation mismatch")
    output = {
        "historical_code_root": str(HISTORICAL),
        "code_loaded_from": str(Path(sys.modules["app.replay.metrics"].__file__)),
        "historical_metrics_sha256": hashlib.sha256(
            (HISTORICAL / "backend/app/replay/metrics.py").read_bytes()
        ).hexdigest(),
        "experiment_id": manifest["experiment_id"],
        "review_identity": manifest["review_identity"],
        "manifest_fingerprint": manifest["manifest_fingerprint"],
        "source_identity_exact": True,
        "sqlite_access": "copy only; mode=ro; query_only=ON; no writer lease",
        "original_iter_events_integrity_and_both_chains": "passed",
        "status": report["status"],
        "checkpoints": report["checkpoint_count"],
        "portfolio_days": sum(coverage.values()),
        "coverage": coverage,
        "original_comparison_reproduced": True,
        "new_inferences": 0,
        "training": 0,
        "start_resume_export_calls": 0,
        "seconds": perf_counter() - started,
    }
    target = ROOT / "docs/evidence/replay-017c/historical-audit.json"
    if target.exists():
        print("Existing audit evidence preserved; this run is reported to stdout only")
    else:
        with target.open("x", encoding="utf-8") as handle:
            handle.write(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
