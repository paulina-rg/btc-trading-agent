"""Approved immutable risk-v1 and exact bounded financial inputs."""

import hashlib
import json
from decimal import Context, Decimal
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BeforeValidator, ConfigDict, Field, model_validator

from app.schemas.common import Contract

# Independent of the caller's decimal context, including traps and rounding.
ARITHMETIC = Context(prec=100, Emin=-999, Emax=999)


def bounded(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("Exact decimal required")
    if len(str(value)) > 80:
        raise ValueError("Financial representation too long")
    number = Decimal(value)
    if not number.is_finite():
        raise ValueError("Finite decimal required")
    digits = number.as_tuple()
    if len(digits.digits) > 30 or not -18 <= digits.exponent <= 18:
        raise ValueError("Financial precision/magnitude unsupported")
    if number.copy_abs() > Decimal("1e18"):
        raise ValueError("Financial magnitude unsupported")
    return number


def bounded_result(value):
    """Derived amounts/ratios may use the full local calculation precision."""
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("Exact result required")
    if len(str(value)) > 140:
        raise ValueError("Result representation too long")
    number = Decimal(value)
    parts = number.as_tuple()
    if (
        not number.is_finite()
        or len(parts.digits) > 110
        or not -120 <= parts.exponent <= 60
    ):
        raise ValueError("Result magnitude/precision unsupported")
    return number


Exact = Annotated[Decimal, BeforeValidator(bounded)]
Positive = Annotated[Exact, Field(gt=0)]
NonNegative = Annotated[Exact, Field(ge=0)]
ResultPositive = Annotated[Decimal, BeforeValidator(bounded_result), Field(gt=0)]
ResultNonNegative = Annotated[Decimal, BeforeValidator(bounded_result), Field(ge=0)]


class Frozen(Contract):
    model_config = ConfigDict(extra="forbid", frozen=True, validate_default=True)


class RiskPolicy(Frozen):
    @model_validator(mode="before")
    @classmethod
    def no_booleans(cls, data):
        if isinstance(data, dict) and any(isinstance(v, bool) for v in data.values()):
            raise ValueError("Boolean policy values forbidden")
        return data

    policy_id: Literal["risk-v1"]
    symbol: Literal["BTCUSDT"]
    market: Literal["SPOT"]
    base_currency: Literal["BTC"]
    quote_currency: Literal["USDT"]
    initial_capital: Annotated[Exact, Field(ge=50000, le=50000)]
    risk_fraction: Annotated[Exact, Field(ge=Decimal("0.01"), le=Decimal("0.01"))]
    stop_fraction: Annotated[Exact, Field(ge=Decimal("0.04"), le=Decimal("0.04"))]
    target_fraction: Annotated[Exact, Field(ge=Decimal("0.08"), le=Decimal("0.08"))]
    exposure_limit: Annotated[Exact, Field(ge=Decimal("0.50"), le=Decimal("0.50"))]
    daily_loss_limit: Annotated[Exact, Field(ge=Decimal("0.02"), le=Decimal("0.02"))]
    slippage: Annotated[Exact, Field(ge=Decimal("0.0005"), le=Decimal("0.0005"))]
    official_fee: Annotated[Exact, Field(ge=0, le=0)]
    sensitivity_fee: Annotated[Exact, Field(ge=Decimal("0.0005"), le=Decimal("0.0005"))]
    candle_max_age_seconds: Literal[86400]
    protective_interval_seconds: Literal[60]
    model_frequency: Literal["1d UTC"]
    max_positions: Literal[1]
    direction: Literal["LONG_ONLY"]
    leverage: Literal["FORBIDDEN"]
    shorts: Literal["FORBIDDEN"]
    rebuy: Literal["FORBIDDEN"]
    initial_status: Literal["STOPPED"]
    execution: Literal["PAPER_ONLY"]
    ambiguous_ohlc: Literal["STOP_FIRST"]

    @property
    def fingerprint(self):
        canonical = json.dumps(self.model_dump(mode="json"), sort_keys=True)
        return hashlib.sha256(canonical.encode()).hexdigest()


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate configuration key")
        result[key] = value
    return result


def load_policy() -> RiskPolicy:
    """Fixed backend-owned path; no HTTP/LLM/environment path overrides."""
    path = Path(__file__).resolve().parents[3] / "config/risk.json"
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)
    for field in (
        "initial_capital",
        "risk_fraction",
        "stop_fraction",
        "target_fraction",
        "exposure_limit",
        "daily_loss_limit",
        "slippage",
        "official_fee",
        "sensitivity_fee",
    ):
        if not isinstance(data.get(field), str):
            raise ValueError("Configuration financial values must be decimal strings")
    return RiskPolicy.model_validate(data)
