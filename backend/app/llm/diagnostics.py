"""Diagnóstico voluntario, seis casos fijos; sin MEXC, SQLite ni órdenes."""

import argparse
import hashlib
import json
import time
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from decimal import Context, Decimal, localcontext
from pathlib import Path
from statistics import stdev
from uuid import UUID

from app.forecasting.config import FIXTURE, FIXTURE_HASH
from app.llm.client import OllamaClient
from app.llm.config import QWEN3_TAG, LLMConfig
from app.llm.context import DecisionContext
from app.llm.errors import Failure, LLMError
from app.llm.resources import MemoryGuard
from app.llm.service import LLMService
from app.market.indicators import build_snapshot
from app.schemas.market import MarketCandle, MarketSnapshot
from app.schemas.portfolio import Portfolio
from app.schemas.prediction import Prediction


class DiagnosticClient(OllamaClient):
    """Synthetic diagnostic trace; requests unchanged, no thinking text retained."""

    def __init__(self, config, guard, **kwargs):
        super().__init__(config, **kwargs)
        self.guard = guard
        self.chat_observations = []

    def _request(self, method, endpoint, body=None, deadline=None):
        self.guard.check("before_diagnostic_query_" + endpoint)
        record = None
        if endpoint == "/api/chat":
            record = {
                "started_at": datetime.now(UTC).isoformat(),
                "request": body,
                "response_received": False,
            }
            self.chat_observations.append(record)
        try:
            data = super()._request(method, endpoint, body, deadline)
        except LLMError as error:
            if record is not None:
                record["error"] = error.failure.value
            raise
        if record is not None:
            record.update(
                response_received=True,
                received_at=datetime.now(UTC).isoformat(),
                response={
                    key: data[key]
                    for key in (
                        "model",
                        "done",
                        "done_reason",
                        "prompt_eval_count",
                        "prompt_eval_cached_count",
                        "eval_count",
                        "total_duration",
                        "load_duration",
                        "prompt_eval_duration",
                        "eval_duration",
                    )
                    if key in data
                },
            )
            message = data.get("message", {})
            if isinstance(message, dict):
                record["response"]["message"] = {
                    key: message[key]
                    for key in ("role", "content", "tool_calls")
                    if key in message
                }
                record["thinking_field_present"] = "thinking" in message
        self.guard.check("after_diagnostic_query_" + endpoint)
        return data


def cases():
    """No precios actuales: cinco contextos artificiales y una ventana aprobada."""
    raw = FIXTURE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != FIXTURE_HASH:
        raise ValueError("Historical fixture hash mismatch")
    historical = json.loads(raw)
    snapshot = build_snapshot(
        [MarketCandle.model_validate(c) for c in historical["candles"]]
    )
    specs = [
        ("synthetic-cash-favorable", "110", "100.5", 0.001, False),
        ("synthetic-cash-unfavorable", "90", "99.5", -0.001, False),
        ("synthetic-long-favorable", "110", "100.5", 0.001, True),
        ("synthetic-long-unfavorable", "90", "99.5", -0.001, True),
        ("synthetic-conflicting-near-threshold", "90", "99.5", 0.00051, False),
        (
            "historical-parity-2026-11-18",
            None,
            None,
            float(historical["expected"]["ensemble_return"]),
            False,
        ),
    ]
    prepared = []
    for name, close, sma, forecast, long in specs:
        observed = datetime(2020, 1, 1, tzinfo=UTC)
        if close is None:
            market = snapshot
            observed = datetime(2026, 11, 18, tzinfo=UTC)
        else:
            # Ventanas artificiales coherentes: 90..110 o 110..90, 21 cierres.
            closes = range(90, 111) if close == "110" else range(110, 89, -1)
            with localcontext(Context(prec=50)):
                returns = [
                    float(Decimal(b) / Decimal(a) - 1)
                    for a, b in zip(closes, list(closes)[1:])
                ]
            market = MarketSnapshot(
                symbol="BTCUSDT",
                candle_date=observed.date(),
                close=close,
                sma20=sma,
                returns20=returns,
                sma20_distance=float(close) / float(sma) - 1,
                volatility20=stdev(returns),
            )
        cutoff = observed + timedelta(days=1)
        portfolio = Portfolio(
            portfolio_id=UUID(int=1),
            mode="HISTORICAL_REPLAY",
            strategy="LLM_AGENT",
            base_currency="BTC",
            quote_currency="USDT",
            initial_capital="50000",
            cash="49000" if long else "50000",
            quantity_btc="10" if long else "0",
            average_entry_price="100" if long else None,
            valuation_price=close if long else None,
            equity=str(49000 + 10 * int(close)) if long else "50000",
            updated_at=cutoff,
        )
        prediction = Prediction(
            prediction_id=UUID(int=2),
            symbol="BTCUSDT",
            observed_candle_date=market.candle_date,
            target_date=cutoff.date(),
            predicted_return=forecast,
            model_version="lstm-v1",
            generated_at=datetime.now(UTC),
        )
        prepared.append((name, DecisionContext(market, prediction, portfolio, cutoff)))
    return prepared


VALIDATION_FIXTURE = (
    Path(__file__).resolve().parents[2] / "tests/fixtures/llm_validation_011_1.json"
)


def validation_cases(fixture_path=VALIDATION_FIXTURE):
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    prepared = []
    for spec in fixture["cases"]:
        observed = datetime.fromisoformat(spec["observed_date"]).replace(tzinfo=UTC)
        cutoff = observed + timedelta(days=1)
        candles = []
        for index, close in enumerate(spec["closes"]):
            opened = observed - timedelta(days=20 - index)
            candles.append(
                MarketCandle(
                    symbol="BTCUSDT",
                    interval="1d",
                    candle_date=opened.date(),
                    open_time=opened,
                    close_time=opened + timedelta(days=1),
                    open=str(close),
                    high=str(close),
                    low=str(close),
                    close=str(close),
                    volume_base="0",
                    volume_quote="0",
                )
            )
        market = build_snapshot(candles)
        state = fixture["portfolio_convention"][spec["position"]]
        with localcontext(Context(prec=50)):
            equity = (
                Decimal(state["cash"]) + Decimal(state["quantity_btc"]) * market.close
            )
        portfolio = Portfolio(
            portfolio_id=UUID(int=1),
            mode="HISTORICAL_REPLAY",
            strategy="LLM_AGENT",
            base_currency="BTC",
            quote_currency="USDT",
            initial_capital="50000",
            **state,
            valuation_price=market.close,
            equity=equity,
            updated_at=cutoff,
        )
        prediction = Prediction(
            prediction_id=UUID(int=2),
            symbol="BTCUSDT",
            observed_candle_date=market.candle_date,
            target_date=cutoff.date(),
            predicted_return=spec["predicted_return"],
            model_version="lstm-v1",
            generated_at=datetime.now(UTC),
        )
        prepared.append(
            (spec["name"], DecisionContext(market, prediction, portfolio, cutoff))
        )
    return prepared


def diagnose(
    client,
    selected_cases,
    *,
    suite="regression",
    checkpoint=None,
    memory_guard=None,
    methodology="historical",
):
    if methodology not in ("historical", "011.6", "011.7"):
        raise LLMError(Failure.CONFIG)
    report = {
        "diagnostic_version": "011.7-grounded-v1"
        if client.config.is_grounded
        else "011.5-v1"
        if client.config.is_v5
        else "011.4-v1"
        if client.config.diagnostic_profile == "qwen3-2048"
        else "011.3-v1"
        if client.config.model == QWEN3_TAG
        else "011.1-v1",
        "generated_at": datetime.now(UTC).isoformat(),
        "data": "development/regression or artificial validation contexts; no TE",
        "suite": suite,
        "base_url": client.config.base_url,
        "model": client.config.model,
        "digest": client.config.digest,
        "cases": [],
        "technical_pass": False,
        "prompt_version": client.config.prompt_version,
        "contextual_schema_version": client.config.contextual_schema_version,
        "diagnostic_only": True,
        "effective_options": client.config.options,
        "diagnostic_profile": client.config.diagnostic_profile,
    }
    if hasattr(client, "chat_observations"):
        report["chat_observations"] = client.chat_observations
    if methodology == "011.6":
        from app.llm.assessment_0116 import VERSION as METHOD_VERSION

        report["diagnostic_version"] = "011.6-v1"
        report["evaluation_methodology"] = METHOD_VERSION
        report["operational_use_authorized"] = False
        report["external_approval"] = False
    if client.config.is_grounded:
        from app.llm.assessment_grounded import VERSION as GROUNDED_METHOD

        if methodology != "011.7":
            raise LLMError(Failure.CONFIG)
        report["evaluation_methodology"] = GROUNDED_METHOD
        report["operational_use_authorized"] = False
        report["external_approval"] = False
    # Metadatos observados; estas consultas no cargan el modelo.
    installed, info = client.verify()
    report["ollama_version"] = client.version()["version"]
    report["installed_size_bytes"] = installed.get("size")
    report["details"] = info.get("details")
    report["capabilities"] = info.get("capabilities")
    report["license_sha256"] = hashlib.sha256(
        info.get("license", "").encode("utf-8")
    ).hexdigest()
    trace = []

    def observe(phase, message, metrics):
        # Solo esta utilidad con entradas artificiales conserva respuestas acotadas.
        trace.append({"phase": phase, "message": message, "metrics": metrics})
        if memory_guard is not None:
            memory_guard.check("phase_" + phase)

    service = LLMService(client, diagnostic_observer=observe)
    loaded_before = client.ps()
    report["running_models_before"] = loaded_before
    for name, context in selected_cases:
        trace = []
        started = time.monotonic()
        record = {
            "case": name,
            "model_state_before": "loaded"
            if loaded_before.get("models")
            else "unloaded",
            "context": {
                "market": context.market(),
                "portfolio": context.portfolio(),
                "reference": context.reference(),
            },
        }
        try:
            if memory_guard is not None and not loaded_before.get("models"):
                memory_guard.before_load()
            result = (
                service.propose(context)
                if memory_guard is None
                else memory_guard.call(lambda: service.propose(context))
            )
            value = asdict(result)
            value["proposal"] = result.proposal.model_dump(mode="json")
            value["generated_at"] = result.generated_at.isoformat()
            record.update(result=value, valid=True)
        except LLMError as error:
            record.update(valid=False, error=error.failure.value)
            if methodology in ("011.6", "011.7") and error.failure in (
                Failure.CONFIG,
                Failure.MODEL,
                Failure.DIGEST,
                Failure.UNAVAILABLE,
                Failure.MISSING,
                Failure.BUDGET,
                Failure.TIMEOUT,
            ):
                report["critical_abort"] = True
        record["observed_total_seconds"] = time.monotonic() - started
        record["diagnostic_messages_synthetic_context_only"] = trace
        prepared = [t["message"] for t in trace if t["phase"] == "prepared_final"]
        record["prepared_final"] = prepared[0] if prepared else None
        record["native_tools_requested"] = [
            call.get("function", {}).get("name")
            for t in trace
            if t["phase"] == "tools"
            for call in t["message"].get("tool_calls", [])
        ]
        report["cases"].append(record)
        if memory_guard is not None:
            samples = memory_guard.snapshot()
            report["physical_memory_samples"] = samples
            record["physical_memory_after_proposal_bytes"] = samples[-1][
                "available_physical_bytes"
            ]
        if memory_guard is not None and memory_guard.tripped.is_set():
            report["resource_abort"] = True
            if checkpoint is not None:
                checkpoint(report)
            break
        if report.get("critical_abort"):
            if checkpoint is not None:
                checkpoint(report)
            break
        loaded_before = client.ps()
        record["running_models_after"] = loaded_before
        if checkpoint is not None:
            checkpoint(report)
        print(json.dumps({"case": name, "valid": record["valid"]}), flush=True)
    report["running_models_after"] = (
        None if report.get("resource_abort") else client.ps()
    )
    expected = {
        "regression": 6,
        "validation": 4,
        "compatibility": 1,
        "known": 10,
        "new": 4,
    }[suite]
    report["technical_pass"] = len(report["cases"]) == expected and all(
        c["valid"] for c in report["cases"]
    )
    # La rúbrica cualitativa requiere revisión humana de las respuestas guardadas.
    report["qualitative_review"] = "pending"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--assess", type=Path)
    parser.add_argument("--review", type=Path)
    parser.add_argument(
        "--methodology", choices=("historical", "011.6", "011.7"), default="historical"
    )
    parser.add_argument(
        "--profile",
        choices=(
            "previous-3b",
            "qwen3-4b",
            "qwen3-4b-2048",
            "qwen3-4b-2048-v5",
            "qwen3-4b-2048-grounded-v1",
        ),
        default="previous-3b",
    )
    parser.add_argument("--case", type=int, choices=range(1, 7))
    parser.add_argument(
        "--suite",
        choices=("regression", "validation", "compatibility", "known", "new"),
        default="regression",
    )
    args = parser.parse_args()
    if args.assess:
        if not args.review:
            parser.error("Assessment requires a separate qualitative review")
        return assess_saved(args.assess, args.review, methodology=args.methodology)
    if args.output is None:
        parser.error("Diagnostic inference requires a new output path")
    if args.methodology == "011.6":
        from app.llm.assessment_0116 import paths

        if (
            args.profile != "qwen3-4b-2048-v5"
            or args.suite not in ("known", "new")
            or args.case is not None
            or args.output.resolve() != paths(args.suite)[0].resolve()
        ):
            parser.error("011.6 permits only fixed complete pending v5 suites")
    if args.methodology == "011.7":
        from app.llm.assessment_grounded import paths

        if (
            args.profile != "qwen3-4b-2048-grounded-v1"
            or args.suite not in ("compatibility", "known", "new")
            or args.case is not None
            or args.output.resolve() != paths(args.suite)[0].resolve()
        ):
            parser.error("Grounded evaluation requires fixed complete suites")
    elif args.profile == "qwen3-4b-2048-grounded-v1":
        parser.error("Grounded profile requires its own methodology")
    # No sobrescribir evidencias anteriores, tampoco durante un checkpoint.
    if args.output.exists():
        parser.error("Output already exists; choose a new evidence path")

    def save(report):
        args.output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    guard = None
    if args.profile in (
        "qwen3-4b",
        "qwen3-4b-2048",
        "qwen3-4b-2048-v5",
        "qwen3-4b-2048-grounded-v1",
    ):
        from app.llm.resources import REDUCED_START_BYTES, START_BYTES

        guard = MemoryGuard(
            entry_bytes=REDUCED_START_BYTES
            if args.profile
            in ("qwen3-4b-2048", "qwen3-4b-2048-v5", "qwen3-4b-2048-grounded-v1")
            else START_BYTES
        )
        try:
            guard.preflight()
        except LLMError as error:
            save(
                {
                    "diagnostic_version": "011.7-preflight-v1"
                    if args.profile == "qwen3-4b-2048-grounded-v1"
                    else "011.5-preflight-v1"
                    if args.profile == "qwen3-4b-2048-v5"
                    else "011.4-preflight-v1"
                    if args.profile == "qwen3-4b-2048"
                    else "011.3-preflight-v1",
                    "requested_tag": QWEN3_TAG,
                    "profile": args.profile,
                    "error": error.failure.value,
                    "physical_memory_samples": guard.snapshot(),
                    "cases": [],
                    "technical_pass": False,
                    "identity_verified": False,
                    "inference_started": False,
                    "download_by_this_invocation": False,
                    "qualitative_review": "not_run",
                    "operational_use_authorized": False,
                }
            )
            guard.close()
            return 1
    try:
        config = LLMConfig.load(args.profile)
        if args.profile in (
            "qwen3-4b",
            "qwen3-4b-2048",
            "qwen3-4b-2048-v5",
            "qwen3-4b-2048-grounded-v1",
        ):
            require_previous_stage(config, args.suite, methodology=args.methodology)
    except LLMError as error:
        if guard is None:
            raise
        save(
            {
                "diagnostic_version": "011.7-preflight-v1"
                if args.profile == "qwen3-4b-2048-grounded-v1"
                else "011.5-preflight-v1"
                if args.profile == "qwen3-4b-2048-v5"
                else "011.4-preflight-v1"
                if args.profile == "qwen3-4b-2048"
                else "011.3-preflight-v1",
                "requested_tag": QWEN3_TAG,
                "error": error.failure.value,
                "physical_memory_samples": guard.snapshot(),
                "cases": [],
                "technical_pass": False,
                "identity_verified": False,
                "inference_started": False,
                "operational_use_authorized": False,
            }
        )
        guard.close()
        return 1
    client = (
        DiagnosticClient(config, guard) if guard is not None else OllamaClient(config)
    )
    try:
        if guard is not None:
            guard.start()
        if args.suite == "regression":
            selected = cases()
        elif args.suite == "validation":
            selected = validation_cases()
        elif args.suite == "compatibility":
            selected = cases()[:1]
        elif args.suite == "known":
            selected = cases() + validation_cases()
        else:
            selected = validation_cases(
                VALIDATION_FIXTURE.with_name("llm_validation_011_2.json")
            )
        if args.case:
            if args.case > len(selected):
                parser.error("Case outside suite")
            selected = [selected[args.case - 1]]
        report = diagnose(
            client,
            selected,
            suite=args.suite,
            checkpoint=save,
            memory_guard=guard,
            methodology=args.methodology,
        )
        save(report)
        # Pending qualitative review is not success/certification of a candidate.
        return 2 if report["technical_pass"] else 1
    except LLMError as error:
        save(
            {
                "diagnostic_version": "011.7-preflight-v1"
                if args.profile == "qwen3-4b-2048-grounded-v1"
                else "011.5-preflight-v1"
                if args.profile == "qwen3-4b-2048-v5"
                else "011.4-preflight-v1"
                if config.diagnostic_profile == "qwen3-2048"
                else "011.3-preflight-v1",
                "model": config.model,
                "digest": config.digest,
                "error": error.failure.value,
                "cases": [],
                "chat_observations": getattr(client, "chat_observations", []),
                "physical_memory_samples": guard.snapshot() if guard else [],
                "technical_pass": False,
                "operational_use_authorized": False,
            }
        )
        return 1
    finally:
        client.close()
        if guard is not None:
            guard.close()


def assess_saved(report_path, review_path, *, methodology="historical"):
    """Sin inferencia: aplicar revisión explícita a bytes exactos del informe real."""
    if methodology == "011.7":
        from app.llm.assessment_grounded import assess

        return assess(report_path, review_path)
    if methodology == "011.6":
        from app.llm.assessment_0116 import assess

        return assess(report_path, review_path)
    if methodology != "historical":
        raise ValueError("Unknown assessment methodology")
    raw = report_path.read_bytes()
    report = json.loads(raw)
    review = json.loads(review_path.read_text(encoding="utf-8"))
    if report.get("prompt_version") == "011-prompt-v5":
        rubric_path = VALIDATION_FIXTURE.with_name("llm_rubric_011_5.json")
        rubric_raw = rubric_path.read_bytes()
        rubric = json.loads(rubric_raw)
        if (
            review.get("prompt_version") != report["prompt_version"]
            or review.get("contextual_schema_version")
            != report.get("contextual_schema_version")
            or review.get("rubric_version") != rubric["version"]
            or review.get("rubric_sha256") != hashlib.sha256(rubric_raw).hexdigest()
        ):
            raise ValueError("V5 requires its own expanded rubric review")
        for case in review.get("cases", []):
            criteria = case.get("criteria", {})
            if (
                set(criteria) != set(rubric["criteria"])
                or not all(type(v) is bool for v in criteria.values())
                or case.get("pass") != all(criteria.values())
            ):
                raise ValueError("V5 review must assess every expanded criterion")
    expected = [c["case"] for c in report["cases"]]
    if (
        review.get("source_sha256") != hashlib.sha256(raw).hexdigest()
        or [c["case"] for c in review.get("cases", [])] != expected
        or type(review.get("qualitative_pass")) is not bool
        or not all(type(c.get("pass")) is bool for c in review["cases"])
    ):
        raise ValueError("Qualitative review does not match diagnostic evidence")
    passed = (
        report["technical_pass"]
        and review["qualitative_pass"]
        and all(c["pass"] for c in review["cases"])
    )
    print(
        json.dumps(
            {
                "technical_pass": report["technical_pass"],
                "qualitative_pass": review["qualitative_pass"],
                "external_approval": False,
            }
        )
    )
    return 0 if passed else 1


def require_previous_stage(config, suite, *, methodology="historical"):
    """Gates entre etapas; ninguna comparación cualitativa se aprueba sola."""
    from app.llm.config import ROOT
    from app.llm.resources import FLOOR_BYTES

    if methodology == "011.7":
        from app.llm.assessment_grounded import require_stage

        return require_stage(config, suite)
    if config.is_grounded:
        raise LLMError(Failure.CONFIG)
    if methodology == "011.6":
        from app.llm.assessment_0116 import require_stage

        return require_stage(config, suite)
    if methodology != "historical":
        raise LLMError(Failure.CONFIG)
    if suite == "compatibility":
        return
    if suite not in ("known", "new"):
        raise LLMError(Failure.CONFIG)
    previous = "compatibility" if suite == "known" else "known"
    stage = config.evidence_stage
    path = ROOT / f"docs/evidence/llm-{stage}-{previous}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        samples = data["physical_memory_samples"]
        if (
            data["model"] != config.model
            or data["digest"] != config.digest
            or data["prompt_version"] != config.prompt_version
            or data["technical_pass"] is not True
            or data.get("resource_abort")
            or (
                config.is_v5
                and (
                    data.get("contextual_schema_version")
                    != config.contextual_schema_version
                    or data.get("diagnostic_profile") != config.diagnostic_profile
                )
            )
            or (
                config.diagnostic_profile.startswith("qwen3-2048")
                and data.get("effective_options") != config.options
            )
            or not samples
            or min(s["available_physical_bytes"] for s in samples) < FLOOR_BYTES
        ):
            raise ValueError("Prior stage failed")
        if config.diagnostic_profile.startswith("qwen3-2048"):
            context_path = ROOT / f"docs/evidence/llm-{stage}-{previous}-context.json"
            context_review = json.loads(context_path.read_text(encoding="utf-8"))
            if (
                context_review.get("source_sha256")
                != hashlib.sha256(path.read_bytes()).hexdigest()
                or context_review.get("pass") is not True
                or context_review.get("allocated_context") != 2048
            ):
                raise ValueError("Context sufficiency not verified")
        expected = 1 if previous == "compatibility" else 10
        expected_names = [
            name
            for name, _ in (
                cases()[:1] if expected == 1 else cases() + validation_cases()
            )
        ]
        if (
            len(data["cases"]) != expected
            or [c["case"] for c in data["cases"]] != expected_names
            or not all(c["valid"] is True for c in data["cases"])
        ):
            raise ValueError("Incomplete prior stage")
        review = ROOT / f"docs/evidence/llm-{stage}-{previous}-review.json"
        if assess_saved(path, review) != 0:
            raise ValueError("Qualitative prior stage failed")
    except (OSError, ValueError, KeyError, TypeError):
        raise LLMError(Failure.CONFIG) from None


if __name__ == "__main__":
    raise SystemExit(main())
