"""Measured synthetic 8/48/486-day workloads, with actual process restart."""

import argparse
import ctypes
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def resources():
    import runpy

    return runpy.run_path(str(ROOT / "scripts/verify-replay-017a.py"))["resources"]()


def memory():
    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [
            (n, ctypes.c_size_t)
            for n in (
                "peak_rss",
                "rss",
                "peak_paged",
                "paged",
                "peak_nonpaged",
                "nonpaged",
                "pagefile",
                "peak_pagefile",
                "private",
            )
        ]

    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    call = ctypes.windll.psapi.GetProcessMemoryInfo
    call.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
    if not call(ctypes.c_void_p(-1), ctypes.byref(counters), counters.cb):
        raise RuntimeError("Process memory unavailable")
    return {
        "rss_bytes": counters.rss,
        "peak_rss_bytes": counters.peak_rss,
        "private_bytes": counters.private,
    }


def timed(call):
    start = time.perf_counter()
    result = call()
    return result, time.perf_counter() - start


def child(mode, fixture, identifier, output):
    from app.replay.checkpoints import Store
    from app.replay.config import fingerprint
    from app.replay.engine import inspect, run
    from app.replay.export import export

    measured = {
        "mode": mode,
        "fixture": fixture,
        "pid": os.getpid(),
        "provenance": "SYNTHETIC_TEST",
        "resources_initial": resources(),
        "memory_initial": memory(),
    }
    store = Store.create(fixture) if mode == "first" else Store(identifier)
    days = store.manifest()["target_count"]
    measured.update(experiment_id=str(store.id), days=days, combinations=10)
    measured["runtime_source_fingerprint"] = fingerprint(
        store.manifest()["source_identity"]
    )
    progress_path = output.with_suffix(".progress.json")
    last = [time.perf_counter()]

    def progress(when, combination, number, phase):
        if (
            when == "after"
            and phase == "DAY_FINALIZED"
            and time.perf_counter() - last[0] > 30
        ):
            value = {
                "provenance": "SYNTHETIC_TEST",
                "combination": combination,
                "target_number": number,
                "mode": mode,
                "memory": memory(),
                "resources": resources(),
            }
            progress_path.write_text(json.dumps(value, indent=2) + "\n")
            print(json.dumps(value), flush=True)
            last[0] = time.perf_counter()

    if mode == "first":
        report, elapsed = timed(
            lambda: run(store, checkpoint_budget=days * 50 + 7, interrupt=progress)
        )
        measured["first_run_seconds"] = elapsed
    else:
        measured["memory_before_inspect"] = memory()
        partial, elapsed = timed(lambda: inspect(store))
        measured["recovery_inspection_seconds"] = elapsed
        measured["memory_after_inspect"] = memory()
        measured["resumed_from_checkpoints"] = partial["checkpoint_count"]
        report, elapsed = timed(lambda: run(store, resume=True, interrupt=progress))
        measured["resume_run_seconds"] = elapsed
        _, elapsed = timed(lambda: inspect(Store(store.id)))
        measured["completed_inspection_seconds"] = elapsed
        directory, elapsed = timed(lambda: export(store))
        measured["export_seconds"] = elapsed
        measured["export_bytes"] = sum(
            p.stat().st_size for p in directory.iterdir() if p.is_file()
        )
        measured["export_files"] = {
            p.name: p.stat().st_size for p in directory.iterdir() if p.is_file()
        }
    with store.connect() as con:
        measured["records_by_kind"] = {
            row[0]: row[1]
            for row in con.execute("SELECT kind,COUNT(*) FROM records GROUP BY kind")
        }
        measured.update(
            checkpoints=con.execute("SELECT COUNT(*) FROM journal").fetchone()[0],
            historical_records=con.execute("SELECT COUNT(*) FROM records").fetchone()[
                0
            ],
            evidence_blobs=con.execute("SELECT COUNT(*) FROM blobs").fetchone()[0],
            checkpoint_payload_bytes=con.execute(
                "SELECT SUM(length(payload)) FROM journal"
            ).fetchone()[0],
            max_checkpoint_bytes=con.execute(
                "SELECT MAX(length(payload)) FROM journal"
            ).fetchone()[0],
            integrity=con.execute("PRAGMA integrity_check").fetchone()[0],
            foreign_key_errors=len(con.execute("PRAGMA foreign_key_check").fetchall()),
        )
    measured.update(
        status=report["status"],
        sqlite_bytes=store.path.stat().st_size,
        memory_final=memory(),
        resources_final=resources(),
    )
    if mode == "resume" and (
        report["status"] != "COMPLETED_SYNTHETIC"
        or measured["checkpoints"] != days * 100
    ):
        raise RuntimeError("Incomplete synthetic scale workload")
    output.write_text(json.dumps(measured, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(measured), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--child", choices=("first", "resume"))
    parser.add_argument("--fixture", choices=("short", "medium", "long"))
    parser.add_argument("--experiment-id")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.child:
        child(args.child, args.fixture, args.experiment_id, args.output)
        return
    work = (
        ROOT
        / ".cache"
        / ("replay-017a1-scale-" + datetime.now(UTC).strftime("%Y%m%dT%H%M%S"))
    )
    work.mkdir(parents=True, exist_ok=False)
    env = os.environ.copy()
    env.update(
        TEMP=str(work),
        TMP=str(work),
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONIOENCODING="utf-8",
    )
    report = {
        "provenance": "SYNTHETIC_TEST",
        "purpose": "Scale, not TE evaluation",
        "verified": False,
        "recorded_at": datetime.now(UTC).isoformat(),
        "resources_initial": resources(),
        "measurements": [],
    }
    evidence = ROOT / "docs/evidence/replay-017a.1-scalability.json"
    try:
        for fixture in ("short", "medium", "long"):
            first = work / (fixture + "-first.json")
            final = work / (fixture + "-resume.json")
            for mode, out in (("first", first), ("resume", final)):
                command = [
                    sys.executable,
                    str(Path(__file__).resolve()),
                    "--child",
                    mode,
                    "--fixture",
                    fixture,
                    "--output",
                    str(out),
                ]
                if mode == "resume":
                    command += [
                        "--experiment-id",
                        json.loads(first.read_text())["experiment_id"],
                    ]
                with (work / (fixture + "-" + mode + ".log")).open(
                    "w", encoding="utf-8"
                ) as log:
                    subprocess.run(
                        command,
                        cwd=ROOT,
                        env=env,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        check=True,
                    )
            a, b = json.loads(first.read_text()), json.loads(final.read_text())
            report["measurements"].append(
                {
                    "first_process": a,
                    "second_process": b,
                    "total_run_seconds": a["first_run_seconds"]
                    + b["resume_run_seconds"],
                    "bytes_per_checkpoint": b["sqlite_bytes"] / b["checkpoints"],
                }
            )
            evidence.write_text(json.dumps(report, indent=2) + "\n")
            print(
                json.dumps(
                    {
                        "fixture": fixture,
                        "days": b["days"],
                        "checkpoints": b["checkpoints"],
                        "sqlite_bytes": b["sqlite_bytes"],
                        "peak_rss_bytes": b["memory_final"]["peak_rss_bytes"],
                    }
                ),
                flush=True,
            )
        small, large = (
            report["measurements"][0]["second_process"],
            report["measurements"][-1]["second_process"],
        )
        report["growth"] = {
            "day_ratio": large["days"] / small["days"],
            "database_ratio": large["sqlite_bytes"] / small["sqlite_bytes"],
            "record_ratio": large["historical_records"] / small["historical_records"],
            "payload_ratio": large["checkpoint_payload_bytes"]
            / small["checkpoint_payload_bytes"],
            "peak_rss_ratio": large["memory_final"]["peak_rss_bytes"]
            / small["memory_final"]["peak_rss_bytes"],
        }
        report["verified"] = True
    finally:
        report["resources_final"] = resources()
        evidence.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
