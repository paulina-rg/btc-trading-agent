import json
import threading
import time

import httpx
import pytest

from app.llm.client import OllamaClient
from app.llm.config import PREVIOUS_TAG, QWEN3_TAG, LLMConfig
from app.llm.diagnostics import (
    VALIDATION_FIXTURE,
    cases,
    diagnose,
    require_previous_stage,
    validation_cases,
)
from app.llm.errors import Failure, LLMError
from app.llm.generation import contextual_schema
from app.llm.resources import FLOOR_BYTES, GIB, START_BYTES, MemoryGuard
from app.llm.service import LLMService
from app.llm.tools import NAMES
from tests.unit.test_llm import DIGEST, proposal, reply


def mock_client(
    config,
    *,
    family=None,
    quantization="Q4_K_M",
    capabilities=None,
    digest=DIGEST,
    requests=None,
    on_chat=None,
):
    context = cases()[0][1]
    count = [0]

    def handle(request):
        if requests is not None:
            requests.append(request)
        path = request.url.path
        if path == "/api/version":
            data = {"version": "0.40.19"}
        elif path == "/api/tags":
            data = {"models": [{"name": config.model, "digest": digest}]}
        elif path == "/api/show":
            data = {
                "details": {
                    "family": family or config.family,
                    "quantization_level": quantization,
                },
                "capabilities": ["completion", "tools"]
                if capabilities is None
                else capabilities,
            }
        elif path == "/api/ps":
            data = {"models": []}
        else:
            data = (
                reply(names=NAMES)
                if count[0] == 0
                else reply(json.dumps(proposal(context)))
            )
            data["model"] = config.model
            count[0] += 1
            if on_chat is not None:
                on_chat()
        return httpx.Response(200, json=data)

    return OllamaClient(config, transport=httpx.MockTransport(handle))


@pytest.mark.parametrize("tag,family", [(PREVIOUS_TAG, "qwen2"), (QWEN3_TAG, "qwen3")])
def test_strict_family_binding_and_complete_protocol(tag, family):
    config = LLMConfig(tag, DIGEST, "0.40.19")
    requests = []
    result = LLMService(mock_client(config, requests=requests)).propose(cases()[0][1])
    assert config.family == family
    assert result.tool_names == NAMES
    assert result.proposal.action == "BUY"
    assert result.diagnostic_only is True
    chats = [json.loads(r.content) for r in requests if r.url.path == "/api/chat"]
    assert (
        chats[0]["tools"][0]["function"]["parameters"]["additionalProperties"] is False
    )
    assert chats[1]["format"] == contextual_schema(cases()[0][1])
    assert chats[1]["options"] == {
        "temperature": 0,
        "num_ctx": 4096,
        "num_predict": 512,
        "num_gpu": 0,
    }


@pytest.mark.parametrize(
    "tag,family",
    [(PREVIOUS_TAG, "qwen3"), (QWEN3_TAG, "qwen2"), (QWEN3_TAG, "arbitrary")],
)
def test_incompatible_family_rejected(tag, family):
    client = mock_client(LLMConfig(tag, DIGEST, "0.40.19"), family=family)
    with pytest.raises(LLMError) as error:
        client.verify()
    assert error.value.failure == Failure.MODEL


@pytest.mark.parametrize(
    "changes,failure",
    [
        ({"quantization": "Q8_0"}, Failure.MODEL),
        ({"capabilities": ["completion"]}, Failure.MODEL),
        ({"capabilities": []}, Failure.MODEL),
        ({"digest": "b" * 64}, Failure.DIGEST),
    ],
)
def test_qwen3_identity_failures_no_inference(changes, failure):
    requests = []
    with pytest.raises(LLMError) as error:
        LLMService(
            mock_client(
                LLMConfig(QWEN3_TAG, DIGEST, "0.40.19"), requests=requests, **changes
            )
        ).propose(cases()[0][1])
    assert error.value.failure == failure
    assert all(r.url.path != "/api/chat" for r in requests)


@pytest.mark.parametrize(
    "tag", ["qwen3:latest", "qwen3:4b", "qwen2.5:7b-instruct-q4_K_M", "arbitrary"]
)
def test_unapproved_tags_rejected(tag):
    with pytest.raises(LLMError):
        LLMConfig(tag, DIGEST, "0.40.19")


def test_pinned_server_version():
    with pytest.raises(LLMError):
        LLMConfig(QWEN3_TAG, DIGEST, "0.40.20")


def test_pending_profile_and_previous_profile_are_isolated(tmp_path, monkeypatch):
    import app.llm.config as module

    before = module.IDENTITY.read_bytes()
    assert LLMConfig.load().model == PREVIOUS_TAG
    data = json.loads(module.QWEN3_IDENTITY.read_text(encoding="utf-8"))
    data["digest"] = None
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(module, "QWEN3_IDENTITY", path)
    with pytest.raises(LLMError):
        LLMConfig.load("qwen3-4b")
    data.update(
        digest=DIGEST,
        family="qwen3",
        quantization="Q4_K_M",
        capabilities=["completion", "tools"],
    )
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(module, "QWEN3_IDENTITY", path)
    assert LLMConfig.load("qwen3-4b").family == "qwen3"
    assert LLMConfig.load().model == PREVIOUS_TAG
    assert module.IDENTITY.read_bytes() == before
    data["operational_use_authorized"] = True
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(LLMError):
        LLMConfig.load("qwen3-4b")


@pytest.mark.parametrize("profile", ["../llm.json", "http://example.com", "unknown"])
def test_no_arbitrary_profile_paths(profile):
    with pytest.raises(LLMError):
        LLMConfig.load(profile)


@pytest.mark.parametrize(
    "values,passed",
    [
        ([START_BYTES] * 3, True),
        ([7 * GIB, START_BYTES - 1, 7 * GIB], False),
        ([3 * GIB] * 3, False),
    ],
)
def test_memory_precondition_requires_stable_samples(values, passed):
    source = iter(values)
    guard = MemoryGuard(lambda: next(source), wait=lambda _: None)
    if passed:
        guard.preflight()
        assert guard.ready
    else:
        with pytest.raises(LLMError) as error:
            guard.preflight()
        assert error.value.failure == Failure.RESOURCE
        assert guard.tripped.is_set()
    assert len(guard.snapshot()) == 3


@pytest.mark.parametrize("value", [FLOOR_BYTES, FLOOR_BYTES - 1])
def test_memory_floor_exact_boundary(value):
    guard = MemoryGuard(lambda: value)
    if value < FLOOR_BYTES:
        with pytest.raises(LLMError):
            guard.check()
    else:
        guard.check()
        assert not guard.tripped.is_set()


def test_unmeasurable_memory_fails_closed():
    def unavailable():
        raise OSError("sensitive measurement failure")

    with pytest.raises(LLMError) as error:
        MemoryGuard(unavailable).preflight()
    assert error.value.failure == Failure.RESOURCE
    assert "sensitive" not in str(error.value)


def test_interrupt_during_blocked_call_and_forbid_next_proposal():
    available = [7 * GIB]
    release = threading.Event()
    calls = []
    guard = MemoryGuard(lambda: available[0], interval=0.01, wait=lambda _: None)
    guard.preflight()
    guard.start()

    def blocked():
        calls.append("first")
        available[0] = FLOOR_BYTES - 1
        release.wait(2)

    started = time.monotonic()
    try:
        with pytest.raises(LLMError) as error:
            guard.call(blocked)
        assert error.value.failure == Failure.RESOURCE
        assert time.monotonic() - started < 0.6
        with pytest.raises(LLMError):
            guard.call(lambda: calls.append("second"))
        assert calls == ["first"]
    finally:
        release.set()
        guard.close()


def test_new_fixture_does_not_change_known_cases():
    extra = validation_cases(VALIDATION_FIXTURE.with_name("llm_validation_011_2.json"))
    assert len(extra) == 4
    assert [c.candle_date.isoformat() for _, c in extra] == [
        "2023-05-17",
        "2025-12-31",
        "2024-03-01",
        "2022-08-19",
    ]
    assert extra[1][1].market()["target_date"] == "2026-01-01"
    assert extra[2][1].market()["volatility20"] == 0
    assert extra[2][1].reference()["signal"] == "CASH"
    assert len(cases()) + len(validation_cases()) == 10


def test_later_stages_require_real_previous_evidence(tmp_path, monkeypatch):
    import app.llm.config as module

    monkeypatch.setattr(module, "ROOT", tmp_path)
    config = LLMConfig(QWEN3_TAG, DIGEST, "0.40.19")
    require_previous_stage(config, "compatibility")
    for stage in ("known", "new", "regression"):
        with pytest.raises(LLMError):
            require_previous_stage(config, stage)


def test_resource_abort_stops_battery():
    config = LLMConfig(QWEN3_TAG, DIGEST, "0.40.19")
    guard = MemoryGuard(lambda: 7 * GIB, wait=lambda _: None)
    guard.preflight()
    guard.tripped.set()
    requests = []
    report = diagnose(
        mock_client(config, requests=requests),
        cases()[:2],
        suite="known",
        memory_guard=guard,
    )
    assert report["resource_abort"]
    assert len(report["cases"]) == 1
    assert not report["technical_pass"]
    assert all(r.url.path != "/api/chat" for r in requests)


def test_cli_low_memory_makes_no_client_or_model_requests(tmp_path, monkeypatch):
    import app.llm.diagnostics as module

    output = tmp_path / "blocked.json"
    monkeypatch.setattr(
        module,
        "MemoryGuard",
        lambda **kwargs: MemoryGuard(lambda: 3 * GIB, wait=lambda _: None, **kwargs),
    )

    def forbidden(*args, **kwargs):
        raise AssertionError("Client created despite resource block")

    monkeypatch.setattr(module, "OllamaClient", forbidden)
    monkeypatch.setattr(
        "sys.argv",
        [
            "diagnostics",
            "--profile",
            "qwen3-4b",
            "--suite",
            "compatibility",
            "--output",
            str(output),
        ],
    )
    assert module.main() == 1
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["inference_started"] is False
    assert data["cases"] == []
    assert len(data["physical_memory_samples"]) == 3


def test_guard_cannot_run_unmonitored():
    guard = MemoryGuard(lambda: 7 * GIB, wait=lambda _: None)
    guard.preflight()
    with pytest.raises(LLMError):
        guard.call(lambda: "must not run")


def test_abort_preserves_received_tool_response_without_executing_next_phase():
    available = [7 * GIB]
    guard = MemoryGuard(lambda: available[0], interval=10, wait=lambda _: None)
    guard.preflight()
    guard.start()
    requests = []
    client = mock_client(
        LLMConfig(QWEN3_TAG, DIGEST, "0.40.19"),
        requests=requests,
        on_chat=lambda: available.__setitem__(0, FLOOR_BYTES - 1),
    )
    try:
        report = diagnose(client, cases()[:2], suite="known", memory_guard=guard)
        assert report["resource_abort"]
        assert len(report["cases"]) == 1
        assert report["cases"][0]["native_tools_requested"] == list(NAMES)
        assert sum(r.url.path == "/api/chat" for r in requests) == 1
        assert report["cases"][0]["error"] == Failure.RESOURCE.value
    finally:
        guard.close()
        client.close()


@pytest.mark.parametrize("already_loaded", [False, True])
def test_preload_entry_limit_rechecked_without_requiring_entry_after_loading(
    already_loaded,
):
    config = LLMConfig(QWEN3_TAG, DIGEST, "0.40.19")
    available = [7 * GIB]
    guard = MemoryGuard(lambda: available[0], interval=10, wait=lambda _: None)
    guard.preflight()
    guard.start()
    available[0] = 3 * GIB
    requests = []
    client = mock_client(config, requests=requests)
    client.ps = lambda: (
        {"models": [{"name": QWEN3_TAG, "digest": DIGEST}]}
        if already_loaded
        else {"models": []}
    )
    try:
        report = diagnose(
            client, cases()[:1], suite="compatibility", memory_guard=guard
        )
        assert report["cases"][0]["valid"] is already_loaded
        assert sum(r.url.path == "/api/chat" for r in requests) == (
            2 if already_loaded else 0
        )
    finally:
        guard.close()
        client.close()


def test_authorized_memory_limits_match_powershell():
    from app.llm.config import ROOT

    controller = (ROOT / "scripts/run-llm-0112.ps1").read_text(encoding="utf-8")
    assert START_BYTES == 5637144576 == 5505024 * 1024
    assert FLOOR_BYTES == 1610612736
    assert "5637144576/1KB" in controller
    assert "1.5GB/1KB" in controller
    assert "6GB/1KB" not in controller


@pytest.mark.parametrize("value", [None, True, -1, 5.25, "5637144576"])
def test_invalid_physical_measurement_blocks_entry(value):
    guard = MemoryGuard(lambda: value, wait=lambda _: None)
    with pytest.raises(LLMError) as error:
        guard.preflight()
    assert error.value.failure == Failure.RESOURCE
    assert guard.tripped.is_set()


@pytest.mark.parametrize("qualitative", [None, False, True])
def test_known_stage_requires_review_of_exact_compatibility_bytes(
    tmp_path, monkeypatch, qualitative
):
    import hashlib

    import app.llm.config as module

    monkeypatch.setattr(module, "ROOT", tmp_path)
    directory = tmp_path / "docs/evidence"
    directory.mkdir(parents=True)
    source = directory / "llm-011.3-compatibility.json"
    name = cases()[0][0]
    source.write_text(
        json.dumps(
            {
                "model": QWEN3_TAG,
                "digest": DIGEST,
                "prompt_version": "011-prompt-v4",
                "technical_pass": True,
                "physical_memory_samples": [{"available_physical_bytes": FLOOR_BYTES}],
                "cases": [{"case": name, "valid": True}],
            }
        ),
        encoding="utf-8",
    )
    if qualitative is not None:
        (directory / "llm-011.3-compatibility-review.json").write_text(
            json.dumps(
                {
                    "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                    "qualitative_pass": qualitative,
                    "cases": [{"case": name, "pass": qualitative}],
                }
            ),
            encoding="utf-8",
        )
    config = LLMConfig(QWEN3_TAG, DIGEST, "0.40.19")
    if qualitative is True:
        require_previous_stage(config, "known")
    else:
        with pytest.raises(LLMError):
            require_previous_stage(config, "known")
