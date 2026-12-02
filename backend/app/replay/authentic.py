"""Authentic local composition. Preparation does no TE inference or evaluation."""

import hashlib
import importlib.metadata
import shutil
import sys
import time
from datetime import UTC, datetime
from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

from app.llm.context import DecisionContext
from app.replay.academic import HASHES, AcademicData
from app.replay.config import (
    ROOT,
    canonical,
    fingerprint,
    load_config,
    load_revision,
    strict_json,
)
from app.replay.data import HistoricalData
from app.schemas.portfolio import Portfolio

PROVENANCE = "AUTHENTIC_HISTORICAL_REPLAY"
CONFIG_PIN = "32f46a02231925135c705761b1a4b6e07e8bdd19aae59ce5aa4f58027bc153cd"


def source_identity():
    from app.replay.config import source_identity as original

    result = original()
    for directory in ("backend/app", "config"):
        for path in (ROOT / directory).rglob("*"):
            if path.suffix in (".py", ".json"):
                result["files"][path.relative_to(ROOT).as_posix()] = hashlib.sha256(
                    path.read_bytes()
                ).hexdigest()
    for name in (
        "scripts/run-historical-evaluation.ps1",
        "scripts/run-historical-evaluation.cmd",
        "scripts/start-ollama.ps1",
        "scripts/stop-ollama.ps1",
        "backend/requirements.txt",
        "backend/requirements-dev.txt",
        "docs/evidence/replay-017b.1-preparation.json",
        "docs/evidence/agent-015b-market-rules-final.json",
    ):
        result["files"][name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
    result["versions"].update(
        {n: importlib.metadata.version(n) for n in ("httpx", "scipy", "joblib")}
    )
    result["python"] = sys.version
    return result


def config():
    value = strict_json(
        (ROOT / "config/evaluation-authentic-v1.json").read_text("utf-8")
    )
    if (
        fingerprint(value) != CONFIG_PIN
        or value["protocol"] != fingerprint(load_config())
        or value["revision"] != fingerprint(load_revision())
    ):
        raise ValueError("Authentic protocol identity mismatch")
    return value


def resources(enforce=True):
    from app.llm.resources import available_physical_bytes

    value = dict(
        C_free=shutil.disk_usage("C:/").free,
        D_free=shutil.disk_usage("D:/").free,
        available_ram=available_physical_bytes(),
    )
    if enforce and (
        value["C_free"] < 4294967296
        or value["D_free"] < 1024**3
        or value["available_ram"] < 1610612736
    ):
        raise OSError("Replay resource minimum unavailable")
    return value


def prepare(archive, extended):
    from app.replay.authentic_store import prepared_path

    before = resources()
    if sys.version_info[:3] != (3, 12, 10):
        raise ValueError("Official Python 3.12.10 required")
    academic = AcademicData(archive, extended)
    candles = academic.replay_candles()
    previous_path = ROOT / "data/replay/authentic-v1/preparation.json"
    previous = strict_json(previous_path.read_text("utf-8"))
    official = strict_json(
        (ROOT / "docs/evidence/replay-017b.1-preparation.json").read_text("utf-8")
    )
    linear = previous["linear"]
    check = dict(linear)
    linear_hash = check.pop("fingerprint")
    training_hash = hashlib.sha256(
        academic.train_x.tobytes() + academic.train_y.tobytes()
    ).hexdigest()
    dataset_fingerprint = HistoricalData(candles).fingerprint
    if (
        fingerprint(check) != linear_hash
        or linear != official["linear"]
        or previous["manifest_fingerprint"] != official["manifest_fingerprint"]
        or linear_hash != previous["linear_fingerprint"]
        or linear["training_hash"] != training_hash
        or previous["dataset_fingerprint"] != dataset_fingerprint
        or previous["authentic_config"] != config()
    ):
        raise ValueError(
            "Previous official training/dataset/parameter identity mismatch"
        )
    value = dict(
        schema=2,
        composition="AUTHENTIC_REPLAY_017B1",
        preparation_version="017.B.1.3",
        runtime_convention=dict(
            prompt_cache_ram_mib=0,
            setting="LLAMA_ARG_CACHE_RAM=0",
            verification="OPERATOR_DECLARED_AND_KNOWN_CONTEXT_DIAGNOSTICS",
            previous_partial_experiment="10a01669-c3c8-55af-8f1d-737ec227abf0",
        ),
        previous_preparation_fingerprint=previous["manifest_fingerprint"],
        provenance=PROVENANCE,
        protocol=load_config(),
        revision=load_revision(),
        protocol_fingerprint=fingerprint(load_config()),
        revision_fingerprint=fingerprint(load_revision()),
        authentic_config=config(),
        authentic_config_fingerprint=fingerprint(config()),
        dataset_hashes=HASHES,
        dataset_fingerprint=dataset_fingerprint,
        target_count=486,
        mode="HISTORICAL_REPLAY",
        source_identity=source_identity(),
        linear=linear,
        linear_fingerprint=linear["fingerprint"],
        data_evidence=academic.evidence,
    )
    identity = fingerprint(value)
    value.update(
        review_identity=identity,
        experiment_id=str(uuid5(NAMESPACE_URL, "btc-replay:" + identity)),
    )
    value["manifest_fingerprint"] = fingerprint(value)
    path = prepared_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and strict_json(path.read_text("utf-8")) != value:
        raise ValueError(
            "Preparation changed; preserve old review and explicitly select"
            " a new version"
        )
    if not path.exists():
        path.write_text(canonical(value) + "\n", encoding="utf-8")
    return dict(
        status="PREPARED_NOT_AUTHORIZED",
        review_identity=identity,
        experiment_id=value["experiment_id"],
        evidence=academic.evidence,
        linear_fingerprint=linear["fingerprint"],
        resources_before=before,
        resources_after=resources(),
    )


def validate_authorization(manifest, authorization):
    expected = dict(
        scope="TE_486_DATES_TEN_PORTFOLIOS_LOCAL_PAPER_ONLY",
        review_identity=manifest["review_identity"],
        manifest_fingerprint=manifest["manifest_fingerprint"],
        experiment_id=manifest["experiment_id"],
        market_convention_approved=True,
        residence_convention_approved=True,
        original_csv_and_extended_volume_differences_approved=True,
        no_automatic_retry_policy_approved=True,
    )
    if not isinstance(authorization, dict) or set(authorization) != set(expected) | {
        "review_reference",
        "authorized_by",
        "authorized_at",
    }:
        raise ValueError("TE_AUTHORIZATION_ABSENT_OR_INCOMPATIBLE")
    if any(
        type(authorization[k]) is not type(v) or authorization[k] != v
        for k, v in expected.items()
    ):
        raise ValueError("TE_AUTHORIZATION_ABSENT_OR_INCOMPATIBLE")
    if any(
        not isinstance(authorization[k], str) or not authorization[k].strip()
        for k in ("review_reference", "authorized_by", "authorized_at")
    ):
        raise ValueError("Explicit external authorization metadata required")
    at = datetime.fromisoformat(authorization["authorized_at"])
    if at.utcoffset() is None or at > datetime.now(UTC):
        raise ValueError("Invalid authorization time")


def decision_context(view, prediction, state):
    snapshot = view.snapshot
    cash, quantity = Decimal(state["cash"]), Decimal(state["quantity"])
    portfolio = Portfolio(
        portfolio_id=state["identity"]["portfolio_id"],
        mode="HISTORICAL_REPLAY",
        strategy="LLM_AGENT",
        base_currency="BTC",
        quote_currency="USDT",
        initial_capital="50000",
        cash=cash,
        quantity_btc=quantity,
        average_entry_price=state["entry_price"],
        valuation_price=snapshot.close,
        equity=cash + quantity * snapshot.close,
        updated_at=view.cutoff,
    )
    return DecisionContext(snapshot, prediction, portfolio, view.cutoff)


class AuthenticComposition:
    def __init__(self, academic, authorization):
        self.academic = academic
        self.data = HistoricalData(academic.replay_candles())
        self.authorization = authorization
        self.forecast = None
        self.llm = None
        self.started = time.monotonic()
        self.last_progress = 0

    def authorize(self, store):
        manifest = store.manifest()
        validate_authorization(manifest, self.authorization)
        if (
            manifest["source_identity"] != source_identity()
            or manifest["dataset_hashes"] != HASHES
            or manifest["dataset_fingerprint"] != self.data.fingerprint
            or manifest["authentic_config"] != config()
        ):
            raise ValueError("Reviewed identity changed")
        self.store, self.manifest = store, manifest
        store._rows = tuple(
            canonical(c.model_dump(mode="json")) for c in self.academic.replay_candles()
        )
        resources()

    def binding(self, state, kind):
        return dict(
            experiment=str(self.store.id),
            dataset=self.manifest["dataset_fingerprint"],
            identity=state["identity"],
            date=state["target_date"],
            context=state["context"],
            portfolio={
                k: state[k] for k in ("cash", "quantity", "entry_price", "position_id")
            },
            model=self.manifest["protocol"]["models"],
            configuration=self.manifest["authentic_config_fingerprint"],
            predictions=state.get("predictions") if kind == "QWEN3" else None,
            kind=kind,
        )

    def transition(self, state, phase, view):
        from app.replay.strategies import reference
        from app.schemas.prediction import Prediction

        strategy = state["identity"]["strategy"]
        passive = strategy in ("CASH", "BUY_AND_HOLD")
        if phase == "PREDICTION_PERSISTED":
            started = time.monotonic()

            def predict():
                import numpy as np

                from app.forecasting.service import ForecastService

                if self.forecast is None:
                    self.forecast = ForecastService().initialize()
                result = self.forecast.predict(view.snapshot)
                linear = self.manifest["linear"]
                value = float(
                    np.asarray(view.snapshot.returns20, dtype=np.float64)
                    @ np.asarray(linear["coefficients"], dtype=np.float64)
                    + linear["intercept"]
                )
                return dict(
                    lstm=result.model_dump(mode="json"),
                    values={
                        "LSTM_ENSEMBLE": str(result.predicted_return),
                        "LINEAR_REFERENCE": str(value),
                        "ZERO_RETURN": "0",
                    },
                )

            receipt = (
                None
                if passive
                else self.store.inference(self.binding(state, "PREDICTORS"), predict)
            )
            state["predictions"] = dict(
                values={} if passive else receipt["result"]["values"],
                lstm=None if passive else receipt["result"]["lstm"],
                generated_at=datetime.now(UTC).isoformat(),
                latency_ms=str((time.monotonic() - started) * 1000),
                identity=state["attempt"]["identity"],
                provenance=PROVENANCE,
                target_date=state["target_date"],
                source="FROZEN_LSTM_TR_LINEAR_ZERO",
            )
            state["attempt"]["status"] = (
                "NOT_APPLICABLE_PASSIVE" if passive else "PERSISTED_AUTHENTIC"
            )
            if not passive:
                state["attempts"].append(
                    state["attempt"]
                    | {
                        "event": "PREDICTION_PERSISTED",
                        "prediction_id": fingerprint(receipt),
                        "target_date": state["target_date"],
                    }
                )
            if strategy == "LLM_AGENT":
                state["proposal_attempt"] = dict(
                    attempt_id=fingerprint(self.binding(state, "QWEN3")),
                    event="START",
                    target_date=state["target_date"],
                )
                state["attempts"].append(state["proposal_attempt"])
        else:
            if passive:
                state["decision"] = None
                return
            started = time.monotonic()
            model = (
                "LINEAR_REFERENCE"
                if strategy == "LINEAR_REFERENCE"
                else "LSTM_ENSEMBLE"
            )
            action = reference(
                view.snapshot,
                Decimal(state["quantity"]),
                Decimal(state["predictions"]["values"][model]),
            )
            state["decision"] = dict(
                action=action,
                reference_action=action,
                source="NATIVE_REFERENCE",
                provenance=PROVENANCE,
            )
            if strategy == "LLM_AGENT":
                prediction = Prediction.model_validate(state["predictions"]["lstm"])
                context = decision_context(view, prediction, state)

                def propose():
                    from app.replay.local_llm import ReplayLLM

                    if self.llm is None:
                        self.llm = ReplayLLM()
                    self.llm.begin_attempt(
                        lambda: self.store.mark_submission(
                            fingerprint(self.binding(state, "QWEN3"))
                        )
                    )
                    result = self.llm.propose(context)
                    return dict(
                        proposal=result.proposal.model_dump(mode="json"),
                        obtained=result.obtained,
                        evidence=result.evidence,
                    )

                receipt = self.store.inference(
                    self.binding(state, "QWEN3"),
                    propose,
                    failure_evidence=lambda: (
                        {} if self.llm is None else self.llm.failure_evidence()
                    ),
                )
                value = receipt["result"]
                inference_id = fingerprint(receipt)
                state["inference_evidence"] = dict(
                    identity=inference_id, **value, provenance=PROVENANCE
                )
                state["inferences"].append(
                    dict(
                        identity=inference_id,
                        **value,
                        target_date=state["target_date"],
                        provenance=PROVENANCE,
                    )
                )
                for name, result in value["obtained"].items():
                    state["tools"].append(
                        dict(
                            inference_id=inference_id,
                            name=name,
                            arguments={},
                            result=result,
                            target_date=state["target_date"],
                            provenance=PROVENANCE,
                        )
                    )
                state["decision"].update(
                    value["proposal"],
                    source="QWEN3_GROUNDED",
                    authentic_inference_identity=inference_id,
                )
                state["attempts"].append(
                    state["proposal_attempt"]
                    | {"event": "PROPOSAL_PERSISTED", "inference_id": inference_id}
                )
            state["decision"].update(
                context_fingerprint=fingerprint(state["context"]),
                inference_identity=state["predictions"]["identity"],
                recorded_at=datetime.now(UTC).isoformat(),
                decision_latency_ms=str((time.monotonic() - started) * 1000),
            )

    def label(self, state, phase):
        # Only freshly created records are labelled; never rewrite persisted history.
        for key in ("context", "opening", "attempt"):
            value = state.get(key)
            if isinstance(value, dict) and value.get("provenance") == "SYNTHETIC_TEST":
                value["provenance"] = PROVENANCE
        if phase == "PREDICTION_STARTED" and state["identity"]["strategy"] not in (
            "CASH",
            "BUY_AND_HOLD",
        ):
            state["attempt"].update(
                status="STARTED_AUTHENTIC", inference_kind="FROZEN_LOCAL_MODELS"
            )
        for key in ("contexts", "attempts"):
            history = state[key]
            for value in getattr(history, "pending", []):
                if value.get("provenance") == "SYNTHETIC_TEST":
                    value["provenance"] = PROVENANCE
                if value.get("status") == "STARTED_SYNTHETIC":
                    value.update(
                        status="STARTED_AUTHENTIC", inference_kind="FROZEN_LOCAL_MODELS"
                    )
                if key == "contexts" and "context" in value:
                    value["context_id"] = fingerprint(value["context"])

    def recovery_check(self, store, con, uncertain):
        # A valid independent receipt can be reused. A sent call without result
        # is never sent again, even after Ctrl+C or Windows restart.
        for head in uncertain:
            state = head["state"]
            kind = "QWEN3" if head["phase"] == "PREDICTION_PERSISTED" else "PREDICTORS"
            key = fingerprint(self.binding(state, kind))
            sent = con.execute(
                "SELECT 1 FROM inference_attempts WHERE identity=?", (key,)
            ).fetchone()
            result = con.execute(
                "SELECT 1 FROM inference_results WHERE identity=?", (key,)
            ).fetchone()
            if sent and not result and not store.proven_not_sent(con, key):
                raise ValueError("UNCERTAIN_INFERENCE_DOCUMENTED_RESOLUTION_REQUIRED")

    def recover(self, store, con):
        for failure in store.failures(con):
            if failure["recovery"] is None:
                head = store.latest(con, failure["combination"])
                if head:
                    self.recovery_check(store, con, [head])
        with con:
            con.execute(
                (
                    "INSERT INTO recoveries(failure_id,code,recorded_at) SELECT att"
                    "empt,?,? FROM failures WHERE attempt NOT IN (SELECT failure_id"
                    " FROM recoveries)"
                ),
                (
                    "EXPLICIT_AUTHENTIC_RESUME_NO_UNCERTAIN_RETRY",
                    datetime.now(UTC).isoformat(),
                ),
            )

    def progress(self, store, con, event):
        if (
            time.monotonic() - self.last_progress < 5
            and event["phase"] != "DAY_FINALIZED"
        ):
            return
        self.last_progress = time.monotonic()
        value = progress(store, con) | dict(
            resources=resources(),
            elapsed_this_session_seconds=time.monotonic() - self.started,
        )
        print(canonical(value), flush=True)
        path = store.directory / "progress.json"
        temp = path.with_suffix(".tmp")
        temp.write_text(canonical(value) + "\n", encoding="utf-8")
        temp.replace(path)

    def close(self):
        if self.llm is not None:
            self.llm.close()


def progress(store, con):
    from app.replay.pause import status as pause_status

    heads = [
        dict(r)
        for r in con.execute(
            "SELECT combination,target,phase,sequence,recorded_at, "
            "json_extract(payload,'$.target_date') AS date FROM journal "
            "WHERE sequence IN (SELECT MAX(sequence) FROM journal GROUP BY combination)"
        )
    ]
    completed = sum(
        r["target"] if r["phase"] == "DAY_FINALIZED" else r["target"] - 1 for r in heads
    )
    valid, latency = con.execute(
        "SELECT COUNT(*),AVG(r.latency) FROM inference_results r "
        "JOIN inference_attempts a USING(identity) WHERE a.kind='QWEN3'"
    ).fetchone()
    failed = con.execute("SELECT COUNT(*) FROM failures").fetchone()[0]
    first = con.execute(
        "SELECT recorded_at FROM journal ORDER BY sequence LIMIT 1"
    ).fetchone()
    targets = store.manifest()["target_count"]
    return dict(
        **pause_status(store),
        experiment_id=str(store.id),
        combinations=heads,
        completed_days=completed,
        expected_days=targets * 10,
        valid_inferences=valid,
        failed_attempts=failed,
        wall_elapsed_seconds_including_pauses=None
        if first is None
        else (datetime.now(UTC) - datetime.fromisoformat(first[0])).total_seconds(),
        remaining_inference_seconds_estimate=None
        if latency is None
        else latency * (targets * 2 - valid),
        estimate_scope="observed Qwen latency; excludes other phases and downtime",
        checkpoint=max((h["sequence"] for h in heads), default=0),
    )
