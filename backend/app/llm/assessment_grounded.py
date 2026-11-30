"""Fixed grounded-selection acceptance route, without financial effects."""

import hashlib
import json

from app.llm.config import ROOT, LLMConfig
from app.llm.errors import Failure, LLMError
from app.llm.grounded_reasons import build_options, contextual_schema, validate
from app.llm.resources import FLOOR_BYTES, REDUCED_START_BYTES
from app.llm.tools import NAMES, execute

VERSION = "011.7-grounded-assessment-v1"


def paths(suite):
    directory = ROOT / "docs/evidence"
    if suite not in ("compatibility", "known", "new"):
        raise ValueError("No arbitrary stage")
    return (
        directory / f"llm-011.7-{suite}.json",
        directory / f"llm-011.7-{suite}-review.json",
        directory / f"llm-011.7-{suite}-context.json",
    )


def rubric():
    path = ROOT / "backend/tests/fixtures/llm_rubric_011_7.json"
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
    config = LLMConfig.load("qwen3-4b-2048-grounded-v1")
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
    if data.get("evaluation_methodology") != VERSION:
        raise ValueError("Grounded cases require their own methodology")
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
        facts, options = build_options(
            case["prepared_final"]["original_tool_results"], context
        )
        if (
            case["prepared_final"]["grounded_options"] != [o.audit() for o in options]
            or case["prepared_final"]["facts"] != facts
            or case["prepared_final"]["schema"] != contextual_schema(context, options)
        ):
            raise ValueError("Grounded options changed or belong to another context")
        selection_trace = [
            t["message"]
            for t in case["diagnostic_messages_synthetic_context_only"]
            if t["phase"] == "grounded_selection"
        ]
        if (
            len(selection_trace) != 1
            or selection_trace[0]["selection_by"] != "LLM"
            or selection_trace[0]["text_authored_by"] != "backend"
        ):
            raise ValueError("Missing explicit LLM selection/backend authorship trace")
        result = case["result"]
        validate(
            json.dumps(result["proposal"]),
            context,
            case["prepared_final"]["original_tool_results"],
        )
        matching = next(
            o
            for o in options
            if o.action == result["proposal"]["action"]
            and o.text == result["proposal"]["reason"]
        )
        if selection_trace[0]["selected_option"] != matching.audit():
            raise ValueError("Selected option trace does not match actual proposal")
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
        not config.is_grounded
        or suite not in ("compatibility", "known", "new")
        or config != LLMConfig.load("qwen3-4b-2048-grounded-v1")
    ):
        raise LLMError(Failure.CONFIG)
    if suite == "compatibility":
        return
    previous = "compatibility" if suite == "known" else "known"
    try:
        source, review, _ = paths(previous)
        if assess(source, review) != 0:
            raise ValueError("Required prior stage failed")
    except (OSError, ValueError, KeyError, TypeError, LLMError):
        raise LLMError(Failure.CONFIG) from None
