"""New response envelopes; existing public financial contracts stay frozen."""

from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.agent import AgentState
from app.schemas.common import (
    Contract,
    ExecutionMode,
    Instant,
    Money,
    NonNegativeMoney,
    PositiveMoney,
    Strategy,
)
from app.schemas.decision import AgentDecision, LLMProposal
from app.schemas.market import MarketSnapshot
from app.schemas.portfolio import EquitySnapshot, Portfolio


class ControlResponse(Contract):
    status: Literal["STOPPED", "PAUSED", "RUNNING"]
    generation: int


class StatusResponse(Contract):
    state: AgentState
    generation: int
    recovery_error: str | None
    cooldown: dict
    provenance: Literal["CONTROLLED_015A", "LIVE_PAPER_015B"]
    policy_hash: str
    dependency_status: dict | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class PortfolioResponse(Contract):
    provenance: Literal["CONTROLLED_015A", "LIVE_PAPER_015B"]
    portfolio: Portfolio
    position_id: UUID | None
    protection: dict | None
    unrealized_pnl: str
    portfolio_return: str
    reconciliation: dict


class SnapshotResponse(Contract):
    provenance: Literal["SYNTHETIC_FIXTURE", "MEXC_PUBLIC"]
    snapshot: MarketSnapshot


class HistoryResponse[T](Contract):
    items: list[T]
    limit: int
    offset: int
    provenance: Literal["CONTROLLED_015A", "LIVE_PAPER_015B"]


class EventResponse(Contract):
    evidence_id: UUID
    portfolio_id: UUID
    run_id: UUID | None
    at: Instant
    code: str
    generation: int
    payload: dict


class ProposalResponse(Contract):
    provenance: Literal["CONTROLLED_EXECUTOR", "OLLAMA_LOCAL_GROUNDED"]
    diagnostic_only: Literal[True]
    proposal: LLMProposal


class FinancialExecution(Contract):
    """Confirmed ledger movement; not the historical daily PaperOrder contract."""

    execution_id: UUID
    order_id: UUID | None
    position_id: UUID | None
    session_id: UUID
    portfolio_id: UUID
    symbol: Literal["BTCUSDT"]
    mode: ExecutionMode
    strategy: Strategy
    side: Literal["BUY", "SELL"]
    origin: Literal["SIGNAL_ENTRY", "SIGNAL_EXIT", "STOP_LOSS", "TAKE_PROFIT"]
    quantity_btc: PositiveMoney
    reference_price: PositiveMoney
    execution_price: PositiveMoney
    gross_amount: PositiveMoney
    commission: NonNegativeMoney
    slippage_cost: NonNegativeMoney
    net_cash_amount: PositiveMoney
    cash_direction: Literal["DEBIT", "CREDIT"]
    realized_pnl: Money | None
    executed_at: Instant
    recorded_at: Instant
    policy_id: Literal["risk-v1"]
    policy_hash: str
    cost_scenario: Literal["OFFICIAL", "SENSITIVITY"]
    evidence_reference: str


DecisionsResponse = HistoryResponse[AgentDecision]
OrdersResponse = HistoryResponse[FinancialExecution]
EquityResponse = HistoryResponse[EquitySnapshot]
EventsResponse = HistoryResponse[EventResponse]
