from enum import StrEnum
from uuid import UUID

from pydantic import StrictBool

from app.schemas.common import Contract, Instant, Severity, Text


class EventCode(StrEnum):
    MARKET_UNAVAILABLE = "MARKET_UNAVAILABLE"
    MARKET_RATE_LIMITED = "MARKET_RATE_LIMITED"
    MARKET_STALE = "MARKET_STALE"
    LLM_UNAVAILABLE = "LLM_UNAVAILABLE"
    LLM_INVALID_JSON = "LLM_INVALID_JSON"
    AUTH_REJECTED = "AUTH_REJECTED"
    INSUFFICIENT_BALANCE = "INSUFFICIENT_BALANCE"
    DUPLICATE_CYCLE = "DUPLICATE_CYCLE"
    BACKEND_RESTARTED = "BACKEND_RESTARTED"
    AGENT_STOPPED = "AGENT_STOPPED"
    INTERNAL_FAILURE = "INTERNAL_FAILURE"


class ErrorEvent(Contract):
    event_id: UUID
    code: EventCode
    severity: Severity
    component: Text
    message: Text
    timestamp: Instant
    session_id: UUID | None = None
    run_id: UUID | None = None
    portfolio_id: UUID | None = None
    decision_id: UUID | None = None
    order_id: UUID | None = None
    retryable: StrictBool | None = None
