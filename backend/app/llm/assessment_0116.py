"""Explicit revised acceptance route; no changes to prompts or financial effects."""

import hashlib
import json

from app.llm.config import ROOT, LLMConfig
from app.llm.errors import Failure, LLMError
from app.llm.resources import FLOOR_BYTES, REDUCED_START_BYTES
from app.llm.tools import NAMES, execute
from app.llm.validation import validate_contextual_v5

VERSION = "011.6-qualitative-v2"
COMPATIBILITY_SHA256 = (
    "ad5506501192d24a07ec0567497312a01bc74105461059060038a2f250012208"
)


def paths(suite):
    directory = ROOT / "docs/evidence"
    if suite == "compatibility":
        return (
            directory / "llm-011.5-compatibility.json",
            directory / "llm-011.6-compatibility-reassessment.json",
            directory / "llm-011.5-compatibility-context.json",
        )
    if suite not in ("known", "new"):
        raise ValueError("No arbitrary stage")
    return (
        directory / f"llm-011.6-{suite}.json",
        directory / f"llm-011.6-{suite}-review.json",
        directory / f"llm-011.6-{suite}-context.json",
    )


def rubric():
    path = ROOT / "backend/tests/fixtures/llm_rubric_011_6.json"
    raw = path.read_bytes()
    data = json.loads(raw)
    if data["version"] != VERSION:
        raise ValueError("Wrong fixed rubric version")
    return data, hashlib.sha256(raw).hexdigest()


def expected_cases(suite):
    from app.llm.diagnostics import VALIDATION_FIXTURE, cases, validation_cases

    if suite == "compatibility":
        return cases()[:1]
    if suite == "known":
        return cases() + validation_cases()
    return validation_cases(VALIDATION_FIXTURE.with_name("llm_validation_011_2.json"))


def validate_evidence(data, raw, suite):
    config = LLMConfig.load("qwen3-4b-2048-v5")
    if (
        data["model"] != config.model
        or data["digest"] != config.digest
        or data["prompt_version"] != config.prompt_version
        or data["contextual_schema_version"] != config.contextual_schema_version
        or data["diagnostic_profile"] != config.diagnostic_profile
        or data["effective_options"] != config.options
        or data["ollama_version"] != config.ollama_version
        or data["technical_pass"] is not True
        or data.get("resource_abort")
        or data.get("critical_abort")
        or data.get("operational_use_authorized", False) is not False
    ):
        raise ValueError("Identity, experiment or technical failure")
    if suite == "compatibility":
        if hashlib.sha256(raw).hexdigest() != COMPATIBILITY_SHA256:
            raise ValueError("Original compatibility evidence changed")
    elif data.get("evaluation_methodology") != VERSION:
        raise ValueError("Pending cases require the explicit revised methodology")
    samples = data["physical_memory_samples"]
    if not samples or any(
        type(s["available_physical_bytes"]) is not int
        or s["available_physical_bytes"] < FLOOR_BYTES
        for s in samples
    ):
        raise ValueError("Invalid physical memory evidence")
    entry = [s for s in samples if s["stage"] == "preflight"]
    loads = [s for s in samples if s["stage"] == "before_model_load"]
    if (
        len(entry) != 3
        or not loads
        or any(
            s["available_physical_bytes"] < REDUCED_START_BYTES for s in entry + loads
        )
    ):
        raise ValueError("Entry/load guard not satisfied")
    selected = expected_cases(suite)
    if [c["case"] for c in data["cases"]] != [name for name, _ in selected]:
        raise ValueError("Incomplete or different required cases")
    for case, (_, context) in zip(data["cases"], selected, strict=True):
        if case["valid"] is not True or case["context"] != {
            "market": context.market(),
            "portfolio": context.portfolio(),
            "reference": context.reference(),
        }:
            raise ValueError("Case inputs or validity changed")
        result = case["result"]
        validate_contextual_v5(json.dumps(result["proposal"]), context)
        if (
            type(result["total_seconds"]) not in (int, float)
            or not 0 <= result["total_seconds"] <= 180
            or sorted(result["tool_names"]) != sorted(NAMES)
            or sorted(case["native_tools_requested"]) != sorted(NAMES)
            or sorted(e["name"] for e in result["tool_events"]) != sorted(NAMES)
            or any(e["status"] != "success" for e in result["tool_events"])
            or case["prepared_final"]["original_tool_results"]
            != {name: execute(name, context) for name in NAMES}
        ):
            raise ValueError("Tools, source data or temporal budget not verified")
    observations = data["chat_observations"]
    if len(observations) < 2 * len(selected):
        raise ValueError("Missing complete phase observations")
    for observation in observations:
        response = observation["response"]
        count, generated = response["prompt_eval_count"], response["eval_count"]
        if (
            observation["request"]["options"] != config.options
            or observation["request"]["model"] != config.model
            or observation["response_received"] is not True
            or response["done"] is not True
            or response["done_reason"] != "stop"
            or type(count) is not int
            or type(generated) is not int
            or not 0 <= generated <= 512
            or not 0 < count <= 2048 - 512
        ):
            raise ValueError("Incomplete response or insufficient token margin")
    models = data["running_models_after"]["models"]
    if len(models) != 1 or any(
        m["digest"] != config.digest or m["context_length"] != 2048 for m in models
    ):
        raise ValueError("Assigned context not verified")


def assess(report_path, review_path):
    pairs = {paths(s)[0].resolve(): s for s in ("compatibility", "known", "new")}
    suite = pairs.get(report_path.resolve())
    if suite is None or review_path.resolve() != paths(suite)[1].resolve():
        raise ValueError("Only fixed revised evidence/review pairs are permitted")
    raw = report_path.read_bytes()
    data = json.loads(raw)
    validate_evidence(data, raw, suite)
    review = json.loads(review_path.read_text(encoding="utf-8"))
    definition, rubric_hash = rubric()
    if (
        review["methodology_version"] != VERSION
        or review["source_sha256"] != hashlib.sha256(raw).hexdigest()
        or review["rubric_sha256"] != rubric_hash
        or review["prompt_version"] != data["prompt_version"]
        or review["contextual_schema_version"] != data["contextual_schema_version"]
        or review["external_approval"] is not False
        or review["operational_use_authorized"] is not False
        or [c["case"] for c in review["cases"]] != [c["case"] for c in data["cases"]]
    ):
        raise ValueError("Revised review does not match fixed evidence and rubric")
    for case in review["cases"]:
        criteria = case["mandatory_criteria"]
        style = case["presentation_observations"]
        if (
            set(criteria) != set(definition["mandatory_criteria"])
            or not all(type(v) is bool for v in criteria.values())
            or type(case["pass"]) is not bool
            or case["pass"] != all(criteria.values())
            or set(style) != set(definition["presentation_preferences"])
            or any(not isinstance(v, str) or not v.strip() for v in style.values())
        ):
            raise ValueError("Every mandatory criterion and style observation required")
    passed = all(c["pass"] for c in review["cases"])
    if (
        type(review["qualitative_pass"]) is not bool
        or review["qualitative_pass"] != passed
    ):
        raise ValueError("Inconsistent revised verdict")
    context_path = paths(suite)[2]
    context = json.loads(context_path.read_text(encoding="utf-8"))
    if (
        context["source_sha256"] != hashlib.sha256(raw).hexdigest()
        or context["pass"] is not True
        or context["allocated_context"] != 2048
        or len(context["runner_truncation_flags"]) != len(data["chat_observations"])
        or any(context["runner_truncation_flags"])
    ):
        raise ValueError("Context review missing, stale or failed")
    print(
        json.dumps(
            {
                "methodology_version": VERSION,
                "qualitative_pass": passed,
                "external_approval": False,
                "operational_use_authorized": False,
            }
        )
    )
    return 0 if passed else 1


def require_stage(config, suite):
    if (
        not config.is_v5
        or suite not in ("known", "new")
        or config != LLMConfig.load("qwen3-4b-2048-v5")
    ):
        raise LLMError(Failure.CONFIG)
    previous = "compatibility" if suite == "known" else "known"
    try:
        source, review, _ = paths(previous)
        if assess(source, review) != 0:
            raise ValueError("Required prior stage failed")
    except (OSError, ValueError, KeyError, TypeError, LLMError):
        raise LLMError(Failure.CONFIG) from None
