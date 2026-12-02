"""Cooperative pause and residency regressions; only controlled 2035 contexts."""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

import httpx
import pytest

from app.llm.config import QWEN3_TAG
from app.llm.errors import Failure, LLMError
from app.llm.resources import FLOOR_BYTES, REDUCED_START_BYTES
from app.replay import pause
from app.replay.authentic import progress
from app.replay.engine import run
from app.replay.local_llm import ResidentGuard
from tests.unit.test_llm import reply
from tests.unit.test_replay_authentic import composition as composition


@pytest.mark.parametrize("when", ["before", "after"])
def test_pause_at_proposal_boundary_preserves_identity_and_receipt(composition, when):
    store, adapter, requests = composition
    requested = False

    def barrier(where, combination, number, phase):
        nonlocal requested
        if (
            not requested
            and where == when
            and combination == "LLM_AGENT:OFFICIAL"
            and number == 1
            and phase == "DECISION_COMMITTED"
        ):
            requested = True
            pause.request(store)
            assert pause.status(store)["operator_state"] == "PAUSE_REQUESTED"

    report = run(store, composition=adapter, interrupt=barrier)
    assert report["status"] == "PAUSED_BY_OPERATOR"
    assert report["failures"] == []
    assert requests.count("/api/chat") == (0 if when == "before" else 2)
    with store.connect() as con:
        assert progress(store, con)["operator_state"] == "PAUSED_BY_OPERATOR"
    identity = store.manifest()["manifest_fingerprint"]
    run(store, composition=adapter, resume=True, checkpoint_budget=1)
    assert store.manifest()["manifest_fingerprint"] == identity
    assert requests.count("/api/chat") == 2
    assert pause.status(store)["operator_state"] == "RUNNABLE"
    assert len(list((store.directory / "pause").glob("*.resumed.json"))) == 1


def test_pause_during_chat_waits_for_valid_receipt_without_next_inference(composition):
    store, adapter, requests = composition
    entered, release = Event(), Event()
    inner = adapter.llm.submissions.inner

    def controlled(request):
        if request.url.path == "/api/chat" and not entered.is_set():
            entered.set()
            if not release.wait(20):
                raise RuntimeError("Deterministic test barrier timed out")
        return inner.handle_request(request)

    adapter.llm.submissions.inner = httpx.MockTransport(controlled)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(run, store, composition=adapter)
        try:
            assert entered.wait(20)
            forecast_calls = adapter.forecast.calls
            # A second terminal does not acquire the existing writer's lease.
            pause.request(store)
            assert pause.status(store)["operator_state"] == "PAUSE_REQUESTED"
            assert not future.done()
        finally:
            release.set()
        report = future.result(timeout=20)
    assert report["status"] == "PAUSED_BY_OPERATOR"
    assert report["failures"] == []
    assert adapter.forecast.calls == forecast_calls
    assert requests.count("/api/chat") == 2
    with store.connect() as con:
        head = store.latest(con, "LLM_AGENT:OFFICIAL")
        assert head["phase"] == "DECISION_COMMITTED"
        assert (
            con.execute("SELECT COUNT(*) FROM inference_submissions").fetchone()[0] == 1
        )
        assert (
            con.execute(
                "SELECT COUNT(*) FROM inference_results r "
                "JOIN inference_attempts a USING(identity) WHERE a.kind='QWEN3'"
            ).fetchone()[0]
            == 1
        )
        assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert list(con.execute("PRAGMA foreign_key_check")) == []
    run(store, composition=adapter, resume=True, checkpoint_budget=1)
    assert requests.count("/api/chat") == 2


def test_pause_before_first_checkpoint_neither_starts_models_nor_claims_failure(
    composition,
    monkeypatch,
):
    from app.replay import manual

    store, adapter, requests = composition
    with store.lease():
        program = (
            "import sys; from pathlib import Path; "
            "from app.replay import checkpoints; checkpoints.ROOT=Path(sys.argv[1]); "
            "from app.replay.manual import main; "
            "raise SystemExit(main(['Pause','--experiment-id',sys.argv[2]]))"
        )
        child = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                "-c",
                program,
                str(store.directory.parents[2]),
                str(store.id),
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
            cwd=Path(__file__).resolve().parents[2],
        )
        assert child.returncode == 0, child.stderr
        assert json.loads(child.stdout)["operator_state"] == "PAUSE_REQUESTED"
        monkeypatch.setattr(manual, "resources", lambda **kwargs: {})
        assert manual.main(["Status", "--experiment-id", str(store.id)]) == 0
        pause.request(store)  # Idempotent active request.
    report = run(store, composition=adapter)
    assert report["status"] == "PAUSED_BY_OPERATOR"
    assert report["checkpoint_count"] == 0
    assert not requests and adapter.forecast.calls == 0
    assert not report["failures"]


def test_pause_tampered_identity_is_rejected(composition):
    from app.replay.config import canonical, strict_json

    store, _, _ = composition
    pause.request(store)
    path = next((store.directory / "pause").glob("*.request.json"))
    value = strict_json(path.read_text("utf-8"))
    value["manifest_fingerprint"] = "wrong"
    path.write_text(canonical(value), encoding="utf-8")
    with pytest.raises(ValueError, match="identity"):
        pause.status(store)


def test_manual_resume_only_when_transport_proves_no_chat_was_submitted(composition):
    store, adapter, requests = composition
    adapter.llm.resource_reader = lambda: 0
    with pytest.raises(LLMError):
        run(store, composition=adapter)
    assert requests.count("/api/chat") == 0
    with store.connect() as con:
        assert (
            con.execute("SELECT COUNT(*) FROM inference_submissions").fetchone()[0] == 0
        )
        assert con.execute("SELECT COUNT(*) FROM inference_errors").fetchone()[0] == 1
        assert con.execute("SELECT COUNT(*) FROM inference_retries").fetchone()[0] == 0
    adapter.llm.resource_reader = lambda: 6 * 1024**3
    run(store, composition=adapter, resume=True, checkpoint_budget=1)
    assert requests.count("/api/chat") == 2
    with store.connect() as con:
        assert con.execute("SELECT COUNT(*) FROM inference_errors").fetchone()[0] == 1
        assert con.execute("SELECT COUNT(*) FROM inference_retries").fetchone()[0] == 1


@pytest.mark.parametrize("failure", ["timeout", "invalid_json"])
def test_submitted_or_invalid_proposal_is_never_retried(composition, failure):
    store, adapter, _ = composition
    inner = adapter.llm.submissions.inner
    chats = []

    def controlled(request):
        if request.url.path == "/api/chat":
            chats.append(request)
            if failure == "timeout":
                raise httpx.ReadTimeout("Controlled uncertain submission")
            if len(chats) == 2:
                return httpx.Response(200, json=reply("invalid json", model=QWEN3_TAG))
        return inner.handle_request(request)

    adapter.llm.submissions.inner = httpx.MockTransport(controlled)
    with pytest.raises(LLMError):
        run(store, composition=adapter)
    count = len(chats)
    pause.request(store)
    with pytest.raises(ValueError, match="UNCERTAIN"):
        run(store, composition=adapter, resume=True)
    assert pause.status(store)["operator_state"] == "PAUSE_REQUESTED"
    assert len(chats) == count
    with store.connect() as con:
        assert (
            con.execute("SELECT COUNT(*) FROM inference_submissions").fetchone()[0] == 1
        )
        assert con.execute("SELECT COUNT(*) FROM inference_retries").fetchone()[0] == 0


def resident_guard(values):
    stream = iter(values)

    def read():
        value = next(stream)
        if isinstance(value, Exception):
            raise value
        return value

    guard = ResidentGuard(
        read, None, entry_bytes=REDUCED_START_BYTES, wait=lambda _: None
    )
    guard.resident = lambda: True
    guard.preflight()
    guard.resident = lambda: False
    return guard


@pytest.mark.parametrize(
    "tail",
    [
        [REDUCED_START_BYTES, FLOOR_BYTES + 1, FLOOR_BYTES + 1],
        [REDUCED_START_BYTES] * 3 + [FLOOR_BYTES + 1],
        [REDUCED_START_BYTES, OSError("controlled failed measurement")],
    ],
)
def test_residence_loss_rejects_transient_ram_and_failed_measurements(tail):
    guard = resident_guard([FLOOR_BYTES + 1] * 3 + tail)
    with pytest.raises(LLMError) as error:
        guard.before_load()
    assert error.value.failure == Failure.RESOURCE


def test_residence_loss_requires_three_new_entry_samples_and_immediate_recheck():
    guard = resident_guard([FLOOR_BYTES + 1] * 3 + [REDUCED_START_BYTES] * 5)
    guard.before_load()
    assert len([s for s in guard.snapshot() if s["stage"] == "new_load_preflight"]) == 3
    assert guard.snapshot()[-1]["stage"] == "before_model_load"
    guard.before_submission()
    assert guard.snapshot()[-1]["stage"] == "before_model_load"


def test_residence_loss_cannot_wait_past_request_deadline():
    guard = resident_guard([FLOOR_BYTES + 1] * 3 + [REDUCED_START_BYTES] * 4)
    now = [100.0]
    guard.clock = lambda: now[0]
    guard.wait = lambda seconds: now.__setitem__(0, now[0] + seconds)
    guard.request_deadline = 101.5
    with pytest.raises(LLMError) as error:
        guard.before_load()
    assert error.value.failure == Failure.BUDGET
    assert now[0] == 101.0
