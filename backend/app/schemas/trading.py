from datetime import date
from uuid import UUID

from app.schemas.common import (
    Contract,
    ExecutionMode,
    Instant,
    NonNegativeMoney,
    OrderSide,
    PositiveMoney,
    Symbol,
)


class PaperOrder(Contract):
    order_id: UUID
    decision_id: UUID
    portfolio_id: UUID
    symbol: Symbol
    side: OrderSide
    quantity_btc: PositiveMoney
    execution_price: PositiveMoney
    gross_amount: PositiveMoney
    commission: NonNegativeMoney
    slippage_cost: NonNegativeMoney | None = None
    executed_at: Instant
    candle_date: date
    mode: ExecutionMode
