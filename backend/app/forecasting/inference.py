"""Transformaciones originales y media en escala de rendimiento."""

import math

import numpy as np
import torch

from app.forecasting.errors import ForecastError


def prepare_tensor(returns, scaler):
    values = np.asarray(returns, dtype=np.float64)
    if values.shape != (20,) or not np.isfinite(values).all():
        raise ForecastError("Exactly 20 finite returns required")
    scaled = scaler.transform(values.reshape(20, 1))
    if not np.isfinite(scaled).all():
        raise ForecastError("Nonfinite scaled input")
    with np.errstate(over="ignore"):
        values32 = scaled.astype(np.float32).reshape(1, 20, 1)
    if not np.isfinite(values32).all():
        raise ForecastError("Nonfinite float32 input")
    return torch.from_numpy(values32).to("cpu")


def infer(artifacts, returns):
    if len(artifacts.models) != 3:
        raise ForecastError("Complete three-seed ensemble required")
    tensor = prepare_tensor(returns, artifacts.scaler_x)
    predictions = []
    with torch.inference_mode():
        for model in artifacts.models:
            if model.training:
                raise ForecastError("Model must be in eval mode")
            output = model(tensor)
            if (
                output.shape != (1, 1)
                or output.device.type != "cpu"
                or not torch.isfinite(output).all().item()
            ):
                raise ForecastError("Invalid model output")
            restored = artifacts.scaler_y.inverse_transform(output.cpu().numpy())
            if restored.shape != (1, 1) or not np.isfinite(restored).all():
                raise ForecastError("Invalid inverse transform")
            predictions.append(float(restored[0, 0]))
    ensemble = sum(predictions) / 3
    if not math.isfinite(ensemble):
        raise ForecastError("Nonfinite ensemble")
    return tuple(predictions), ensemble
