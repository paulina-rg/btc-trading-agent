from datetime import date
from uuid import UUID

from pydantic import model_validator

from app.schemas.common import (
    AgentStatus,
    Contract,
    Count,
    ExecutionMode,
    Instant,
    RunStatus,
    Symbol,
    Text,
)


class AgentRun(Contract):
    run_id: UUID
    session_id: UUID
    portfolio_id: UUID
    symbol: Symbol
    mode: ExecutionMode
    candle_date: date | None = None
    status: RunStatus
    started_at: Instant
    finished_at: Instant | None = None
    simulated_at: Instant | None = None
    total_ms: Count | None = None
    decision_id: UUID | None = None

    @model_validator(mode="after")
    def coherent(self):
        if self.status == RunStatus.COMPLETED:
            if self.candle_date is None or self.decision_id is None:
                raise ValueError("Completed cycle requires candle date and decision")
        if (self.status == RunStatus.IN_PROGRESS) != (self.finished_at is None):
            raise ValueError("Terminal status requires finish; in-progress forbids it")
        if self.finished_at is not None and self.finished_at < self.started_at:
            raise ValueError("Finish precedes start")
        if self.status == RunStatus.IN_PROGRESS and self.total_ms is not None:
            raise ValueError("Total latency requires a finished cycle")
        if self.mode == ExecutionMode.HISTORICAL_REPLAY and self.simulated_at is None:
            raise ValueError("Replay requires an explicit simulated clock")
        if self.mode == ExecutionMode.LIVE_PAPER and self.simulated_at is not None:
            raise ValueError("Live mode has no simulated clock")
        return self


class AgentState(Contract):
    status: AgentStatus
    mode: ExecutionMode
    portfolio_id: UUID | None = None
    session_id: UUID | None = None
    last_candle_date: date | None = None
    changed_at: Instant
    reason: Text | None = None

    @model_validator(mode="after")
    def running_context(self):
        if self.status == AgentStatus.RUNNING:
            if self.session_id is None or self.portfolio_id is None:
                raise ValueError("Running requires session and portfolio")
        return self
