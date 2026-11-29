"""Fallos sintéticos aislados y paridad con los originales verificados."""

import copy
import io
import math
import socket
import subprocess
import sys
from dataclasses import replace
from datetime import UTC, datetime
from unittest.mock import Mock

import joblib
import numpy as np
import pytest
import torch
from pydantic import ValidationError
from sklearn.preprocessing import StandardScaler

from app.forecasting import artifacts, diagnostics
from app.forecasting.config import HASHES, ROOT, SEEDS
from app.forecasting.errors import ForecastError
from app.forecasting.inference import infer, prepare_tensor
from app.forecasting.model import LSTMRegressor
from app.forecasting.service import ForecastService


@pytest.fixture(scope="module")
def loaded():
    return artifacts.load_artifacts()


@pytest.fixture
def window():
    return diagnostics.fixture_window()


def test_original_integrity():
    verified = artifacts.verified_bytes()
    assert set(verified) == set(HASHES)
    assert [len(data) for data in verified.values()] == [20768] * 3 + [623] * 2


@pytest.mark.parametrize("mode", ["missing", "modified", "hash"])
def test_no_deserialization_on_integrity_failure(tmp_path, monkeypatch, mode):
    for name, data in artifacts.verified_bytes().items():
        (tmp_path / name).write_bytes(data)
    name = next(iter(HASHES))
    if mode == "missing":
        (tmp_path / name).unlink()
    elif mode == "modified":
        (tmp_path / name).write_bytes(b"modified")
    else:
        monkeypatch.setattr(artifacts, "HASHES", HASHES | {name: "0" * 64})
    monkeypatch.setattr(artifacts, "ARTIFACTS", tmp_path)
    torch_load, joblib_load = Mock(), Mock()
    monkeypatch.setattr(torch, "load", torch_load)
    monkeypatch.setattr(joblib, "load", joblib_load)
    with pytest.raises(ForecastError):
        artifacts.load_artifacts()
    torch_load.assert_not_called()
    joblib_load.assert_not_called()


@pytest.fixture
def checkpoint():
    return torch.load(
        io.BytesIO(artifacts.verified_bytes()["lstm1_seed_101.pt"]),
        map_location="cpu",
        weights_only=True,
    )


@pytest.mark.parametrize(
    "key,value",
    [
        ("seed", 202),
        ("epochs", 20),
        ("lookback", 21),
        ("hidden_size", 64),
        ("learning_rate", 0.1),
        ("gpu", "other"),
    ],
)
def test_invalid_metadata(checkpoint, key, value):
    checkpoint[key] = value
    with pytest.raises(ForecastError):
        artifacts.validate_checkpoint(checkpoint, 101)


@pytest.mark.parametrize("mode", ["missing", "extra", "shape", "dtype", "nan", "inf"])
def test_invalid_state(checkpoint, mode):
    state = checkpoint["state_dict"]
    key = "output.bias"
    if mode == "missing":
        del state[key]
    elif mode == "extra":
        state["unexpected"] = torch.zeros(1)
    elif mode == "shape":
        state[key] = torch.zeros(2)
    elif mode == "dtype":
        state[key] = state[key].double()
    else:
        state[key][0] = float(mode)
    with pytest.raises(ForecastError):
        artifacts.validate_checkpoint(checkpoint, 101)


@pytest.mark.parametrize(
    "key,value",
    [
        ("with_mean", False),
        ("with_std", False),
        ("n_features_in_", 2),
        ("n_samples_seen_", 1),
        ("scale_", np.array([0.0])),
        ("scale_", np.array([-1.0])),
        ("mean_", np.array([math.nan])),
        ("var_", np.array([math.inf])),
        ("mean_", np.zeros(2)),
    ],
)
def test_invalid_scaler(loaded, key, value):
    scaler = copy.deepcopy(loaded.scaler_x)
    setattr(scaler, key, value)
    with pytest.raises(ForecastError):
        artifacts.validate_scaler(scaler, "X")


def test_wrong_scaler_type():
    with pytest.raises(ForecastError):
        artifacts.validate_scaler(object(), "X")


def test_version_mismatch(monkeypatch):
    monkeypatch.setattr(artifacts.sklearn, "__version__", "1.8.0")
    with pytest.raises(ForecastError):
        artifacts.load_artifacts()


def test_no_unsafe_load_fallback(monkeypatch):
    loader = Mock(side_effect=RuntimeError("load rejected"))
    monkeypatch.setattr(torch, "load", loader)
    service = ForecastService()
    with pytest.raises(RuntimeError):
        service.initialize()
    assert service._artifacts is None
    assert loader.call_count == 1
    assert loader.call_args.kwargs["weights_only"] is True


def test_incomplete_initialization_never_published(monkeypatch):
    real = torch.load
    calls = 0

    def loader(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("second seed failed")
        return real(*args, **kwargs)

    monkeypatch.setattr(torch, "load", loader)
    service = ForecastService()
    with pytest.raises(RuntimeError):
        service.initialize()
    assert service._artifacts is None


@pytest.mark.parametrize("value", [math.inf, math.nan, 1e100])
def test_invalid_transform_output(value):
    scaler = Mock(transform=lambda x: np.full((20, 1), value))
    with pytest.raises(ForecastError):
        prepare_tensor([0.0] * 20, scaler)


def test_invalid_inverse_output(loaded):
    scaler = Mock(inverse_transform=lambda x: np.array([[math.nan]]))
    with pytest.raises(ForecastError):
        infer(replace(loaded, scaler_y=scaler), [0.0] * 20)


def test_safe_load_strict_and_reuse(monkeypatch):
    original_load = torch.load
    loader = Mock(wraps=original_load)
    monkeypatch.setattr(torch, "load", loader)
    original_strict = LSTMRegressor.load_state_dict
    strict = []

    def checked(model, state, **kwargs):
        strict.append(kwargs)
        return original_strict(model, state, **kwargs)

    monkeypatch.setattr(LSTMRegressor, "load_state_dict", checked)
    service = ForecastService()
    assert loader.call_count == 0
    service.initialize().initialize()
    assert loader.call_count == 3
    assert all(
        call.kwargs == {"map_location": "cpu", "weights_only": True}
        for call in loader.call_args_list
    )
    assert strict == [{"strict": True}] * 3


@pytest.mark.parametrize(
    "returns", [[0.0] * 19, [0.0] * 21, [math.nan] * 20, [math.inf] * 20]
)
def test_invalid_returns(loaded, returns):
    with pytest.raises(ForecastError):
        prepare_tensor(returns, loaded.scaler_x)


def test_input_and_frozen_models(loaded, window, monkeypatch):
    tensor = prepare_tensor(window[2].returns20, loaded.scaler_x)
    assert tensor.shape == (1, 20, 1)
    assert tensor.dtype == torch.float32 and tensor.device.type == "cpu"
    for model in loaded.models:
        assert not model.training
        assert all(not p.requires_grad for p in model.parameters())

    def forbidden(*args, **kwargs):
        pytest.fail("Training/refit/network forbidden")

    monkeypatch.setattr(StandardScaler, "fit", forbidden)
    monkeypatch.setattr(StandardScaler, "fit_transform", forbidden)
    monkeypatch.setattr(StandardScaler, "partial_fit", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    individual, ensemble = infer(loaded, window[2].returns20)
    assert ensemble == sum(individual) / 3


def test_individual_inverse_and_no_grad(loaded):
    class Model:
        training = False

        def __init__(self, value):
            self.value = value

        def __call__(self, tensor):
            assert not torch.is_grad_enabled()
            return torch.tensor([[self.value]], dtype=torch.float32)

    models = tuple(Model(v) for v in (-2.0, 0.0, 2.0))
    inverse = Mock(wraps=loaded.scaler_y.inverse_transform)
    scaler = Mock(inverse_transform=inverse)
    individual, ensemble = infer(
        replace(loaded, models=models, scaler_y=scaler), [0.0] * 20
    )
    assert inverse.call_count == 3
    assert individual[0] < 0 < individual[2]
    assert ensemble == sum(individual) / 3


@pytest.mark.parametrize("mode", ["partial", "nan", "shape", "failure", "training"])
def test_seed_failure(loaded, window, mode):
    class Broken:
        training = mode == "training"

        def __call__(self, x):
            if mode == "failure":
                raise RuntimeError("seed failed")
            return torch.full((1, 2) if mode == "shape" else (1, 1), math.nan)

    models = loaded.models[:2] if mode == "partial" else (*loaded.models[:2], Broken())
    with pytest.raises((ForecastError, RuntimeError)):
        infer(replace(loaded, models=models), window[2].returns20)


def test_real_parity(loaded, window):
    fixture, _, original, snapshot = window
    a, b = (
        prepare_tensor(original.returns20, loaded.scaler_x),
        prepare_tensor(snapshot.returns20, loaded.scaler_x),
    )
    assert torch.equal(a, b)
    assert np.allclose(original.returns20, snapshot.returns20, atol=1e-14, rtol=0)
    for source in (original, snapshot):
        individual, ensemble = infer(loaded, source.returns20)
        for seed, value in zip(SEEDS, individual):
            assert value == pytest.approx(
                float(fixture["expected"]["seed_returns"][str(seed)]), abs=1e-8, rel=0
            )
        assert ensemble == pytest.approx(
            float(fixture["expected"]["ensemble_return"]), abs=1e-8, rel=0
        )


def test_service_contract_and_validation(loaded, window):
    service = ForecastService()
    with pytest.raises(ForecastError):
        service.predict(window[2])
    service._artifacts = loaded
    before = datetime.now(UTC)
    prediction = service.predict(window[2])
    assert prediction.generated_at >= before
    assert str(prediction.target_date) == "2026-11-19"
    assert prediction.model_version == "lstm-v1" and prediction.inference_ms >= 0
    for field, value in (
        ("returns20", [0.0] * 19),
        ("returns20", [math.nan] * 20),
        ("symbol", "OTHER"),
        ("candle_date", "invalid"),
    ):
        bad = window[2].model_copy(update={field: value})
        with pytest.raises(ValidationError):
            service.predict(bad)


def test_diagnostic_success(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Diagnostic must remain offline")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    report = diagnostics.run_diagnostic()
    assert report["verified"], report
    assert report["persistence"]["roundtrip_equal"]


def test_diagnostic_failure(monkeypatch):
    monkeypatch.setattr(diagnostics, "FIXTURE_HASH", "0" * 64)
    report = diagnostics.run_diagnostic()
    assert report["verified"] is False
    assert report["failure"] == "Fixture hash mismatch"
    assert diagnostics.main() == 1


def test_optimized_validation_and_no_import_load():
    code = """
import torch, joblib, socket
def forbidden(*a, **k): raise RuntimeError('unexpected side effect')
torch.load = joblib.load = socket.socket.connect = forbidden
import app.forecasting.service
import app.forecasting.diagnostics as d
try: d.require(False, 'active')
except d.ForecastError: pass
else: raise RuntimeError('validation disabled')
"""
    result = subprocess.run(
        [sys.executable, "-O", "-c", code],
        cwd=ROOT / "backend",
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
