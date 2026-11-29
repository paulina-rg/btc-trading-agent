"""Paridad de una ventana histórica, offline y sin evaluación financiera."""

import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from decimal import Decimal
from importlib.metadata import version

import numpy as np
import torch
from sklearn.exceptions import InconsistentVersionWarning
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from app.db.repositories import MarketRepository
from app.db.session import DatabaseSettings, make_engine, transaction
from app.forecasting.config import FIXTURE, FIXTURE_HASH, ROOT, SEEDS, TOLERANCE
from app.forecasting.errors import ForecastError
from app.forecasting.inference import prepare_tensor
from app.forecasting.service import ForecastService
from app.market.indicators import build_snapshot
from app.schemas.market import MarketCandle, MarketSnapshot
from app.schemas.prediction import Prediction


def require(condition, message):
    if not condition:
        raise ForecastError(message)


def fixture_window():
    data = FIXTURE.read_bytes()
    require(hashlib.sha256(data).hexdigest() == FIXTURE_HASH, "Fixture hash mismatch")
    fixture = json.loads(data)
    candles = [MarketCandle.model_validate(c) for c in fixture["candles"]]
    snapshot = build_snapshot(candles)
    original = MarketSnapshot.model_validate(
        snapshot.model_dump()
        | {"returns20": list(map(float, fixture["returns20_csv"]))}
    )
    require(str(snapshot.candle_date) == "2026-11-18", "Observed date mismatch")
    require(snapshot.close == Decimal("63071.49"), "Close mismatch")
    require(snapshot.sma20 == Decimal("72795.0045"), "SMA20 mismatch")
    return fixture, candles, original, snapshot


def prediction_correspondence(certified, candidate):
    """Comparar inferencias independientes, sin exigir UUID/reloj/latencia iguales."""
    certified = Prediction.model_validate(certified.model_dump())
    candidate = Prediction.model_validate(candidate.model_dump())
    metadata = ("symbol", "observed_candle_date", "target_date", "model_version")
    metadata_equal = all(
        getattr(certified, key) == getattr(candidate, key) for key in metadata
    )
    require(
        certified.seed_predictions is not None
        and candidate.seed_predictions is not None,
        "Complete certified and persisted seeds required",
    )
    errors = {}
    for seed in SEEDS:
        key = f"seed_{seed}"
        left = getattr(certified.seed_predictions, key)
        right = getattr(candidate.seed_predictions, key)
        require(left is not None and right is not None, "Missing comparison seed")
        errors[key] = abs(left - right)
    errors["ensemble"] = abs(certified.predicted_return - candidate.predicted_return)
    return {
        "metadata_equal": metadata_equal,
        "absolute_errors": errors,
        "absolute_tolerance": TOLERANCE,
        "relative_tolerance": 0,
        "matches_certified": metadata_equal
        and all(error <= TOLERANCE for error in errors.values()),
    }


def candles_equal(original, recovered):
    """Igualdad integral por identidad; Decimal permanece exacto."""

    def candle_map(candles):
        result = {}
        for candle in candles:
            candle = MarketCandle.model_validate(candle.model_dump())
            identity = (candle.symbol, candle.interval, candle.candle_date)
            require(identity not in result, "Duplicate diagnostic candle")
            result[identity] = candle
        return result

    return len(original) == len(recovered) == 21 and candle_map(original) == candle_map(
        recovered
    )


def persistence_check(service, snapshot, candles, certified, *, report=None):
    # Compartir el informe permite conservar el resultado de la comprobación fallida.
    if report is None:
        report = {}
    report.update(verified=False)
    base = ROOT / "data/runtime"
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="forecast-parity-", dir=base) as directory:
        path = os.path.join(directory, "parity.sqlite3")
        env = os.environ.copy() | {"SQLITE_PATH": path}

        def migrate(*args):
            result = subprocess.run(
                [sys.executable, "-m", "alembic", *args],
                cwd=ROOT / "backend",
                env=env,
                capture_output=True,
                text=True,
            )
            require(result.returncode == 0, "Temporary database migration/check failed")
            return result.stdout.strip()

        migrate("upgrade", "head")
        settings = DatabaseSettings(sqlite_path=path)
        engine = make_engine(settings)
        try:
            with transaction(engine) as session:
                for candle in candles:
                    MarketRepository(session).put_candle(candle)
            prediction = service.predict_and_save(snapshot, engine)
            report["prediction_correspondence"] = prediction_correspondence(
                certified, prediction
            )
            require(
                report["prediction_correspondence"]["matches_certified"],
                "Persisted prediction differs from certified snapshot prediction",
            )
        finally:
            engine.dispose()
        engine = make_engine(settings)
        try:
            with transaction(engine) as session:
                repo = MarketRepository(session)
                report["roundtrip_equal"] = (
                    repo.get_prediction(prediction.prediction_id) == prediction
                )
                require(report["roundtrip_equal"], "Prediction roundtrip mismatch")
                require(repo.predictions() == [prediction], "Prediction query mismatch")
                recovered_candles = repo.candles()
                report["candles"] = {
                    "original_count": len(candles),
                    "recovered_count": len(recovered_candles),
                    "full_contracts_equal": candles_equal(candles, recovered_candles),
                }
                require(
                    report["candles"]["full_contracts_equal"],
                    "Full candle persistence mismatch",
                )
                connection = session.connection()
                integrity = (
                    connection.exec_driver_sql("PRAGMA integrity_check").scalars().all()
                )
                fk = connection.exec_driver_sql("PRAGMA foreign_key_check").all()
                require(integrity == ["ok"] and not fk, "SQLite integrity failure")
                require(
                    connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1,
                    "Foreign keys disabled",
                )
                operational = set(inspect(connection).get_table_names()) - {
                    "alembic_version",
                    "market_candles",
                    "predictions",
                }
                for table in operational:
                    require(
                        session.scalar(text(f'SELECT count(*) FROM "{table}"')) == 0,
                        "Unexpected operational records",
                    )
        finally:
            engine.dispose()
        alembic = migrate("check")
    report.update(
        verified=True,
        integrity_check=integrity,
        foreign_key_check=[],
        operational_records=0,
        alembic_check=alembic,
    )
    return report


def run_diagnostic():
    report = {
        "verified": False,
        "diagnostic_version": "010.1",
        "recorded_at": datetime.now(UTC).isoformat(),
        "scope": (
            "Single historical window inference parity; no training, scaler refit, "
            "backtesting, TE evaluation or trading."
        ),
        "versions": {
            name: version(name)
            for name in (
                "torch",
                "numpy",
                "scikit-learn",
                "joblib",
                "scipy",
                "threadpoolctl",
            )
        },
        "python": platform.python_version(),
        "device": "cpu",
        "torch_cuda_version": torch.version.cuda,
        "cuda_available": torch.cuda.is_available(),
    }
    try:
        require(report["python"] == "3.12.10", "Official Python 3.12.10 required")
        require(
            report["versions"]["torch"] == "2.10.0+cpu"
            and torch.version.cuda is None
            and not torch.cuda.is_available(),
            "CPU distribution required",
        )
        fixture, candles, original, snapshot = fixture_window()
        service = ForecastService().initialize()
        artifacts = service._artifacts
        tensor_a = prepare_tensor(original.returns20, artifacts.scaler_x)
        tensor_b = prepare_tensor(snapshot.returns20, artifacts.scaler_x)
        report["load_ms"] = service.load_ms
        report["input"] = {
            "shape": list(tensor_a.shape),
            "dtype": str(tensor_a.dtype),
            "device": str(tensor_a.device),
        }
        report["returns_max_abs_difference"] = float(
            np.max(np.abs(np.array(original.returns20) - snapshot.returns20))
        )
        require(
            np.allclose(original.returns20, snapshot.returns20, atol=1e-14, rtol=0),
            "Returns reconstruction mismatch",
        )
        report["scaled_tensor_equal"] = torch.equal(tensor_a, tensor_b)
        require(report["scaled_tensor_equal"], "Scaled tensor mismatch")
        a, b = service.predict(original), service.predict(snapshot)
        report["prediction_original_returns"] = a.model_dump(mode="json")
        report["prediction_market_snapshot"] = b.model_dump(mode="json")
        report["absolute_tolerance"] = TOLERANCE
        report["relative_tolerance"] = 0
        errors = {}
        for seed in SEEDS:
            key = f"seed_{seed}"
            expected = float(fixture["expected"]["seed_returns"][str(seed)])
            errors[key] = abs(getattr(a.seed_predictions, key) - expected)
            require(
                getattr(a.seed_predictions, key) == getattr(b.seed_predictions, key),
                "Snapshot seed mismatch",
            )
        errors["ensemble"] = abs(
            a.predicted_return - float(fixture["expected"]["ensemble_return"])
        )
        report["absolute_errors"] = errors
        require(
            all(e <= TOLERANCE for e in errors.values()),
            "Historical prediction parity failed",
        )
        require(a.predicted_return == b.predicted_return, "Snapshot ensemble mismatch")
        require(str(a.target_date) == "2026-11-19", "Target date mismatch")
        report["notebook_parity_verified"] = True
        report["hashes_verified"] = True
        report["scalers"] = {
            kind: {
                "mean": s.mean_.tolist(),
                "variance": s.var_.tolist(),
                "scale": s.scale_.tolist(),
                "n_samples_seen": int(s.n_samples_seen_),
                "n_features_in": int(s.n_features_in_),
            }
            for kind, s in (("X", artifacts.scaler_x), ("y", artifacts.scaler_y))
        }
        report["persistence"] = {}
        persistence_check(service, snapshot, candles, b, report=report["persistence"])
        report["verified"] = True
    except (
        ForecastError,
        OSError,
        ValueError,
        RuntimeError,
        AttributeError,
        SQLAlchemyError,
        InconsistentVersionWarning,
    ) as exc:
        # No payloads, SQL, rutas personales ni texto arbitrario de excepciones.
        report["failure_type"] = type(exc).__name__
        if isinstance(exc, ForecastError):
            report["failure"] = str(exc)
    return report


def main():
    report = run_diagnostic()
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0 if report["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
