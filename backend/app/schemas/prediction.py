from datetime import date, timedelta
from uuid import UUID

from pydantic import model_validator

from app.schemas.common import Contract, Count, Finite, Instant, Symbol, Text


class SeedPredictions(Contract):
    seed_101: Finite | None = None
    seed_202: Finite | None = None
    seed_303: Finite | None = None


class Prediction(Contract):
    prediction_id: UUID
    symbol: Symbol
    observed_candle_date: date
    target_date: date
    predicted_return: Finite
    model_version: Text
    generated_at: Instant
    inference_ms: Count | None = None
    seed_predictions: SeedPredictions | None = None

    @model_validator(mode="after")
    def next_day(self):
        if self.target_date != self.observed_candle_date + timedelta(days=1):
            raise ValueError("Target must be the next UTC date")
        return self
