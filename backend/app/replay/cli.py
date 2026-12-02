"""Local-only synthetic CLI. No input datasets, providers or operational paths."""

import argparse
import json
import sqlite3

from app.replay.checkpoints import Store
from app.replay.config import fingerprint, load_config
from app.replay.engine import inspect, run
from app.replay.export import export


def main():
    parser = argparse.ArgumentParser(
        description="017.A SYNTHETIC_TEST only; TE activation unavailable"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate-config")
    sub.add_parser("create-synthetic").add_argument(
        "--fixture",
        choices=(
            "short",
            "medium",
            "long",
            "gaps",
            "postfill-official",
            "postfill-sensitivity",
        ),
        default="short",
    )
    for name in ("run-synthetic", "resume-synthetic", "inspect", "reconcile", "export"):
        sub.add_parser(name).add_argument("experiment_id")
    args = parser.parse_args()
    try:
        if args.command == "validate-config":
            result = dict(
                provenance="SYNTHETIC_TEST",
                fingerprint=fingerprint(load_config()),
                real_dataset_authorized=False,
            )
        elif args.command == "create-synthetic":
            result = Store.create(args.fixture).manifest()
        else:
            store = Store(args.experiment_id)
            if args.command in ("run-synthetic", "resume-synthetic"):
                result = run(store, resume=args.command == "resume-synthetic")
                result.pop("states")
            elif args.command == "export":
                result = dict(
                    provenance="SYNTHETIC_TEST", export_directory=str(export(store))
                )
            else:
                result = inspect(store)
                result["combinations"] = {
                    k: dict(
                        target=v["target_date"], reconciliation=v.get("reconciliation")
                    )
                    for k, v in result.pop("states").items()
                }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, KeyError, sqlite3.Error) as error:
        # No raw external responses, private reasoning or environment values.
        print(
            json.dumps(
                dict(
                    provenance="SYNTHETIC_TEST",
                    error=type(error).__name__,
                    reason="INCOMPATIBLE_REPLAY_SCHEMA_ORIGINAL_PRESERVED"
                    if str(error).startswith("Incompatible replay schema")
                    else "REPLAY_FAILED",
                    status="FAILED",
                )
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
