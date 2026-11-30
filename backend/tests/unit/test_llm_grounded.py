import copy
import json
from dataclasses import replace

import httpx
import pytest

from app.llm.config import PREVIOUS_TAG, QWEN3_DIGEST, QWEN3_TAG, LLMConfig
from app.llm.diagnostics import VALIDATION_FIXTURE, cases, diagnose, validation_cases
from app.llm.errors import LLMError
from app.llm.grounded_reasons import (
    PROMPT_VERSION,
    RELATIONS,
    SCHEMA_VERSION,
    VERSION,
    build_options,
    contextual_schema,
    validate,
)
from app.llm.resources import FLOOR_BYTES, REDUCED_START_BYTES
from app.llm.service import LLMService
from app.llm.tools import NAMES, execute
from app.schemas.decision import LLMProposal
from tests.unit.test_llm import reply

ALL = (
    cases()
    + validation_cases()
    + validation_cases(VALIDATION_FIXTURE.with_name("llm_validation_011_2.json"))
)


def obtained(context):
    return {name: execute(name, context) for name in NAMES}


def config():
    return LLMConfig.load("qwen3-4b-2048-grounded-v1")


def mock_client(context, choice, mutate=None, requests=None, guard=None):
    cfg = config()
    count = [0]
    facts, options = build_options(obtained(context), context)

    def handle(request):
        if requests is not None:
            requests.append(request)
        path = request.url.path
        if path == "/api/version":
            data = {"version": "0.40.19"}
        elif path == "/api/tags":
            data = {
                "models": [
                    {"name": cfg.model, "digest": cfg.digest, "size": 2497293803}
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
                if count[0] == 0
                else [{"name": cfg.model, "digest": cfg.digest, "context_length": 2048}]
            }
        else:
            selected = options[choice]
            value = dict(
                action=selected.action,
                symbol="BTCUSDT",
                candle_date=context.candle_date.isoformat(),
                reason=selected.text,
            )
            if mutate is not None:
                mutate(value, options)
            data = (
                reply(names=NAMES)
                if count[0] == 0
                else reply(json.dumps(value, ensure_ascii=False))
            )
            data.update(
                model=cfg.model,
                prompt_eval_count=900,
                eval_count=150,
                prompt_eval_cached_count=0,
            )
            count[0] += 1
        return httpx.Response(200, json=data)

    from app.llm.client import OllamaClient

    if guard is not None:
        from app.llm.diagnostics import DiagnosticClient

        return DiagnosticClient(cfg, guard, transport=httpx.MockTransport(handle))
    return OllamaClient(cfg, transport=httpx.MockTransport(handle))


@pytest.mark.parametrize("index", range(14))
def test_templates_all_contexts_exact_facts_both_actions_and_no_invention(index):
    _, context = ALL[index]
    raw = obtained(context)
    before = copy.deepcopy(raw)
    facts, options = build_options(raw, context)
    assert raw == before
    assert len(options) == 2
    assert [o.action for o in options] == sorted(facts["compatible_actions"])
    assert len({o.identifier for o in options}) == 2
    for option in options:
        assert len(option.text) <= 450
        assert facts["forecast_percent_text"] in option.text
        assert RELATIONS[facts["close_vs_sma20"]] in option.text
        assert "incertidumbre" in option.text
        assert option.text.endswith("ella.")
        assert facts["reference_action_if_followed"] in option.text
        assert option.reference_relation == (
            "MATCH"
            if option.action == facts["reference_action_if_followed"]
            else "DISAGREE"
        )
        assert json.loads(option.provenance_json) == facts
        for term in ["probabilidad", "garantiza", "segura", "riesgo aprobado"]:
            assert term not in option.text
    from decimal import Decimal

    assert Decimal(facts["forecast_return"]) * 100 == Decimal(facts["forecast_percent"])
    assert (
        facts["close"] == context.market()["close"]
        and facts["sma20"] == context.market()["sma20"]
    )


@pytest.mark.parametrize(
    "index,ref",
    [(0, "BUY"), (1, "HOLD_CASH"), (2, "HOLD_POSITION"), (3, "SELL"), (8, "SELL")],
)
def test_reference_four_combinations_and_exact_equalities(index, ref):
    facts, options = build_options(obtained(ALL[index][1]), ALL[index][1])
    assert facts["reference_action_if_followed"] == ref
    assert sum(o.reference_relation == "MATCH" for o in options) == 1
    assert sum(o.reference_relation == "DISAGREE" for o in options) == 1
    if index == 8:
        assert facts["forecast_vs_threshold"] == "EQUAL"
        assert facts["close_vs_sma20"] == "EQUAL"
        assert facts["forecast_percent_text"] == "0.05%"


@pytest.mark.parametrize("index", [0, 1, 2, 3])
@pytest.mark.parametrize("choice", [0, 1])
def test_llm_selects_both_actions_and_service_never_picks_reference(index, choice):
    context = ALL[index][1]
    before = context.market(), context.portfolio(), context.reference()
    facts, options = build_options(obtained(context), context)
    requests = []
    trace = []
    client = mock_client(context, choice, requests=requests)
    try:
        result = LLMService(
            client, diagnostic_observer=lambda *x: trace.append(x)
        ).propose(context)
        assert result.proposal.action == options[choice].action
        assert result.proposal.reason == options[choice].text
        assert (
            result.prompt_version == PROMPT_VERSION
            and result.contextual_schema_version == SCHEMA_VERSION
        )
        assert (context.market(), context.portfolio(), context.reference()) == before
        selection = next(t[1] for t in trace if t[0] == "grounded_selection")
        assert selection["selected_option"]["id"] == options[choice].identifier
        assert (
            selection["selection_by"] == "LLM"
            and selection["text_authored_by"] == "backend"
        )
        chats = [json.loads(r.content) for r in requests if r.url.path == "/api/chat"]
        from app.llm.prompts import SYSTEM, TOOLS_REQUEST

        assert chats[0]["messages"] == [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": TOOLS_REQUEST},
        ]
        assert chats[1]["options"] == config().options
    finally:
        client.close()


@pytest.mark.parametrize("index", [0, 2, 8])
def test_schema_public_contract_unchanged_and_reason_enum(index):
    context = ALL[index][1]
    _, options = build_options(obtained(context), context)
    before = LLMProposal.model_json_schema()
    schema = contextual_schema(context, options)
    assert set(schema["required"]) == {"action", "symbol", "candle_date", "reason"}
    assert schema["additionalProperties"] is False
    assert schema["properties"]["reason"]["enum"] == [o.text for o in options]
    assert schema["properties"]["reason"]["maxLength"] == 450
    assert schema["$defs"]["Action"]["enum"] == [o.action for o in options]
    assert schema["properties"]["candle_date"]["enum"] == [
        context.candle_date.isoformat()
    ]
    assert LLMProposal.model_json_schema() == before
    assert before["properties"]["reason"]["maxLength"] == 1000
    assert "oneOf" not in schema and "anyOf" not in schema


@pytest.mark.parametrize(
    "mutation",
    [
        "unknown",
        "cross_pair",
        "partial",
        "foreign_date",
        "foreign_portfolio",
        "wrong_symbol",
        "wrong_date",
        "extra",
    ],
)
def test_invalid_proposals_rejected_without_fallback_or_repair(mutation):
    context = ALL[0][1]

    def mutate(value, options):
        if mutation == "unknown":
            value["reason"] = "Justificación inventada."
        if mutation == "cross_pair":
            value["reason"] = options[1].text
        if mutation == "partial":
            value["reason"] = value["reason"][:-1]
        if mutation == "foreign_date":
            value["reason"] = build_options(obtained(ALL[6][1]), ALL[6][1])[1][0].text
        if mutation == "foreign_portfolio":
            value["reason"] = build_options(obtained(ALL[2][1]), ALL[2][1])[1][0].text
        if mutation == "wrong_symbol":
            value["symbol"] = "ETHUSDT"
        if mutation == "wrong_date":
            value["candle_date"] = "2020-01-02"
        if mutation == "extra":
            value["quantity"] = 1

    trace = []
    requests = []
    client = mock_client(context, 0, mutate=mutate, requests=requests)
    try:
        with pytest.raises(LLMError):
            LLMService(client, diagnostic_observer=lambda *x: trace.append(x)).propose(
                context
            )
        raw = next(t[1]["content"] for t in trace if t[0] == "proposal")
        assert json.loads(raw)  # Received original preserved even when invalid.
        assert not any(t[0] == "grounded_selection" for t in trace)
        assert sum(r.url.path == "/api/chat" for r in requests) == 2
    finally:
        client.close()


def test_cross_context_sources_rejected_and_option_ids_stable():
    c = ALL[0][1]
    raw = obtained(c)
    _, first = build_options(raw, c)
    _, second = build_options(raw, c)
    assert first == second
    with pytest.raises(LLMError):
        build_options(obtained(ALL[1][1]), c)
    value = dict(
        action=first[0].action,
        symbol="BTCUSDT",
        candle_date=c.candle_date.isoformat(),
        reason=first[0].text + " ",
    )
    with pytest.raises(LLMError):
        validate(json.dumps(value), c, raw)


@pytest.mark.parametrize(
    "profile", ["previous-3b", "qwen3-4b", "qwen3-4b-2048", "qwen3-4b-2048-v5"]
)
def test_historical_profiles_remain_separate(profile):
    old = LLMConfig.load(profile)
    assert old.is_grounded is False
    assert old.prompt_version in ("011-prompt-v4", "011-prompt-v5")
    assert config().is_grounded and config().is_v5 is False


@pytest.mark.parametrize(
    "changes",
    [
        {"digest": "a" * 64},
        {"model": PREVIOUS_TAG},
        {"diagnostic_profile": "grounded-v2"},
    ],
)
def test_grounded_identity_strict_and_resource_budgets_preserved(changes):
    with pytest.raises(LLMError):
        replace(config(), **changes)
    assert config().digest == QWEN3_DIGEST and config().model == QWEN3_TAG
    assert config().memory_entry_bytes == REDUCED_START_BYTES
    assert FLOOR_BYTES == 1610612736
    assert (
        config().budget_seconds == 180
        and config().max_rounds == 3
        and config().max_calls == 6
    )


def test_own_diagnostic_versions_and_options_audit():
    c = ALL[0][1]
    client = mock_client(c, 1)
    try:
        report = diagnose(client, [ALL[0]], suite="compatibility", methodology="011.7")
        assert report["technical_pass"]
        assert report["diagnostic_version"] == "011.7-grounded-v1"
        prepared = report["cases"][0]["prepared_final"]
        assert prepared["grounded_reasons_version"] == VERSION
        assert prepared["original_tool_results"] == obtained(c)
        assert len(prepared["grounded_options"]) == 2
    finally:
        client.close()


def test_grounded_gate_requires_fresh_grounded_compatibility(tmp_path, monkeypatch):
    from app.llm import assessment_grounded as module
    from app.llm.diagnostics import require_previous_stage

    monkeypatch.setattr(module, "ROOT", tmp_path)
    module.require_stage(config(), "compatibility")
    with pytest.raises(LLMError):
        require_previous_stage(config(), "known", methodology="011.7")
    with pytest.raises(LLMError):
        require_previous_stage(config(), "new", methodology="011.7")
    with pytest.raises(LLMError):
        require_previous_stage(config(), "compatibility")


@pytest.mark.parametrize("tamper", [False, True])
def test_grounded_assessment_rebuilds_current_options_and_selection_trace(
    tmp_path, monkeypatch, tamper
):
    import hashlib
    import shutil

    from app.llm import assessment_grounded as module
    from app.llm.resources import MemoryGuard

    root = module.ROOT
    target = tmp_path / "backend/tests/fixtures/llm_rubric_011_7.json"
    target.parent.mkdir(parents=True)
    shutil.copyfile(root / "backend/tests/fixtures/llm_rubric_011_7.json", target)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    context = ALL[0][1]
    guard = MemoryGuard(
        lambda: 6 * 1024**3,
        interval=10,
        wait=lambda _: None,
        entry_bytes=REDUCED_START_BYTES,
    )
    guard.preflight()
    guard.start()
    client = mock_client(context, 1, guard=guard)
    try:
        report = diagnose(
            client,
            [ALL[0]],
            suite="compatibility",
            methodology="011.7",
            memory_guard=guard,
        )
    finally:
        client.close()
        guard.close()
    assert report["technical_pass"]
    if tamper:
        selection = next(
            t["message"]
            for t in report["cases"][0]["diagnostic_messages_synthetic_context_only"]
            if t["phase"] == "grounded_selection"
        )
        selection["selected_option"]["id"] = "foreign-context-option"
    source, review, context_path = module.paths("compatibility")
    source.parent.mkdir(parents=True)
    source.write_text(json.dumps(report), encoding="utf-8")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    rubric, rubric_hash = module.rubric()
    review.write_text(
        json.dumps(
            {
                "methodology_version": module.VERSION,
                "source_sha256": digest,
                "rubric_sha256": rubric_hash,
                "prompt_version": config().prompt_version,
                "contextual_schema_version": config().contextual_schema_version,
                "external_approval": False,
                "operational_use_authorized": False,
                "qualitative_pass": True,
                "cases": [
                    {
                        "case": ALL[0][0],
                        "pass": True,
                        "mandatory_criteria": dict.fromkeys(
                            rubric["mandatory_criteria"], True
                        ),
                        "presentation_observations": dict.fromkeys(
                            rubric["presentation_preferences"],
                            "Offline synthetic observation.",
                        ),
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    context_path.write_text(
        json.dumps(
            {
                "source_sha256": digest,
                "pass": True,
                "allocated_context": 2048,
                "runner_truncation_flags": [0, 0],
            }
        ),
        encoding="utf-8",
    )
    if tamper:
        with pytest.raises(ValueError):
            module.assess(source, review)
    else:
        assert module.assess(source, review) == 0
        module.require_stage(config(), "known")
