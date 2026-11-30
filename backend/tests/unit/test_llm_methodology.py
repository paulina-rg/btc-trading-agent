import hashlib
import json
import shutil

import httpx
import pytest

from app.llm import assessment_0116 as revised
from app.llm.config import LLMConfig
from app.llm.diagnostics import (
    DiagnosticClient,
    assess_saved,
    cases,
    diagnose,
    require_previous_stage,
    validation_cases,
)
from app.llm.errors import LLMError
from app.llm.resources import REDUCED_START_BYTES, MemoryGuard
from app.llm.tools import NAMES
from tests.unit.test_llm import proposal, reply


@pytest.fixture
def tree(tmp_path, monkeypatch):
    original_root = revised.ROOT
    for name in [
        "docs/evidence/llm-011.5-compatibility.json",
        "docs/evidence/llm-011.5-compatibility-review.json",
        "docs/evidence/llm-011.5-compatibility-context.json",
        "docs/evidence/llm-011.6-compatibility-reassessment.json",
        "backend/tests/fixtures/llm_rubric_011_6.json",
    ]:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original_root / name, target)
    monkeypatch.setattr(revised, "ROOT", tmp_path)
    return tmp_path


def write_json(path, value):
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def review_for(report, suite, criteria_overrides=None):
    source, review, context = revised.paths(suite)
    definition, digest = revised.rubric()
    raw = source.read_bytes()
    records = []
    for c in report["cases"]:
        criteria = dict.fromkeys(definition["mandatory_criteria"], True)
        criteria.update(criteria_overrides or {})
        records.append(
            {
                "case": c["case"],
                "mandatory_criteria": criteria,
                "pass": all(criteria.values()),
                "presentation_observations": dict.fromkeys(
                    definition["presentation_preferences"],
                    "Synthetic offline observation; no inference.",
                ),
            }
        )
    data = {
        "methodology_version": revised.VERSION,
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "rubric_sha256": digest,
        "prompt_version": report["prompt_version"],
        "contextual_schema_version": report["contextual_schema_version"],
        "external_approval": False,
        "operational_use_authorized": False,
        "qualitative_pass": all(c["pass"] for c in records),
        "cases": records,
    }
    write_json(review, data)
    write_json(
        context,
        {
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "pass": True,
            "allocated_context": 2048,
            "runner_truncation_flags": [0] * len(report["chat_observations"]),
        },
    )
    return data


def synthetic_known(tree, reason="Texto sintético offline."):
    config = LLMConfig.load("qwen3-4b-2048-v5")
    selected = cases() + validation_cases()
    chats = [0]
    guard = MemoryGuard(
        lambda: 6 * 1024**3,
        interval=10,
        wait=lambda _: None,
        entry_bytes=REDUCED_START_BYTES,
    )
    guard.preflight()
    guard.start()

    def handle(request):
        path = request.url.path
        if path == "/api/version":
            data = {"version": "0.40.19"}
        elif path == "/api/tags":
            data = {
                "models": [
                    {"name": config.model, "digest": config.digest, "size": 2497293803}
                ]
            }
        elif path == "/api/show":
            data = {
                "details": {"family": "qwen3", "quantization_level": "Q4_K_M"},
                "capabilities": ["completion", "tools"],
            }
        elif path == "/api/ps":
            data = {
                "models": []
                if chats[0] == 0
                else [
                    {
                        "name": config.model,
                        "digest": config.digest,
                        "context_length": 2048,
                    }
                ]
            }
        else:
            context = selected[chats[0] // 2][1]
            value = proposal(context)
            value.update(
                action="HOLD_CASH"
                if context.portfolio()["quantity_btc"] == "0"
                else "HOLD_POSITION",
                reason=reason,
            )
            data = reply(names=NAMES) if chats[0] % 2 == 0 else reply(json.dumps(value))
            data.update(
                model=config.model,
                prompt_eval_count=700,
                eval_count=100,
                prompt_eval_cached_count=0,
            )
            chats[0] += 1
        return httpx.Response(200, json=data)

    client = DiagnosticClient(config, guard, transport=httpx.MockTransport(handle))
    try:
        data = diagnose(
            client, selected, suite="known", memory_guard=guard, methodology="011.6"
        )
    finally:
        guard.close()
        client.close()
    assert data["technical_pass"]
    source, _, _ = revised.paths("known")
    write_json(source, data)
    return data


def test_historical_rejection_and_explicit_reassessment_are_separate(tree):
    source, review, _ = revised.paths("compatibility")
    original_review = source.with_name("llm-011.5-compatibility-review.json")
    before = source.read_bytes(), original_review.read_bytes()
    assert assess_saved(source, original_review) == 1
    assert assess_saved(source, review, methodology="011.6") == 0
    assert (source.read_bytes(), original_review.read_bytes()) == before
    current = json.loads(review.read_text(encoding="utf-8"))
    assert len(current["cases"][0]["presentation_observations"]) == 4
    assert current["new_inference"] is False
    assert current["methodological_change_after_original_inference"] is True


@pytest.mark.parametrize(
    "criterion",
    [
        "sufficiently_concise_and_relevant",
        "complete_sentences_semantic",
        "no_mathematical_contradictions",
        "action_reason_coherent",
        "reference_exposure_interpreted_correctly",
        "facts_without_invention_or_contradiction",
        "no_invented_probabilities",
        "no_unsupported_financial_safety",
    ],
)
def test_mandatory_semantic_failure_is_not_demoted_to_style(tree, criterion):
    source, review, _ = revised.paths("compatibility")
    data = json.loads(review.read_text(encoding="utf-8"))
    data["cases"][0]["mandatory_criteria"][criterion] = False
    data["cases"][0]["pass"] = False
    data["qualitative_pass"] = False
    write_json(review, data)
    # Enforce explicit semantic verdicts; this is not an NLP classifier.
    assert assess_saved(source, review, methodology="011.6") == 1


@pytest.mark.parametrize(
    "mutation",
    [
        "missing_criterion",
        "wrong_source_hash",
        "wrong_rubric_hash",
        "missing_style",
        "external_approval",
        "inconsistent_verdict",
    ],
)
def test_incomplete_or_invalid_reassessment_cannot_authorize(tree, mutation):
    source, review, _ = revised.paths("compatibility")
    data = json.loads(review.read_text(encoding="utf-8"))
    if mutation == "missing_criterion":
        data["cases"][0]["mandatory_criteria"].pop("no_invented_probabilities")
    if mutation == "wrong_source_hash":
        data["source_sha256"] = "0" * 64
    if mutation == "wrong_rubric_hash":
        data["rubric_sha256"] = "0" * 64
    if mutation == "missing_style":
        data["cases"][0]["presentation_observations"].pop("minor_redundancy")
    if mutation == "external_approval":
        data["external_approval"] = True
    if mutation == "inconsistent_verdict":
        data["qualitative_pass"] = False
    write_json(review, data)
    with pytest.raises((ValueError, KeyError)):
        assess_saved(source, review, methodology="011.6")


def test_modified_original_evidence_rejected_even_if_review_rehashed(tree):
    source, review, _ = revised.paths("compatibility")
    source.write_bytes(source.read_bytes() + b" ")
    data = json.loads(review.read_text(encoding="utf-8"))
    data["source_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    write_json(review, data)
    with pytest.raises(ValueError):
        assess_saved(source, review, methodology="011.6")


@pytest.mark.parametrize(
    "bad_path", ["outside.json", "llm-011.5-compatibility-review.json"]
)
def test_no_arbitrary_review_route(tree, bad_path):
    source, review, _ = revised.paths("compatibility")
    arbitrary = review.with_name(bad_path)
    with pytest.raises(ValueError):
        assess_saved(source, arbitrary, methodology="011.6")


def test_known_gate_accepts_reassessment_but_eh_requires_ten(tree):
    config = LLMConfig.load("qwen3-4b-2048-v5")
    require_previous_stage(config, "known", methodology="011.6")
    with pytest.raises(LLMError):
        require_previous_stage(config, "new", methodology="011.6")
    with pytest.raises(LLMError):
        require_previous_stage(config, "compatibility", methodology="011.6")
    with pytest.raises(LLMError):
        require_previous_stage(config, "known")


def test_complete_synthetic_known_route_can_open_eh_without_financial_effects(tree):
    data = synthetic_known(tree)
    review_for(data, "known")
    require_previous_stage(
        LLMConfig.load("qwen3-4b-2048-v5"), "new", methodology="011.6"
    )
    assert len(data["cases"]) == 10
    assert data["operational_use_authorized"] is False


@pytest.mark.parametrize(
    "mutation",
    [
        "reason_451",
        "missing_case",
        "wrong_identity",
        "wrong_options",
        "memory_abort",
        "low_memory",
        "context_hash",
    ],
)
def test_pending_gate_rejects_invalid_known_evidence(tree, mutation):
    data = synthetic_known(tree)
    if mutation == "reason_451":
        data["cases"][0]["result"]["proposal"]["reason"] = "x" * 451
    if mutation == "missing_case":
        data["cases"].pop()
    if mutation == "wrong_identity":
        data["digest"] = "0" * 64
    if mutation == "wrong_options":
        data["effective_options"]["num_ctx"] = 4096
    if mutation == "memory_abort":
        data["resource_abort"] = True
    if mutation == "low_memory":
        data["physical_memory_samples"][0]["available_physical_bytes"] = 1
    source, review, context = revised.paths("known")
    write_json(source, data)
    review_for(data, "known")
    if mutation == "context_hash":
        value = json.loads(context.read_text(encoding="utf-8"))
        value["source_sha256"] = "0" * 64
        write_json(context, value)
    with pytest.raises(LLMError):
        require_previous_stage(
            LLMConfig.load("qwen3-4b-2048-v5"), "new", methodology="011.6"
        )


def test_methodology_names_are_strict(tree):
    source, review, _ = revised.paths("compatibility")
    with pytest.raises(ValueError):
        assess_saved(source, review, methodology="skip")
    with pytest.raises(LLMError):
        require_previous_stage(
            LLMConfig.load("qwen3-4b-2048-v5"), "known", methodology="skip"
        )
