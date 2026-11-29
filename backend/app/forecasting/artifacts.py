"""Verificar los cinco bytes originales antes de cualquier deserialización."""

import hashlib
import io
import warnings
from dataclasses import dataclass
from time import perf_counter

import joblib
import numpy as np
import sklearn
import torch
from sklearn.exceptions import InconsistentVersionWarning
from sklearn.preprocessing import StandardScaler

from app.forecasting.config import ARTIFACTS, HASHES, SEEDS
from app.forecasting.errors import ForecastError
from app.forecasting.model import LSTMRegressor

SHAPES = {
    "lstm.weight_ih_l0": (128, 1),
    "lstm.weight_hh_l0": (128, 32),
    "lstm.bias_ih_l0": (128,),
    "lstm.bias_hh_l0": (128,),
    "output.weight": (1, 32),
    "output.bias": (1,),
}


def verified_bytes():
    result = {}
    for name, expected in HASHES.items():
        try:
            data = (ARTIFACTS / name).read_bytes()
        except OSError as exc:
            raise ForecastError(f"Artifact unavailable: {name}") from exc
        if hashlib.sha256(data).hexdigest() != expected:
            raise ForecastError(f"Artifact SHA-256 mismatch: {name}")
        result[name] = data
    return result


def validate_checkpoint(checkpoint, seed):
    if not isinstance(checkpoint, dict):
        raise ForecastError("Invalid checkpoint")
    expected = {
        "seed": seed,
        "epochs": {101: 21, 202: 8, 303: 4}[seed],
        "hidden_size": 32,
        "lookback": 20,
        "learning_rate": 0.001,
        "gpu": "Tesla T4",
    }
    if any(checkpoint.get(k) != v for k, v in expected.items()):
        raise ForecastError("Checkpoint metadata mismatch")
    state = checkpoint.get("state_dict")
    if not isinstance(state, dict) or set(state) != set(SHAPES):
        raise ForecastError("Invalid state_dict keys")
    for key, shape in SHAPES.items():
        value = state[key]
        if (
            not isinstance(value, torch.Tensor)
            or tuple(value.shape) != shape
            or value.dtype != torch.float32
            or value.device.type != "cpu"
            or not torch.isfinite(value).all().item()
        ):
            raise ForecastError(f"Invalid state_dict tensor: {key}")
    return state


def validate_scaler(scaler, kind):
    fields = ("n_features_in_", "with_mean", "with_std", "n_samples_seen_")
    if any(not hasattr(scaler, key) for key in fields):
        raise ForecastError("Missing scaler metadata")
    if (
        type(scaler) is not StandardScaler
        or scaler.n_features_in_ != 1
        or scaler.with_mean is not True
        or scaler.with_std is not True
        or scaler.n_samples_seen_ != {"X": 45300, "y": 2265}[kind]
    ):
        raise ForecastError("Invalid scaler metadata")
    for key in ("mean_", "var_", "scale_"):
        value = getattr(scaler, key, None)
        if (
            not isinstance(value, np.ndarray)
            or value.shape != (1,)
            or not np.isfinite(value).all()
        ):
            raise ForecastError(f"Invalid scaler {key}")
    if scaler.scale_[0] <= 0 or scaler.var_[0] < 0:
        raise ForecastError("Invalid scaler scale/variance")
    mean, scale = {
        "X": (0.001669431852, 0.039061579526),
        "y": (0.001639641481, 0.038807246291),
    }[kind]
    if not np.isclose(scaler.mean_[0], mean, atol=1e-12, rtol=0) or not np.isclose(
        scaler.scale_[0], scale, atol=1e-12, rtol=0
    ):
        raise ForecastError("Scaler parameters mismatch")


@dataclass(frozen=True)
class LoadedArtifacts:
    models: tuple
    scaler_x: StandardScaler
    scaler_y: StandardScaler
    load_ms: float


def load_artifacts():
    started = perf_counter()
    data = verified_bytes()
    if sklearn.__version__ != "1.6.1":
        raise ForecastError("Scikit-learn 1.6.1 required for official parity")
    models = []
    for seed in SEEDS:
        checkpoint = torch.load(
            io.BytesIO(data[f"lstm1_seed_{seed}.pt"]),
            map_location="cpu",
            weights_only=True,
        )
        state = validate_checkpoint(checkpoint, seed)
        model = LSTMRegressor().to("cpu")
        model.load_state_dict(state, strict=True)
        model.requires_grad_(False)
        model.eval()
        models.append(model)
    scalers = []
    for kind in ("X", "y"):
        with warnings.catch_warnings():
            warnings.simplefilter("error", InconsistentVersionWarning)
            scaler = joblib.load(io.BytesIO(data[f"scaler_{kind}_TR.joblib"]))
        validate_scaler(scaler, kind)
        scalers.append(scaler)
    return LoadedArtifacts(tuple(models), *scalers, (perf_counter() - started) * 1000)
