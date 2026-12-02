"""Explicit fixture decisions, never represented as authentic Qwen3 responses."""

from dataclasses import dataclass
from decimal import Decimal

from app.trading.signals import reference_action


@dataclass(frozen=True)
class ControlledPrediction:
    predicted_return: float


def reference(snapshot, quantity, predicted):
    @dataclass(frozen=True)
    class Holding:
        quantity_btc: Decimal

    return reference_action(
        ControlledPrediction(float(predicted)), snapshot, Holding(quantity)
    )


def fixture_prediction(model, target_number):
    if model == "ZERO_RETURN":
        return Decimal(0)
    if model not in ("LSTM_ENSEMBLE", "LINEAR_REFERENCE"):
        raise ValueError("Unknown controlled forecast")
    # Days 3 and 8 exercise an intrabar exit and a later native SELL respectively.
    # Controlled test inputs only; no strategy/policy parameter was optimized.
    return Decimal("0.002") if target_number % 4 != 0 else Decimal("-0.002")


def fixture_decision(snapshot, quantity, predicted, target_number):
    action = reference(snapshot, quantity, predicted)
    if target_number % 3 == 1:
        # Deliberate legitimate disagreement; not a fallback.
        action = "HOLD_POSITION" if quantity else "HOLD_CASH"
    return {
        "action": action,
        "provenance": "SYNTHETIC_TEST",
        "model": "controlled-llm-fixture-v1",
    }
