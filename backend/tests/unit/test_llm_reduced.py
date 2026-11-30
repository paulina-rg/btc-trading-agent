import json

import httpx
import pytest

from app.llm.config import PREVIOUS_TAG, QWEN3_TAG, LLMConfig
from app.llm.diagnostics import DiagnosticClient, cases, require_previous_stage
from app.llm.errors import Failure, LLMError
from app.llm.resources import (
    FLOOR_BYTES,
    REDUCED_START_BYTES,
    START_BYTES,
    MemoryGuard,
)
from app.llm.service import LLMService
from tests.unit.test_llm import DIGEST, reply
from tests.unit.test_llm_qwen3 import mock_client


@pytest.mark.parametrize(
    "profile,context,entry",
    [
        ("previous-3b", 4096, None),
        ("qwen3-4b", 4096, START_BYTES),
        ("qwen3-4b-2048", 2048, REDUCED_START_BYTES),
    ],
)
def test_profile_specific_context_and_entry(profile, context, entry):
    config = LLMConfig.load(profile)
    assert config.options == dict(
        temperature=0, num_ctx=context, num_predict=512, num_gpu=0
    )
    assert config.memory_entry_bytes == entry
    assert config.budget_seconds == 180
    assert config.max_rounds == 3 and config.max_calls == 6


@pytest.mark.parametrize("profile", ["qwen3-4b-1024", "../2048.json", "qwen3:2048"])
def test_arbitrary_reduced_profile_rejected(profile):
    with pytest.raises(LLMError):
        LLMConfig.load(profile)


@pytest.mark.parametrize(
    "model,profile", [(PREVIOUS_TAG, "qwen3-2048"), (QWEN3_TAG, "2048")]
)
def test_no_reduced_context_for_3b_or_arbitrary_configuration(model, profile):
    with pytest.raises(LLMError):
        LLMConfig(model, DIGEST, "0.40.19", diagnostic_profile=profile)


@pytest.mark.parametrize("value", [REDUCED_START_BYTES, REDUCED_START_BYTES - 1])
def test_reduced_entry_exact_boundary(value):
    guard = MemoryGuard(
        lambda: value, wait=lambda _: None, entry_bytes=REDUCED_START_BYTES
    )
    if value == REDUCED_START_BYTES:
        guard.preflight()
        assert guard.ready and len(guard.snapshot()) == 3
    else:
        with pytest.raises(LLMError):
            guard.preflight()
        assert guard.tripped.is_set()


def test_original_entry_not_lowered():
    guard = MemoryGuard(lambda: REDUCED_START_BYTES, wait=lambda _: None)
    with pytest.raises(LLMError):
        guard.preflight()
    assert START_BYTES == 5637144576
    assert REDUCED_START_BYTES == 5100273664 == 4980736 * 1024


@pytest.mark.parametrize(
    "value", [REDUCED_START_BYTES - 1, FLOOR_BYTES - 1, None, True]
)
def test_reduced_revalidation_and_invalid_measurement(value):
    current = [REDUCED_START_BYTES]
    guard = MemoryGuard(
        lambda: current[0], wait=lambda _: None, entry_bytes=REDUCED_START_BYTES
    )
    guard.preflight()
    current[0] = value
    with pytest.raises(LLMError):
        guard.before_load()
    assert guard.tripped.is_set()


@pytest.mark.parametrize("value", [FLOOR_BYTES, FLOOR_BYTES - 1])
def test_reduced_profile_inference_floor_unchanged(value):
    guard = MemoryGuard(lambda: value, entry_bytes=REDUCED_START_BYTES)
    if value == FLOOR_BYTES:
        guard.check()
    else:
        with pytest.raises(LLMError):
            guard.check()


def test_only_context_differs_in_actual_protocol_requests():
    captures = []
    for profile in ["original", "qwen3-2048"]:
        config = LLMConfig(QWEN3_TAG, DIGEST, "0.40.19", diagnostic_profile=profile)
        requests = []
        client = mock_client(config, requests=requests)
        try:
            LLMService(client).propose(cases()[0][1])
            captures.append(
                [json.loads(r.content) for r in requests if r.url.path == "/api/chat"]
            )
        finally:
            client.close()
    assert len(captures[0]) == len(captures[1]) == 2
    for original, reduced in zip(*captures, strict=True):
        assert original["options"]["num_ctx"] == 4096
        assert reduced["options"]["num_ctx"] == 2048
        reduced["options"]["num_ctx"] = 4096
        assert (
            reduced == original
        )  # Includes full prompt, tools, tool results and schema.


def test_reduced_powershell_policy_and_floor_precede_queries():
    from app.llm.config import ROOT

    controller = (ROOT / "scripts/run-llm-0114.ps1").read_text(encoding="utf-8")
    original = (ROOT / "scripts/run-llm-0112.ps1").read_text(encoding="utf-8")
    assert "5100273664/1KB" in controller
    assert "5637144576/1KB" in original
    assert "1.5GB/1KB" in controller
    floor = controller.index("if ($free0112 -lt (1.5GB/1KB))")
    assert floor < controller.index("$runner0112=@(")
    assert floor < controller.index("$running0113=Invoke-RestMethod")
    assert "'qwen3-4b-2048','--suite'" in controller


def test_diagnostic_records_truncation_and_cache_without_changing_request():
    guard = MemoryGuard(
        lambda: START_BYTES, wait=lambda _: None, entry_bytes=REDUCED_START_BYTES
    )
    guard.preflight()
    response = reply("partial")
    response.update(
        done_reason="length",
        prompt_eval_count=600,
        prompt_eval_cached_count=400,
        eval_count=512,
    )
    response["model"] = QWEN3_TAG
    response["message"]["thinking"] = "not retained"
    requests = []

    def handle(request):
        requests.append(json.loads(request.content))
        return httpx.Response(200, json=response)

    config = LLMConfig(QWEN3_TAG, DIGEST, "0.40.19", diagnostic_profile="qwen3-2048")
    client = DiagnosticClient(config, guard, transport=httpx.MockTransport(handle))
    try:
        with pytest.raises(LLMError) as error:
            client.chat([{"role": "user", "content": "synthetic"}])
        assert error.value.failure == Failure.TRUNCATED
        record = client.chat_observations[0]
        assert record["response_received"]
        assert record["response"]["prompt_eval_cached_count"] == 400
        assert record["response"]["done_reason"] == "length"
        assert record["thinking_field_present"]
        assert "thinking" not in record["response"]["message"]
        assert requests[0]["options"]["num_ctx"] == 2048
        assert "think" not in requests[0]
    finally:
        client.close()


def test_diagnostic_floor_blocks_additional_http_queries():
    guard = MemoryGuard(lambda: FLOOR_BYTES - 1, entry_bytes=REDUCED_START_BYTES)
    requests = []

    def handle(request):
        requests.append(request)
        return httpx.Response(200, json={"models": []})

    config = LLMConfig(QWEN3_TAG, DIGEST, "0.40.19", diagnostic_profile="qwen3-2048")
    client = DiagnosticClient(config, guard, transport=httpx.MockTransport(handle))
    try:
        with pytest.raises(LLMError):
            client.ps()
        assert not requests
    finally:
        client.close()


def test_reduced_stage_cannot_reuse_original_context_evidence(tmp_path, monkeypatch):
    import app.llm.config as module

    monkeypatch.setattr(module, "ROOT", tmp_path)
    config = LLMConfig(QWEN3_TAG, DIGEST, "0.40.19", diagnostic_profile="qwen3-2048")
    directory = tmp_path / "docs/evidence"
    directory.mkdir(parents=True)
    (directory / "llm-011.4-compatibility.json").write_text(
        json.dumps(
            {
                "model": config.model,
                "digest": config.digest,
                "prompt_version": "011-prompt-v4",
                "technical_pass": True,
                "effective_options": LLMConfig(QWEN3_TAG, DIGEST, "0.40.19").options,
                "context_sufficiency_pass": True,
                "physical_memory_samples": [{"available_physical_bytes": START_BYTES}],
                "cases": [{"case": cases()[0][0], "valid": True}],
            }
        )
    )
    with pytest.raises(LLMError):
        require_previous_stage(config, "known")


@pytest.mark.parametrize("status", ["missing", "wrong_hash", "failed", "passed"])
def test_reduced_stage_needs_verified_context_and_qualitative_review(
    tmp_path, monkeypatch, status
):
    import hashlib

    import app.llm.config as module

    monkeypatch.setattr(module, "ROOT", tmp_path)
    config = LLMConfig(QWEN3_TAG, DIGEST, "0.40.19", diagnostic_profile="qwen3-2048")
    directory = tmp_path / "docs/evidence"
    directory.mkdir(parents=True)
    source = directory / "llm-011.4-compatibility.json"
    name = cases()[0][0]
    source.write_text(
        json.dumps(
            {
                "model": config.model,
                "digest": config.digest,
                "prompt_version": "011-prompt-v4",
                "technical_pass": True,
                "effective_options": config.options,
                "physical_memory_samples": [{"available_physical_bytes": START_BYTES}],
                "cases": [{"case": name, "valid": True}],
            }
        ),
        encoding="utf-8",
    )
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if status != "missing":
        (directory / "llm-011.4-compatibility-context.json").write_text(
            json.dumps(
                {
                    "source_sha256": "0" * 64 if status == "wrong_hash" else digest,
                    "allocated_context": 2048,
                    "pass": status != "failed",
                }
            ),
            encoding="utf-8",
        )
    (directory / "llm-011.4-compatibility-review.json").write_text(
        json.dumps(
            {
                "source_sha256": digest,
                "qualitative_pass": True,
                "cases": [{"case": name, "pass": True}],
            }
        ),
        encoding="utf-8",
    )
    if status == "passed":
        require_previous_stage(config, "known")
    else:
        with pytest.raises(LLMError):
            require_previous_stage(config, "known")


def test_reduced_guard_interrupts_active_operation_before_completion():
    import threading
    import time

    available = [REDUCED_START_BYTES]
    entered, release = threading.Event(), threading.Event()
    guard = MemoryGuard(
        lambda: available[0],
        interval=0.01,
        wait=lambda _: None,
        entry_bytes=REDUCED_START_BYTES,
    )
    guard.preflight()
    guard.start()

    def operation():
        entered.set()
        available[0] = FLOOR_BYTES - 1
        release.wait(2)

    started = time.monotonic()
    try:
        with pytest.raises(LLMError) as error:
            guard.call(operation)
        assert entered.is_set()
        assert error.value.failure == Failure.RESOURCE
        assert time.monotonic() - started < 1
        with pytest.raises(LLMError):
            guard.call(lambda: pytest.fail("Second proposal must not start"))
    finally:
        release.set()
        guard.close()
