import copy
import hashlib
import json

import httpx
import pytest

from app.llm.config import PREVIOUS_TAG, QWEN3_DIGEST, QWEN3_TAG, LLMConfig
from app.llm.diagnostics import assess_saved, cases, diagnose, require_previous_stage
from app.llm.errors import Failure, LLMError
from app.llm.generation import contextual_schema as schema_v4
from app.llm.generation_v5 import VERSION, contextual_schema, facts_from_tools
from app.llm.resources import FLOOR_BYTES, REDUCED_START_BYTES, MemoryGuard
from app.llm.service import LLMService
from app.llm.tools import NAMES, execute
from app.llm.validation import validate_contextual_proposal, validate_contextual_v5
from app.schemas.decision import LLMProposal
from tests.unit.test_llm import proposal, reply


def config_v5():
    return LLMConfig(
        QWEN3_TAG, QWEN3_DIGEST, "0.40.19", diagnostic_profile="qwen3-2048-v5"
    )


def obtained(context):
    return {name: execute(name, context) for name in NAMES}


def client_v5(context, action="BUY", reason="Prueba offline.", requests=None):
    config = config_v5()
    count = [0]

    def handle(request):
        if requests is not None:
            requests.append(request)
        path = request.url.path
        if path == "/api/version":
            data = {"version": "0.40.19"}
        elif path == "/api/tags":
            data = {"models": [{"name": QWEN3_TAG, "digest": QWEN3_DIGEST}]}
        elif path == "/api/show":
            data = {
                "details": {"family": "qwen3", "quantization_level": "Q4_K_M"},
                "capabilities": ["completion", "tools"],
            }
        elif path == "/api/ps":
            data = {"models": []}
        else:
            value = proposal(context)
            value.update(action=action, reason=reason)
            data = reply(names=NAMES) if count[0] == 0 else reply(json.dumps(value))
            data["model"] = QWEN3_TAG
            count[0] += 1
        return httpx.Response(200, json=data)

    from app.llm.client import OllamaClient

    return OllamaClient(config, transport=httpx.MockTransport(handle))


@pytest.mark.parametrize(
    "index,current,target,reference",
    [
        (1, "NO_BTC", "ZERO_BTC", "HOLD_CASH"),
        (0, "NO_BTC", "LONG_BTC", "BUY"),
        (3, "HAS_BTC", "ZERO_BTC", "SELL"),
        (2, "HAS_BTC", "LONG_BTC", "HOLD_POSITION"),
    ],
)
def test_four_reference_semantics_from_original_tool_results(
    index, current, target, reference
):
    context = cases()[index][1]
    raw = obtained(context)
    before = copy.deepcopy(raw)
    facts = facts_from_tools(raw)
    assert facts["current_portfolio_position"] == current
    assert facts["reference_target_exposure"] == target
    assert facts["reference_action_if_followed"] == reference
    assert raw == before
    assert "position" not in facts and "reference_signal" not in facts
    assert set(facts["compatible_actions"]) == (
        {"BUY", "HOLD_CASH"} if current == "NO_BTC" else {"SELL", "HOLD_POSITION"}
    )


@pytest.mark.parametrize(
    "forecast,close,sma,target,relation",
    [
        (0.0005, "110", "100.5", "ZERO_BTC", "EQUAL"),
        (0.0005000000000000001, "110", "100.5", "LONG_BTC", "ABOVE"),
        (0.001, "100", "100", "ZERO_BTC", "ABOVE"),
        (-0.0005, "110", "100.5", "ZERO_BTC", "BELOW"),
    ],
)
def test_strict_conditions_equalities_and_units(forecast, close, sma, target, relation):
    raw = obtained(cases()[0][1])
    m = raw[NAMES[0]]
    r = raw[NAMES[2]]
    m.update(predicted_return=forecast, close=close, sma20=sma)
    from decimal import Decimal

    r.update(
        forecast_condition=forecast > 0.0005,
        sma_condition=Decimal(close) > Decimal(sma),
        signal="LONG" if target == "LONG_BTC" else "CASH",
    )
    facts = facts_from_tools(raw)
    assert facts["reference_target_exposure"] == target
    assert facts["forecast_vs_threshold"] == relation
    assert facts["frozen_threshold_return"] == "0.0005"
    assert facts["frozen_threshold_percent"] == "0.05"
    assert facts["frozen_threshold_percent_text"] == "0.05%"
    assert Decimal(facts["forecast_return"]) * 100 == Decimal(facts["forecast_percent"])
    if close == sma:
        assert facts["close_vs_sma20"] == "EQUAL"


@pytest.mark.parametrize("index", range(6))
def test_v5_schema_only_changes_contextual_reason_maximum(index):
    context = cases()[index][1]
    before = LLMProposal.model_json_schema()
    v4 = schema_v4(context)
    v5 = contextual_schema(context)
    assert v5["properties"]["reason"]["maxLength"] == 450
    changed = copy.deepcopy(v5)
    changed["properties"]["reason"]["maxLength"] = 1000
    assert changed == v4
    assert LLMProposal.model_json_schema() == before
    assert before["properties"]["reason"]["maxLength"] == 1000


@pytest.mark.parametrize("length", [449, 450, 451, 1000])
def test_independent_reason_length_validation_without_truncation(length):
    context = cases()[0][1]
    value = proposal(context)
    value["reason"] = "x" * length
    text = json.dumps(value)
    assert len(validate_contextual_proposal(text, context).reason) == length
    if length <= 450:
        assert validate_contextual_v5(text, context).reason == value["reason"]
    else:
        with pytest.raises(LLMError) as error:
            validate_contextual_v5(text, context)
        assert error.value.failure == Failure.PROPOSAL_CONTEXT
    assert value["reason"] == "x" * length


@pytest.mark.parametrize(
    "index,action", [(0, "BUY"), (0, "HOLD_CASH"), (3, "SELL"), (3, "HOLD_POSITION")]
)
def test_both_compatible_actions_allowed_not_forced_to_reference(index, action):
    context = cases()[index][1]
    before = (
        context.summary(),
        context.market(),
        context.portfolio(),
        context.reference(),
    )
    requests = []
    reason = "Texto de prueba sin modificar."
    client = client_v5(context, action=action, reason=reason, requests=requests)
    records = []
    try:
        result = LLMService(
            client, diagnostic_observer=lambda *args: records.append(args)
        ).propose(context)
        assert result.proposal.action == action
        assert result.proposal.reason == reason
        assert result.prompt_version == "011-prompt-v5"
        assert result.contextual_schema_version == VERSION
        prepared = next(x[1] for x in records if x[0] == "prepared_final")
        assert prepared["original_tool_results"] == obtained(context)
        assert (
            context.summary(),
            context.market(),
            context.portfolio(),
            context.reference(),
        ) == before
        chats = [json.loads(r.content) for r in requests if r.url.path == "/api/chat"]
        from app.llm.prompts import SYSTEM, TOOLS_REQUEST

        assert chats[0]["messages"] == [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": TOOLS_REQUEST},
        ]
        assert chats[0]["options"] == chats[1]["options"] == config_v5().options
        assert "think" not in chats[1]
    finally:
        client.close()


def test_pipeline_rejects_451_character_reason_and_records_original():
    context = cases()[0][1]
    records = []
    client = client_v5(context, reason="x" * 451)
    try:
        with pytest.raises(LLMError):
            LLMService(
                client, diagnostic_observer=lambda *args: records.append(args)
            ).propose(context)
        raw = next(x[1]["content"] for x in records if x[0] == "proposal")
        assert json.loads(raw)["reason"] == "x" * 451
    finally:
        client.close()


def test_no_punctuation_or_semantic_repair_in_validation():
    context = cases()[0][1]
    value = proposal(context)
    value["reason"] = "La idea queda pendiente de."
    assert validate_contextual_v5(json.dumps(value), context).reason == value["reason"]
    # Semantic incompleteness must fail manual rubric review, not be repaired or
    # falsely certified by a terminal-period heuristic.
    from app.llm.diagnostics import VALIDATION_FIXTURE

    rubric = json.loads(
        VALIDATION_FIXTURE.with_name("llm_rubric_011_5.json").read_text(
            encoding="utf-8"
        )
    )
    assert "meaning" in rubric["criteria"]["complete_sentences_semantic"]


@pytest.mark.parametrize(
    "profile,prompt,schema,context",
    [
        ("previous-3b", "011-prompt-v4", "011.1-contextual-schema-v1", 4096),
        ("qwen3-4b", "011-prompt-v4", "011.1-contextual-schema-v1", 4096),
        ("qwen3-4b-2048", "011-prompt-v4", "011.1-contextual-schema-v1", 2048),
        ("qwen3-4b-2048-v5", "011-prompt-v5", VERSION, 2048),
    ],
)
def test_profiles_are_separate_and_versioned(profile, prompt, schema, context):
    config = LLMConfig.load(profile)
    assert (
        config.prompt_version == prompt and config.contextual_schema_version == schema
    )
    assert config.options["num_ctx"] == context
    assert (
        config.budget_seconds == 180
        and config.max_rounds == 3
        and config.max_calls == 6
    )
    if config.is_v5:
        assert config.memory_entry_bytes == REDUCED_START_BYTES
        assert config.evidence_stage == "011.5"


@pytest.mark.parametrize(
    "changes",
    [
        {"digest": "a" * 64},
        {"model": PREVIOUS_TAG},
        {"diagnostic_profile": "qwen3-2048-v6"},
    ],
)
def test_v5_binding_rejects_other_identity_or_version(changes):
    data = dict(
        model=QWEN3_TAG,
        digest=QWEN3_DIGEST,
        ollama_version="0.40.19",
        diagnostic_profile="qwen3-2048-v5",
    )
    data.update(changes)
    with pytest.raises(LLMError):
        LLMConfig(**data)


def test_diagnostic_metadata_uses_v5_not_v4():
    context = cases()[0][1]
    client = client_v5(context)
    try:
        report = diagnose(client, [(cases()[0][0], context)], suite="compatibility")
        assert report["diagnostic_version"] == "011.5-v1"
        assert report["prompt_version"] == "011-prompt-v5"
        assert report["contextual_schema_version"] == VERSION
    finally:
        client.close()


@pytest.mark.parametrize("mismatch", ["prompt", "schema", "profile", "review"])
def test_v4_evidence_or_review_cannot_open_v5_gate(tmp_path, monkeypatch, mismatch):
    import app.llm.config as module

    monkeypatch.setattr(module, "ROOT", tmp_path)
    config = config_v5()
    directory = tmp_path / "docs/evidence"
    directory.mkdir(parents=True)
    path = directory / "llm-011.5-compatibility.json"
    data = {
        "model": config.model,
        "digest": config.digest,
        "prompt_version": config.prompt_version,
        "contextual_schema_version": config.contextual_schema_version,
        "diagnostic_profile": config.diagnostic_profile,
        "technical_pass": True,
        "effective_options": config.options,
        "physical_memory_samples": [{"available_physical_bytes": FLOOR_BYTES}],
        "cases": [{"case": cases()[0][0], "valid": True}],
    }
    if mismatch == "prompt":
        data["prompt_version"] = "011-prompt-v4"
    if mismatch == "schema":
        data["contextual_schema_version"] = "011.1-contextual-schema-v1"
    if mismatch == "profile":
        data["diagnostic_profile"] = "qwen3-2048"
    path.write_text(json.dumps(data), encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    (directory / "llm-011.5-compatibility-context.json").write_text(
        json.dumps({"source_sha256": digest, "pass": True, "allocated_context": 2048}),
        encoding="utf-8",
    )
    (directory / "llm-011.5-compatibility-review.json").write_text(
        json.dumps(
            {
                "source_sha256": digest,
                "qualitative_pass": True,
                "cases": [{"case": cases()[0][0], "pass": True}],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(LLMError):
        require_previous_stage(config, "known")


def test_v5_guard_and_controller_keep_all_resource_limits():
    from app.llm.config import ROOT

    config = config_v5()
    guard = MemoryGuard(
        lambda: REDUCED_START_BYTES,
        wait=lambda _: None,
        entry_bytes=config.memory_entry_bytes,
    )
    guard.preflight()
    assert len(guard.snapshot()) == 3
    controller = (ROOT / "scripts/run-llm-0115.ps1").read_text(encoding="utf-8")
    assert "5100273664/1KB" in controller and "1.5GB/1KB" in controller
    assert "-lt 4GB" in controller and "-lt 5GB" in controller
    assert "'qwen3-4b-2048-v5','--suite'" in controller


@pytest.mark.parametrize(
    "status", ["valid", "missing_criterion", "wrong_rubric", "inconsistent_pass"]
)
def test_v5_assessment_requires_complete_expanded_rubric(tmp_path, status):
    from app.llm.diagnostics import VALIDATION_FIXTURE

    rubric_path = VALIDATION_FIXTURE.with_name("llm_rubric_011_5.json")
    rubric_raw = rubric_path.read_bytes()
    rubric = json.loads(rubric_raw)
    report = tmp_path / "report.json"
    report.write_text(
        json.dumps(
            {
                "prompt_version": "011-prompt-v5",
                "contextual_schema_version": VERSION,
                "technical_pass": True,
                "cases": [{"case": "synthetic"}],
            }
        ),
        encoding="utf-8",
    )
    criteria = dict.fromkeys(rubric["criteria"], True)
    if status == "missing_criterion":
        criteria.pop("complete_sentences_semantic")
    if status == "inconsistent_pass":
        criteria["complete_sentences_semantic"] = False
    review = tmp_path / "review.json"
    review.write_text(
        json.dumps(
            {
                "source_sha256": hashlib.sha256(report.read_bytes()).hexdigest(),
                "prompt_version": "011-prompt-v5",
                "contextual_schema_version": VERSION,
                "rubric_version": rubric["version"],
                "rubric_sha256": "0" * 64
                if status == "wrong_rubric"
                else hashlib.sha256(rubric_raw).hexdigest(),
                "qualitative_pass": True,
                "cases": [{"case": "synthetic", "pass": True, "criteria": criteria}],
            }
        ),
        encoding="utf-8",
    )
    if status == "valid":
        assert assess_saved(report, review) == 0
    else:
        with pytest.raises(ValueError):
            assess_saved(report, review)
