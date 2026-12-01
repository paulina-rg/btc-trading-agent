"""Internal inputs, distinct from diagnostic risk plans and public API schemas."""

from typing import Literal
from uuid import UUID

from app.risk.config import Frozen
from app.risk.types import ExecutionQuote, Identity, MarketConstraints, RiskContext
from app.schemas.common import Instant
from app.schemas.market import MarketCandle


class SignalRequest(Frozen):
    request_id: UUID
    context: RiskContext
    run_id: UUID
    origin: Literal["LLM_PROPOSAL", "REFERENCE_ADAPTER"]
    execution_phase_id: UUID | None = None


class ObservationRequest(Frozen):
    request_id: UUID
    identity: Identity
    quote: ExecutionQuote
    effective_at: Instant
    observed_at: Instant
    scope: Literal["SYNTHETIC_DIAGNOSTIC", "HISTORICAL_DIAGNOSTIC", "REAL_MARKET"]
    constraints: MarketConstraints
    position_id: UUID | None = None
    candle: MarketCandle | None = None


class SimulationAuthorization(Frozen):
    request_id: UUID
    request_hash: str
    identity: Identity
    context: dict
    movement: dict
    # An audit record created and consumed inside one transaction, not a token API.
    kind: Literal["CONTROLLED_SIMULATION"] = "CONTROLLED_SIMULATION"


def canonical_request(request, operation):
    return {"operation": operation, "input": request.model_dump(mode="json")}
