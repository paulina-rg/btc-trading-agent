"""Regresiones 010.1: datos sintéticos, SQLite aislado, originales sin modificar."""

import copy
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import text

from app.db.repositories import MarketRepository
from app.db.session import transaction
from app.forecasting import diagnostics as d
from app.forecasting.artifacts import load_artifacts
from app.forecasting.config import ROOT, TOLERANCE
from app.forecasting.errors import ForecastError
from app.schemas.market import MarketCandle
from app.schemas.prediction import Prediction, SeedPredictions


def certified_prediction():
    fixture, _, _, snapshot = d.fixture_window()
    return Prediction(
        prediction_id=uuid4(),
        symbol="BTCUSDT",
        observed_candle_date=snapshot.candle_date,
        target_date=snapshot.candle_date + timedelta(days=1),
        predicted_return=float(fixture["expected"]["ensemble_return"]),
        model_version="lstm-v1",
        generated_at=datetime.now(UTC),
        inference_ms=7,
        seed_predictions=SeedPredictions(
            **{
                f"seed_{seed}": float(value)
                for seed, value in fixture["expected"]["seed_returns"].items()
            }
        ),
    )


def candidate_for(reference, scenario):
    candidate = copy.deepcopy(reference)
    candidate.prediction_id = uuid4()
    candidate.generated_at += timedelta(seconds=1)
    candidate.inference_ms = 9
    if scenario == "ensemble":
        candidate.predicted_return = 0.99
    elif scenario == "seed":
        candidate.seed_predictions.seed_202 += 0.01
    elif scenario == "version":
        candidate.model_version = "wrong-model"
    elif scenario == "observed":
        candidate.observed_candle_date -= timedelta(days=1)
        candidate.target_date -= timedelta(days=1)
    elif scenario == "target":
        candidate.target_date += timedelta(days=1)
    elif scenario == "symbol":
        candidate.symbol = "OTHER"
    return candidate


class SyntheticService:
    def __init__(self, certified, scenario, artifacts):
        self.certified, self.scenario, self._artifacts = certified, scenario, artifacts
        self.load_ms = artifacts.load_ms

    def initialize(self):
        return self

    def predict(self, snapshot):
        return copy.deepcopy(self.certified)

    def predict_and_save(self, snapshot, engine):
        candidate = candidate_for(self.certified, self.scenario)
        with transaction(engine) as session:
            repo = MarketRepository(session)
            repo.save_prediction(candidate)
            if self.scenario == "roundtrip":
                session.execute(text("UPDATE predictions SET inference_ms=99"))
            elif self.scenario == "missing":
                session.execute(
                    text("DELETE FROM market_candles WHERE candle_date='2026-10-29'")
                )
            elif self.scenario == "additional":
                candle = repo.candles()[-1].model_dump()
                for key in ("candle_date", "open_time", "close_time"):
                    candle[key] += timedelta(days=1)
                repo.put_candle(MarketCandle.model_validate(candle))
            elif self.scenario == "volume":
                session.execute(
                    text(
                        "UPDATE market_candles SET volume_base='123.4567890123456789' "
                        "WHERE candle_date='2026-10-29'"
                    )
                )
            elif self.scenario == "ohlc":
                session.execute(
                    text(
                        "UPDATE market_candles SET high='99999.1234567890123456789' "
                        "WHERE candle_date='2026-10-29'"
                    )
                )
        return candidate


@pytest.fixture(scope="module")
def loaded():
    return load_artifacts()


def test_correspondence_allows_independent_registration():
    certified = certified_prediction()
    candidate = candidate_for(certified, "valid")
    report = d.prediction_correspondence(certified, candidate)
    assert candidate.prediction_id != certified.prediction_id
    assert candidate.generated_at != certified.generated_at
    assert candidate.inference_ms != certified.inference_ms
    assert report["matches_certified"] and report["metadata_equal"]
    assert all(error == 0 for error in report["absolute_errors"].values())


@pytest.mark.parametrize("scenario", ["ensemble", "seed", "version", "observed"])
def test_prediction_mismatches(scenario):
    certified = certified_prediction()
    candidate = candidate_for(certified, scenario)
    report = d.prediction_correspondence(certified, candidate)
    assert not report["matches_certified"]
    if scenario == "seed":
        assert candidate.predicted_return == certified.predicted_return
        assert report["absolute_errors"]["seed_202"] > TOLERANCE
    if scenario in ("version", "observed"):
        assert report["metadata_equal"] is False


@pytest.mark.parametrize("scenario", ["target", "symbol"])
def test_invalid_candidate_contract(scenario):
    certified = certified_prediction()
    with pytest.raises(ValidationError):
        d.prediction_correspondence(certified, candidate_for(certified, scenario))


@pytest.mark.parametrize("difference,expected", [(0.5e-8, True), (2e-8, False)])
def test_absolute_tolerance_without_relative_allowance(difference, expected):
    certified = certified_prediction()
    candidate = candidate_for(certified, "valid")
    candidate.predicted_return += difference
    candidate.seed_predictions.seed_101 += difference
    assert (
        d.prediction_correspondence(certified, candidate)["matches_certified"]
        is expected
    )


def test_complete_seeds_required():
    certified = certified_prediction()
    candidate = candidate_for(certified, "valid")
    candidate.seed_predictions.seed_202 = None
    with pytest.raises(ForecastError):
        d.prediction_correspondence(certified, candidate)


def test_integral_candles_decimal_and_identity():
    _, candles, _, _ = d.fixture_window()
    assert d.candles_equal(candles, list(reversed(candles)))
    equivalent = copy.deepcopy(candles)
    equivalent[0].volume_base = Decimal(str(equivalent[0].volume_base) + "0")
    assert d.candles_equal(candles, equivalent)
    duplicate = [candles[0], *candles[:-1]]
    with pytest.raises(ForecastError):
        d.candles_equal(candles, duplicate)


def test_certified_persistence_real_database(loaded):
    certified = certified_prediction()
    _, candles, _, snapshot = d.fixture_window()
    service = SyntheticService(certified, "valid", loaded)
    report = d.persistence_check(service, snapshot, candles, certified)
    assert report["verified"] and report["roundtrip_equal"]
    assert report["prediction_correspondence"]["matches_certified"]
    assert report["candles"]["full_contracts_equal"]
    assert report["candles"]["recovered_count"] == 21


@pytest.mark.parametrize(
    "scenario",
    [
        "ensemble",
        "seed",
        "version",
        "observed",
        "target",
        "symbol",
        "roundtrip",
        "missing",
        "additional",
        "volume",
        "ohlc",
    ],
)
def test_diagnostic_discrepancies_fail_with_nonzero_exit(scenario, loaded, monkeypatch):
    service = SyntheticService(certified_prediction(), scenario, loaded)
    monkeypatch.setattr(d, "ForecastService", lambda: service)
    report = d.run_diagnostic()
    assert report["verified"] is False, report
    assert report["persistence"]["verified"] is False
    if scenario in ("ensemble", "seed", "version", "observed"):
        assert not report["persistence"]["prediction_correspondence"][
            "matches_certified"
        ]
    if scenario in ("missing", "additional", "volume", "ohlc"):
        assert not report["persistence"]["candles"]["full_contracts_equal"]
    if scenario == "roundtrip":
        assert not report["persistence"]["roundtrip_equal"]
    monkeypatch.setattr(d, "run_diagnostic", lambda: report)
    assert d.main() == 1


def test_optimized_correspondence_and_candles_fail_closed():
    code = """
from app.forecasting.diagnostics import (
    prediction_correspondence, candles_equal, fixture_window, require, ForecastError
)
from datetime import datetime, UTC, timedelta
from uuid import uuid4
from app.schemas.prediction import Prediction, SeedPredictions
p=Prediction(prediction_id=uuid4(), symbol='BTCUSDT',
 observed_candle_date='2026-11-18',target_date='2026-11-19',
 predicted_return=.001,model_version='lstm-v1',generated_at=datetime.now(UTC),
 seed_predictions=SeedPredictions(seed_101=.001,seed_202=.002,seed_303=.003))
bad=p.model_copy(update={'predicted_return':.99,'model_version':'wrong-model'})
_, candles, _, _=fixture_window()
checks=[prediction_correspondence(p,bad)['matches_certified'],
 candles_equal(candles,candles[:-1])]
for check in checks:
 try: require(check,'expected failure')
 except ForecastError: pass
 else: raise RuntimeError('optimized validation inactive')
"""
    result = subprocess.run(
        [sys.executable, "-O", "-c", code],
        cwd=ROOT / "backend",
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
