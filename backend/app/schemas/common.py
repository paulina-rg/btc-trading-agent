import re
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_default=True)


def decimal_input(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("Use an exact decimal string, integer or Decimal")
    return value


def numeric_input(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Expected a numeric value, excluding bool")
    return value


def instant_input(value):
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:[0-9]{2}"
        r"(?:\.[0-9]+)?(?:[Zz]|[+-][0-9]{2}:[0-9]{2})",
        value,
    ):
        raise ValueError(
            "Expected datetime or ISO timestamp with explicit time and zone"
        )
    return value


def utc(value: datetime) -> datetime:
    if value.utcoffset() is None:
        raise ValueError("Timezone required")
    return value.astimezone(UTC)


Money = Annotated[Decimal, BeforeValidator(decimal_input), Field(allow_inf_nan=False)]
NonNegativeMoney = Annotated[Money, Field(ge=0)]
PositiveMoney = Annotated[Money, Field(gt=0)]
Finite = Annotated[float, BeforeValidator(numeric_input), Field(allow_inf_nan=False)]
Count = Annotated[int, Field(strict=True, ge=0)]
Instant = Annotated[datetime, BeforeValidator(instant_input), AfterValidator(utc)]
Symbol = Literal["BTCUSDT"]
Text = Annotated[str, Field(strict=True, min_length=1, max_length=1000)]


class Action(StrEnum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD_POSITION = "HOLD_POSITION"
    HOLD_CASH = "HOLD_CASH"


class AgentStatus(StrEnum):
    STOPPED = "STOPPED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"


class RunStatus(StrEnum):
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class ExecutionMode(StrEnum):
    LIVE_PAPER = "LIVE_PAPER"
    HISTORICAL_REPLAY = "HISTORICAL_REPLAY"


class RiskResult(StrEnum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class OrderSide(StrEnum):
    BUY = "BUY"
    SELL = "SELL"


class DecisionResult(StrEnum):
    EXECUTED = "EXECUTED"
    NO_ORDER = "NO_ORDER"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class Severity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class Strategy(StrEnum):
    LSTM_REFERENCE = "LSTM_REFERENCE"
    LLM_AGENT = "LLM_AGENT"
    BUY_AND_HOLD = "BUY_AND_HOLD"
