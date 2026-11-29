"""Carga explícita reutilizable e inferencia fuera de transacciones."""

from datetime import UTC, datetime, timedelta
from time import perf_counter
from uuid import uuid4

from app.db.repositories import MarketRepository
from app.db.session import transaction
from app.forecasting.artifacts import load_artifacts
from app.forecasting.config import MODEL_VERSION
from app.forecasting.errors import ForecastError
from app.forecasting.inference import infer
from app.schemas.market import MarketSnapshot
from app.schemas.prediction import Prediction, SeedPredictions


class ForecastService:
    def __init__(self):
        self._artifacts = None

    def initialize(self):
        if self._artifacts is None:
            self._artifacts = load_artifacts()
        return self

    @property
    def load_ms(self):
        if self._artifacts is None:
            raise ForecastError("Explicit initialization required")
        return self._artifacts.load_ms

    def predict(self, snapshot: MarketSnapshot) -> Prediction:
        if self._artifacts is None:
            raise ForecastError("Explicit initialization required")
        started = perf_counter()
        snapshot = MarketSnapshot.model_validate(snapshot.model_dump())
        individual, ensemble = infer(self._artifacts, snapshot.returns20)
        return Prediction(
            prediction_id=uuid4(),
            symbol=snapshot.symbol,
            observed_candle_date=snapshot.candle_date,
            target_date=snapshot.candle_date + timedelta(days=1),
            predicted_return=ensemble,
            model_version=MODEL_VERSION,
            generated_at=datetime.now(UTC),
            inference_ms=round((perf_counter() - started) * 1000),
            seed_predictions=SeedPredictions(
                **dict(zip(("seed_101", "seed_202", "seed_303"), individual))
            ),
        )

    def predict_and_save(self, snapshot, engine):
        prediction = self.predict(snapshot)
        with transaction(engine) as session:
            MarketRepository(session).save_prediction(prediction)
        return prediction
