"""PowerShell runner backend. Default preflight never sends an inference."""

import argparse
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from app.agent.errors import AgentError
from app.forecasting.errors import ForecastError
from app.llm.errors import LLMError
from app.replay.academic import AcademicData
from app.replay.authentic import (
    AuthenticComposition,
    prepare,
    progress,
    resources,
    source_identity,
    validate_authorization,
)
from app.replay.authentic_store import AuthenticStore, prepared_path, readonly_store
from app.replay.config import canonical, fingerprint, strict_json


def read_authorization(path):
    if path is None:
        raise ValueError("TE_AUTHORIZATION_ABSENT_OR_INCOMPATIBLE")
    return strict_json(Path(path).read_text("utf-8"))


def model_preflight(manifest, authorization):
    # Separate non-TE scope. This document is provided manually after review.
    if (
        authorization.get("scope") != "KNOWN_CONTEXT_PREFLIGHT_ONLY"
        or authorization.get("review_identity") != manifest["review_identity"]
        or not authorization.get("review_reference")
    ):
        raise ValueError("Known-context preflight authorization required")
    path = prepared_path().parent / "model-preflight.json"
    attempt = prepared_path().parent / "model-preflight-attempt.json"
    if path.exists() or attempt.exists():
        raise ValueError(
            "Existing preflight preserved; do not repeat an approved proposal"
        )
    from app.llm.diagnostics import cases
    from app.replay.local_llm import ReplayLLM

    llm = ReplayLLM()
    try:
        with attempt.open("x", encoding="utf-8") as handle:
            handle.write(
                canonical(
                    dict(
                        review_identity=manifest["review_identity"],
                        reserved_at=datetime.now(UTC).isoformat(),
                    )
                )
                + "\n"
            )
        result = llm.propose(cases()[5][1])
        value = dict(
            scope="KNOWN_CONTEXT_PREFLIGHT_ONLY",
            review_identity=manifest["review_identity"],
            context="original approved diagnostic case 6; not TE",
            evidence=result.evidence,
            proposal=result.proposal.model_dump(mode="json"),
            generated_at=datetime.now(UTC).isoformat(),
            source_identity=source_identity(),
        )
        value["fingerprint"] = fingerprint(value)
        path.write_text(canonical(value) + "\n", encoding="utf-8")
        return dict(
            status="KNOWN_CONTEXT_PREFLIGHT_PERSISTED", fingerprint=value["fingerprint"]
        )
    finally:
        llm.close()


def execute(args):
    if args.action == "Preflight":
        return prepare(args.archive, args.extended)
    if args.action in ("Status", "Pause"):
        if not args.experiment_id:
            raise ValueError("Experiment UUID required for Status")
        store = readonly_store(args.experiment_id)
        if args.action == "Pause":
            from app.replay.pause import request

            return request(store)
        with store.connect() as con:
            return progress(store, con) | {"resources": resources(enforce=False)}
    manifest = strict_json(prepared_path().read_text("utf-8"))
    if manifest["source_identity"] != source_identity():
        raise ValueError("Code/dependency identity changed since preparation")
    if args.action == "ModelPreflight":
        return model_preflight(manifest, read_authorization(args.authorization))
    authorization = read_authorization(args.authorization)
    validate_authorization(manifest, authorization)
    if args.experiment_id and args.experiment_id != manifest["experiment_id"]:
        raise ValueError("Experiment UUID differs from reviewed preparation")
    academic = AcademicData(args.archive, args.extended)
    composition = AuthenticComposition(academic, authorization)
    store = readonly_store(manifest["experiment_id"])
    if args.action == "Start":
        if store.directory.exists():
            raise ValueError(
                "Experiment already exists; use Status or Resume with same UUID"
            )
        # A later manual known-context inference must precede TE.
        preflight = strict_json(
            (prepared_path().parent / "model-preflight.json").read_text("utf-8")
        )
        check = dict(preflight)
        recorded = check.pop("fingerprint")
        if (
            recorded != fingerprint(check)
            or preflight["review_identity"] != manifest["review_identity"]
            or preflight["source_identity"] != source_identity()
            or preflight["evidence"]["transport"] != "LOCAL_HTTP"
        ):
            raise ValueError("Authentic known-context preflight required")
        store = AuthenticStore.create(manifest)
    elif not store.path.is_file():
        raise ValueError("Existing experiment required")
    composition.authorize(store)
    try:
        if args.action == "ResolveUncertain":
            store.resolve_uncertain(
                strict_json(Path(args.resolution).read_text("utf-8"))
            )
            return dict(status="UNCERTAINTY_DOCUMENTED_EXPERIMENT_STOPPED")
        if args.action in ("Start", "Resume"):
            from app.replay.engine import run

            result = run(store, resume=args.action == "Resume", composition=composition)
            result.pop("states")
            return result
        if args.action == "Verify":
            from app.replay.engine import inspect

            result = inspect(store)
            result.pop("states")
            return result
        if args.action == "Export":
            from app.replay.export import export

            return dict(export_directory=str(export(store)))
        raise ValueError("Unsupported action")
    finally:
        composition.close()


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "017.B.1 local runner; TE requires a subsequent reviewed authorization"
        )
    )
    parser.add_argument(
        "action",
        choices=(
            "Preflight",
            "ModelPreflight",
            "Start",
            "Status",
            "Pause",
            "Resume",
            "Verify",
            "Export",
            "ResolveUncertain",
        ),
    )
    parser.add_argument(
        "--archive",
        default=r"D:\AI-Dev\datasets\btc-trading-agent\Avance_1_Capitulo_7.zip",
    )
    parser.add_argument(
        "--extended",
        default=(
            "D:\\AI-Dev\\datasets\\btc-trading-agent\\BTCUSDT_daily_processed_e"
            "xtended.csv"
        ),
    )
    parser.add_argument("--experiment-id")
    parser.add_argument("--authorization")
    parser.add_argument("--resolution")
    args = parser.parse_args(argv)
    try:
        print(canonical(execute(args)))
        return 0
    except KeyboardInterrupt:
        print(
            canonical(
                dict(
                    status="STOPPED_BY_CTRL_C",
                    detail=(
                        "Committed checkpoints preserved; sent calls without receipts r"
                        "emain uncertain"
                    ),
                )
            )
        )
        return 130
    except (
        ValueError,
        OSError,
        KeyError,
        sqlite3.Error,
        LLMError,
        ForecastError,
        AgentError,
    ) as error:
        # Safe categories; never dump paths, response bodies or portfolio values.
        code = (
            str(error)
            if isinstance(error, ValueError) and str(error).isupper()
            else type(error).__name__
        )
        print(json.dumps(dict(status="BLOCKED_OR_FAILED", code=code)))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
