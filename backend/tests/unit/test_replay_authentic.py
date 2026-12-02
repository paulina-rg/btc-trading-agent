"""017.B.1 certification: synthetic 2035 inputs and controlled HTTP only."""

import json
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest

from app.llm.config import QWEN3_DIGEST, QWEN3_TAG
from app.llm.errors import LLMError
from app.llm.resources import FLOOR_BYTES, REDUCED_START_BYTES
from app.llm.tools import NAMES, execute
from app.replay import authentic, checkpoints
from app.replay.academic import HASHES, verified
from app.replay.authentic import (
    AuthenticComposition,
    decision_context,
)
from app.replay.authentic_store import AuthenticStore
from app.replay.config import canonical, fingerprint, load_config, load_revision
from app.replay.data import HistoricalData, synthetic_candles
from app.replay.engine import initial, run
from app.replay.local_llm import ReplayLLM, ResidentGuard
from app.schemas.prediction import Prediction
from tests.unit.test_llm import reply


def authorization(manifest):
    # Test fixture only. No authorization file is emitted for the real dataset.
    return dict(
        scope="TE_486_DATES_TEN_PORTFOLIOS_LOCAL_PAPER_ONLY",
        review_identity=manifest["review_identity"],
        manifest_fingerprint=manifest["manifest_fingerprint"],
        experiment_id=manifest["experiment_id"],
        market_convention_approved=True,
        residence_convention_approved=True,
        original_csv_and_extended_volume_differences_approved=True,
        no_automatic_retry_policy_approved=True,
        review_reference="CONTROLLED_TEST_ONLY",
        authorized_by="fixture",
        authorized_at=datetime.now(UTC).isoformat(),
    )


@pytest.fixture
def composition(tmp_path, monkeypatch):
    monkeypatch.setattr(checkpoints, "ROOT", tmp_path)
    monkeypatch.setattr(
        authentic,
        "resources",
        lambda: dict(
            C_free=6 * 1024**3, D_free=10 * 1024**3, available_ram=6 * 1024**3
        ),
    )
    rows = synthetic_candles()
    data = SimpleNamespace(replay_candles=lambda: deepcopy(rows))
    identity = authentic.source_identity()
    manifest = dict(
        experiment_id=str(uuid4()),
        schema=2,
        composition="AUTHENTIC_REPLAY_017B1",
        provenance=authentic.PROVENANCE,
        protocol=load_config(),
        revision=load_revision(),
        source_identity=identity,
        dataset_hashes=HASHES,
        dataset_fingerprint=HistoricalData(rows).fingerprint,
        authentic_config=authentic.config(),
        authentic_config_fingerprint=fingerprint(authentic.config()),
        linear=dict(coefficients=[0.0] * 20, intercept=0.001),
        target_count=8,
        review_identity="CONTROLLED_SYNTHETIC_TEST",
    )
    manifest["manifest_fingerprint"] = fingerprint(manifest)
    store = AuthenticStore.create(manifest)
    adapter = AuthenticComposition(data, authorization(manifest))

    class ControlledForecast:
        calls = 0

        def predict(self, snapshot):
            self.calls += 1
            return Prediction(
                prediction_id=uuid4(),
                symbol="BTCUSDT",
                observed_candle_date=snapshot.candle_date,
                target_date=snapshot.candle_date + timedelta(days=1),
                predicted_return=0.001,
                model_version="lstm-v1",
                generated_at=datetime.now(UTC),
            )

    adapter.forecast = ControlledForecast()
    requests = []

    def handle(request):
        requests.append(request.url.path)
        if request.url.path == "/api/version":
            value = {"version": "0.40.19"}
        elif request.url.path == "/api/tags":
            value = {
                "models": [
                    {"name": QWEN3_TAG, "digest": QWEN3_DIGEST, "size": 2497293803}
                ]
            }
        elif request.url.path == "/api/show":
            value = {
                "details": {"family": "qwen3", "quantization_level": "Q4_K_M"},
                "capabilities": ["completion", "tools"],
            }
        elif request.url.path == "/api/ps":
            value = {
                "models": [
                    {
                        "name": QWEN3_TAG,
                        "digest": QWEN3_DIGEST,
                        "context_length": 2048,
                        "size_vram": 0,
                        "expires_at": (
                            datetime.now(UTC) + timedelta(minutes=5)
                        ).isoformat(),
                    }
                ]
            }
        else:
            body = json.loads(request.content)
            if "tools" in body:
                value = reply(names=NAMES, model=QWEN3_TAG)
            else:
                schema = body["format"]
                actions = schema["$defs"]["Action"]["enum"]
                proposal = dict(
                    action=actions[0],
                    symbol="BTCUSDT",
                    candle_date=schema["properties"]["candle_date"]["enum"][0],
                    reason=schema["properties"]["reason"]["enum"][0],
                )
                value = reply(json.dumps(proposal), model=QWEN3_TAG)
        return httpx.Response(200, json=value)

    adapter.llm = ReplayLLM(
        transport=httpx.MockTransport(handle), resource_reader=lambda: 6 * 1024**3
    )
    # Keep tests fast without changing any production thresholds or waits.
    original_guard = adapter.llm.new_guard

    def guard():
        value = original_guard()
        value.wait = lambda _: None
        return value

    adapter.llm.new_guard = guard
    monkeypatch.setattr(adapter, "progress", lambda *args: None)
    yield store, adapter, requests
    adapter.close()


@pytest.mark.parametrize("name", HASHES)
def test_authentic_hash_rejected_before_use(name):
    with pytest.raises(ValueError, match="HASH_MISMATCH"):
        verified(b"wrong", name)


@pytest.mark.parametrize(
    "change",
    [
        "missing",
        "manifest_fingerprint",
        "experiment_id",
        "market_convention_approved",
        "residence_convention_approved",
        "review_identity",
    ],
)
def test_authorization_absent_or_incompatible(composition, change):
    store, adapter, requests = composition
    if change == "missing":
        adapter.authorization = None
    else:
        adapter.authorization[change] = "incompatible"
    with pytest.raises(ValueError):
        run(store, composition=adapter)
    assert requests == []
    assert adapter.forecast.calls == 0


def test_authentic_context_closed_only_real_generated_at(composition):
    store, adapter, _ = composition
    view = adapter.data.decision(21)
    prediction = adapter.forecast.predict(view.snapshot)
    state = initial(store.identity("LLM_AGENT", "OFFICIAL"))
    context = decision_context(view, prediction, state)
    assert context.mode.value == "HISTORICAL_REPLAY"
    assert context.effective_at == view.cutoff
    assert prediction.generated_at.year != view.cutoff.year
    assert set(execute(name, context)["mode"] for name in ["get_portfolio_state"]) == {
        "HISTORICAL_REPLAY"
    }
    assert not hasattr(context, "data")
    assert "next_return" not in canonical(context.market())
    assert not hasattr(view, "opening")
    assert len(view.snapshot.returns20) == 20


def test_controlled_composition_resume_evidence_and_scenario_independence(composition):
    store, adapter, requests = composition
    run(store, composition=adapter, checkpoint_budget=13)
    report = run(store, composition=adapter, resume=True)
    assert report["status"] == "COMPLETED_AUTHENTIC"
    for state in report["states"].values():
        for item in state["contexts"]:
            assert item["context_id"] == fingerprint(item["context"])
        for item in state["inferences"]:
            assert item["evidence"]["residency_checks"]
            assert all(
                "expires_at" in check for check in item["evidence"]["residency_checks"]
            )
            assert item["evidence"]["resources"]
        assert state["attempt"]["status"] in (
            "PERSISTED_AUTHENTIC",
            "NOT_APPLICABLE_PASSIVE",
        )
    assert (
        requests.count("/api/chat") == 32
    )  # two per proposal, eight dates, two scenarios
    with store.connect() as con:
        assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert list(con.execute("PRAGMA foreign_key_check")) == []
        assert (
            con.execute(
                "SELECT COUNT(*) FROM inference_results WHERE json_extract(data"
                ",'$.binding.kind')='QWEN3'"
            ).fetchone()[0]
            == 16
        )
        bindings = [
            json.loads(r[0])
            for r in con.execute(
                "SELECT binding FROM inference_attempts WHERE json_extract(bind"
                "ing,'$.kind')='QWEN3'"
            )
        ]
        assert len({fingerprint(b) for b in bindings}) == 16
    count = len(requests)
    run(store, composition=adapter, resume=True)
    assert len(requests) == count
    from app.replay.export import export

    destination = export(store)
    assert destination.is_dir()
    assert "SIMULATED_HTTP" in (destination / "inferences.jsonl").read_text()
    assert "thinking" not in (destination / "inferences.jsonl").read_text()


def test_persisted_proposal_recovered_without_calling_transport(composition):
    store, adapter, _ = composition
    binding = dict(context="closed synthetic 2035", scenario="OFFICIAL")
    first = store.inference(binding, lambda: dict(proposal="CONTROLLED_TEST"))
    second = store.inference(binding, lambda: pytest.fail("must not repeat"))
    assert first == second
    changed = binding | {"scenario": "SENSITIVITY"}
    assert store.inference(changed, lambda: dict(proposal="INDEPENDENT_TEST")) != first


def test_uncertain_inference_never_retried_no_hold_or_fallback(composition):
    store, _, _ = composition
    binding = dict(context="controlled", date="2035-01-22")

    def fail():
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        store.inference(binding, fail)
    with pytest.raises(ValueError, match="UNCERTAIN"):
        store.inference(binding, lambda: pytest.fail("unsafe retry"))


def test_ctrl_c_before_send_can_resume(composition):
    store, adapter, _ = composition

    def interrupt(where, combination, number, phase):
        if where == "before" and phase == "PREDICTION_PERSISTED":
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        run(store, composition=adapter, interrupt=interrupt)
    report = run(store, composition=adapter, resume=True, checkpoint_budget=1)
    assert report["checkpoint_count"] > 0


def test_progress_read_only_does_not_take_writer(composition):
    store, adapter, _ = composition
    run(store, composition=adapter, checkpoint_budget=2)
    with store.lease(), store.connect() as con:
        report = authentic.progress(store, con)
    assert report["expected_days"] == 80
    assert report["valid_inferences"] == 0
    assert not any(k in report for k in ("cash", "equity", "pnl"))


@pytest.mark.parametrize(
    "resident,ram,passed",
    [
        (True, FLOOR_BYTES + 1, True),
        (False, FLOOR_BYTES + 1, False),
        (False, REDUCED_START_BYTES, True),
        (True, FLOOR_BYTES - 1, False),
    ],
)
def test_verified_residency_does_not_lower_load_threshold(resident, ram, passed):
    guard = ResidentGuard(
        lambda: ram, None, entry_bytes=REDUCED_START_BYTES, wait=lambda _: None
    )
    guard.resident = lambda: resident
    if passed:
        guard.preflight()
        guard.before_load()
    else:
        with pytest.raises(LLMError):
            guard.preflight()


def test_residence_loss_requires_initial_entry_ram():
    guard = ResidentGuard(
        lambda: FLOOR_BYTES + 1,
        None,
        entry_bytes=REDUCED_START_BYTES,
        wait=lambda _: None,
    )
    guard.resident = lambda: True
    guard.preflight()
    guard.resident = lambda: False
    with pytest.raises(LLMError):
        guard.before_load()


def test_operational_path_cannot_be_passed_as_uuid():
    from app.replay.authentic_store import readonly_store

    with pytest.raises(ValueError):
        readonly_store("data/runtime/agent.sqlite3")


@pytest.mark.parametrize(
    "field,value",
    [
        ("digest", "wrong"),
        ("context_length", 4096),
        ("size_vram", 1),
        ("expires_at", "2000-01-01T00:00:00+00:00"),
        ("name", "another-model"),
    ],
)
def test_residence_must_be_verified(field, value):
    model = dict(
        name=QWEN3_TAG,
        digest=QWEN3_DIGEST,
        context_length=2048,
        size_vram=0,
        expires_at=(datetime.now(UTC) + timedelta(minutes=5)).isoformat(),
    )
    model[field] = value
    client = SimpleNamespace(
        config=SimpleNamespace(model=QWEN3_TAG, digest=QWEN3_DIGEST),
        ps=lambda _: {"models": [model]},
    )
    guard = ResidentGuard(lambda: 6 * 1024**3, client)
    with pytest.raises(LLMError):
        guard.resident()
    if field == "size_vram":
        model["size_vram"] = False
        with pytest.raises(LLMError):
            guard.resident()


def test_linear_fit_is_exactly_tr_only(monkeypatch):
    import numpy as np
    from sklearn.linear_model import LinearRegression

    from app.replay.academic import AcademicData

    fit = LinearRegression.fit
    calls = []

    def recorded(self, x, y):
        calls.append((x.shape, y.shape))
        return fit(self, x, y)

    monkeypatch.setattr(LinearRegression, "fit", recorded)
    data = AcademicData.__new__(AcademicData)
    data.train_x = np.arange(2265 * 20, dtype=np.float64).reshape(2265, 20) / 1000000
    data.train_y = np.zeros(2265, dtype=np.float64)
    result = data.fit_linear()
    assert calls == [((2265, 20), (2265,))]
    assert result["partition"] == "TR"
    assert len(result["coefficients"]) == 20
    data.train_x = np.zeros((3236, 20))
    with pytest.raises(ValueError):
        data.fit_linear()
    assert len(calls) == 1


def test_changed_source_identity_rejects_before_models(composition, monkeypatch):
    store, adapter, requests = composition
    monkeypatch.setattr(authentic, "source_identity", lambda: {})
    with pytest.raises(ValueError, match="identity changed"):
        run(store, composition=adapter)
    assert requests == []
    assert adapter.forecast.calls == 0


def test_invalid_response_is_retained_and_never_retried(composition):
    store, adapter, _ = composition
    binding = dict(kind="CONTROLLED_INVALID_RESPONSE")

    def invalid():
        raise ValueError("INVALID_JSON")

    with pytest.raises(ValueError):
        store.inference(binding, invalid)
    with store.connect() as con:
        assert con.execute("SELECT COUNT(*) FROM inference_errors").fetchone()[0] == 1
        assert con.execute("SELECT COUNT(*) FROM inference_results").fetchone()[0] == 0
    with pytest.raises(ValueError, match="UNCERTAIN"):
        store.inference(binding, lambda: pytest.fail("no JSON retry"))


def test_future_candles_do_not_change_closed_context(composition):
    store, adapter, _ = composition
    rows = synthetic_candles()
    first = HistoricalData(rows).decision(21)
    for row in rows[21:]:
        row.open *= 2
        row.high *= 2
        row.low *= 2
        row.close *= 2
    second = HistoricalData(rows).decision(21)
    assert first.snapshot == second.snapshot
    assert first.cutoff == second.cutoff
