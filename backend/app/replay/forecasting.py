"""Synthetic adapter checks. No original model inference is composed in 017.A."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class SyntheticLinearAdapter:
    _model: object
    provenance: str = "SYNTHETIC_TEST"

    @classmethod
    def fit_synthetic(cls):
        from sklearn.linear_model import LinearRegression

        # Backend-owned training fixture only; not original academic coefficients.
        x = [[(i + j) / 10000 for j in range(20)] for i in range(25)]
        y = [sum(row) / 20 for row in x]
        return cls(LinearRegression().fit(x, y))

    def predict(self, returns):
        if len(returns) != 20 or not all(math.isfinite(v) for v in returns):
            raise ValueError("20 finite synthetic returns required")
        return float(self._model.predict([returns])[0])


class HistoricalContextAdapter:
    """Read-only fixture tool projection; no gateway client, filesystem or commands."""

    def __init__(self, context, reference_action):
        from app.replay.config import canonical, strict_json

        self._serialized = canonical(
            dict(
                get_market_snapshot=context["snapshot"],
                get_portfolio_state={
                    key: context[key] for key in ("cash", "quantity", "entry_price")
                },
                get_reference_signal=dict(action=reference_action),
            )
        )
        self._parse = strict_json

    def call(self, name):
        tools = self._parse(self._serialized)
        if name not in tools:
            raise ValueError("Unknown historical read-only tool")
        return tools[name]


def frozen_ensemble_input(view):
    """Prepare the original 20-return input; no model loading/inference in 017.A."""
    snapshot = view.snapshot
    return dict(
        provenance="SYNTHETIC_TEST",
        observed_date=snapshot.candle_date.isoformat(),
        target_date=view.cutoff.date().isoformat(),
        returns20=list(snapshot.returns20),
        intended_model="lstm-v1",
        inference_enabled=False,
        transforms="original float64 scaler X -> float32 (1,20,1) CPU; "
        "individual inverse scaler y then mean; no fit",
    )
