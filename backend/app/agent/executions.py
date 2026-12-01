"""Read-only projection of canonical, committed broker movements."""

from decimal import localcontext

from sqlalchemy import and_, or_, select

from app.agent.api_contracts import FinancialExecution
from app.agent.errors import AgentError
from app.db.financial import BrokerPosition, BrokerReceipt
from app.db.session import transaction
from app.risk.config import ARITHMETIC


def execution_history(broker, identity, *, limit, offset):
    with localcontext(ARITHMETIC), transaction(broker.engine) as session:
        if not broker._reconcile(session, identity)["ok"]:
            raise AgentError("RECONCILIATION_FAILED")
        records = session.execute(
            select(BrokerReceipt, BrokerPosition.position_id)
            .outerjoin(
                BrokerPosition,
                and_(
                    BrokerPosition.portfolio_id == BrokerReceipt.portfolio_id,
                    or_(
                        BrokerPosition.opening_id == BrokerReceipt.request_id,
                        BrokerPosition.closing_id == BrokerReceipt.request_id,
                    ),
                ),
            )
            .where(
                BrokerReceipt.portfolio_id == identity.portfolio_id,
                BrokerReceipt.side.in_(("BUY", "SELL")),
                BrokerReceipt.result["status"].as_string() == "EXECUTED",
            )
            .order_by(
                BrokerReceipt.effective_at,
                BrokerReceipt.recorded_at,
                BrokerReceipt.request_id,
            )
            .offset(offset)
            .limit(limit)
        ).all()
        items = []
        for receipt, position_id in records:
            authorization = receipt.authorization
            if authorization is None or authorization[
                "identity"
            ] != identity.model_dump(mode="json"):
                raise AgentError("EXECUTION_IDENTITY_MISMATCH")
            move = authorization["movement"]
            items.append(
                FinancialExecution(
                    execution_id=receipt.request_id,
                    order_id=receipt.order_id,
                    position_id=position_id,
                    session_id=identity.session_id,
                    portfolio_id=identity.portfolio_id,
                    symbol="BTCUSDT",
                    mode=identity.mode,
                    strategy=identity.strategy,
                    side=receipt.side,
                    origin=receipt.origin,
                    quantity_btc=receipt.quantity,
                    reference_price=move["reference"],
                    execution_price=receipt.price,
                    gross_amount=receipt.gross,
                    commission=receipt.commission,
                    slippage_cost=receipt.slippage,
                    net_cash_amount=move["flow"],
                    cash_direction="DEBIT" if receipt.side == "BUY" else "CREDIT",
                    realized_pnl=None
                    if receipt.side == "BUY"
                    else receipt.realized_pnl,
                    executed_at=receipt.effective_at,
                    recorded_at=receipt.recorded_at,
                    policy_id=identity.policy_id,
                    policy_hash=identity.policy_hash,
                    cost_scenario=identity.scenario,
                    evidence_reference=receipt.request_hash,
                ).model_dump(mode="json")
            )
        return items
