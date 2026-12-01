"""Exact ledger reconstruction; reports corruption without repairing it."""

from decimal import Decimal
from uuid import UUID

from sqlalchemy import select

from app.db.financial import (
    BrokerClock,
    BrokerDaily,
    BrokerPosition,
    BrokerReceipt,
    BrokerSignalPhase,
)
from app.db.models import DecisionRow, OrderRow, RunRow, SnapshotRow
from app.risk.daily import validate_daily
from app.risk.engine import digest
from app.risk.protection import validate_protection
from app.risk.types import DailyRiskState, ExecutionQuote, PositionProtection
from app.schemas.market import MarketCandle
from app.trading.accounting import movement
from app.trading.contracts import SignalRequest, SimulationAuthorization

D = Decimal


def reconcile_history(broker, session, identity):
    _, p = broker._load(session, identity)
    errors = []
    cash, quantity, pnl = D(50000), D(0), D(0)
    active = None
    receipts = list(
        session.scalars(
            select(BrokerReceipt)
            .where(BrokerReceipt.portfolio_id == identity.portfolio_id)
            .order_by(
                BrokerReceipt.effective_at,
                BrokerReceipt.recorded_at,
                BrokerReceipt.request_id,
            )
        )
    )
    for receipt in receipts:
        if receipt.request_hash != digest(receipt.request):
            errors.append("REQUEST_HASH_MISMATCH")
        if receipt.side is None:
            if receipt.result.get("status") == "EXECUTED":
                errors.append("EXECUTION_WITHOUT_MOVEMENT")
            if receipt.result.get("status") == "NO_ORDER":
                try:
                    decision = session.get(
                        DecisionRow, UUID(receipt.result["decision_id"])
                    )
                    request = SignalRequest.model_validate(receipt.request["input"])
                    run = (
                        None
                        if decision is None
                        else session.get(RunRow, decision.run_id)
                    )
                    if (
                        decision is None
                        or run is None
                        or decision.result.value != "NO_ORDER"
                        or decision.action != request.context.proposal.action
                        or decision.portfolio_id != identity.portfolio_id
                        or decision.run_id != request.run_id
                        or run.status.value != "COMPLETED"
                        or decision.risk != receipt.result.get("risk")
                        or decision.risk.get("result") != "NOT_APPLICABLE"
                        or decision.risk.get("authorized_quantity") is not None
                        or receipt.order_id is not None
                        or receipt.authorization is not None
                        or any(
                            getattr(receipt, f) != 0
                            for f in (
                                "quantity",
                                "price",
                                "gross",
                                "commission",
                                "slippage",
                                "realized_pnl",
                            )
                        )
                    ):
                        errors.append("NO_ORDER_DECISION_MISMATCH")
                except (ValueError, KeyError, AttributeError):
                    errors.append("INVALID_NO_ORDER_RECEIPT")
            continue
        auth = receipt.authorization
        if auth is None or auth.get("identity") != identity.model_dump(mode="json"):
            errors.append("AUTHORIZATION_CONTEXT_MISMATCH")
            continue
        try:
            authorization = SimulationAuthorization.model_validate(auth)
            if authorization.request_id != receipt.request_id:
                errors.append("AUTHORIZATION_ID_MISMATCH")
        except ValueError:
            errors.append("INVALID_AUTHORIZATION")
            continue
        m = movement(
            receipt.side,
            receipt.quantity,
            D(auth["movement"]["reference"]),
            identity.scenario,
            broker.policy,
        )
        if any(
            getattr(receipt, key) != m[key]
            for key in ("price", "gross", "commission", "slippage")
        ):
            errors.append("MOVEMENT_MISMATCH")
        if (
            receipt.result.get("status") != "EXECUTED"
            or auth.get("request_hash") != receipt.request_hash
        ):
            errors.append("RECEIPT_MISMATCH")
        for evidence in (auth["movement"], receipt.result.get("movement", {})):
            if set(evidence) != set(m) or any(
                (D(evidence[k]) != v if isinstance(v, D) else evidence[k] != v)
                for k, v in m.items()
            ):
                errors.append("MOVEMENT_EVIDENCE_MISMATCH")
        if receipt.order_id is not None:
            order = session.get(OrderRow, receipt.order_id)
            decision = (
                None if order is None else session.get(DecisionRow, order.decision_id)
            )
            run = None if decision is None else session.get(RunRow, decision.run_id)
            if (
                order is None
                or decision is None
                or run is None
                or order.portfolio_id != identity.portfolio_id
                or order.quantity_btc != receipt.quantity
                or order.execution_price != receipt.price
                or order.gross_amount != receipt.gross
                or order.commission != receipt.commission
                or order.side.value != receipt.side
                or decision.result.value != "EXECUTED"
                or run.status.value != "COMPLETED"
                or run.session_id != identity.session_id
            ):
                errors.append("DAILY_ORDER_LINK_MISMATCH")
        elif receipt.origin not in ("STOP_LOSS", "TAKE_PROFIT"):
            errors.append("MISSING_DAILY_ORDER")
        if receipt.side == "BUY":
            if quantity != 0:
                errors.append("MULTIPLE_OPENINGS")
            cash -= m["flow"]
            quantity += receipt.quantity
            active = receipt
        else:
            if quantity != receipt.quantity or active is None:
                errors.append("INVALID_CLOSING")
            else:
                cost = active.gross + active.commission
                if receipt.realized_pnl != m["flow"] - cost:
                    errors.append("PNL_MISMATCH")
            cash += m["flow"]
            quantity -= receipt.quantity
            pnl += receipt.realized_pnl
            active = None
    if p.cash != cash or p.quantity_btc != quantity or p.initial_capital != D(50000):
        errors.append("BALANCE_MISMATCH")
    if p.equity != cash + quantity * (p.valuation_price or D(0)):
        errors.append("EQUITY_MISMATCH")
    positions = list(
        session.scalars(
            select(BrokerPosition).where(
                BrokerPosition.portfolio_id == identity.portfolio_id
            )
        )
    )
    opened = [pos for pos in positions if pos.closing_id is None]
    if len(opened) != (1 if quantity > 0 else 0):
        errors.append("PROTECTION_POSITION_MISMATCH")
    for pos in positions:
        opening = session.get(BrokerReceipt, pos.opening_id)
        try:
            protection = PositionProtection.model_validate(pos.protection)
            error = validate_protection(
                protection,
                identity,
                opening.quantity,
                opening.price,
                p.updated_at,
                broker.policy,
            )
            if (
                error
                or opening.side != "BUY"
                or opening.portfolio_id != identity.portfolio_id
                or pos.entry_total_cost != opening.gross + opening.commission
                or pos.opened_at != opening.effective_at
                or protection.effective_at != pos.opened_at
            ):
                errors.append("PROTECTION_MISMATCH")
            if pos.closing_id is None and (
                protection.quantity != p.quantity_btc
                or protection.entry_price != p.average_entry_price
            ):
                errors.append("OPEN_POSITION_MISMATCH")
            if pos.closing_id is not None:
                closing = session.get(BrokerReceipt, pos.closing_id)
                if (
                    closing is None
                    or closing.side != "SELL"
                    or closing.quantity != opening.quantity
                    or closing.portfolio_id != identity.portfolio_id
                ):
                    errors.append("POSITION_CLOSE_MISMATCH")
        except (ValueError, AttributeError):
            errors.append("INVALID_PROTECTION")
    buys = sum(1 for r in receipts if r.side == "BUY")
    sells = sum(1 for r in receipts if r.side == "SELL")
    if (
        len(positions) != buys
        or sum(pos.closing_id is not None for pos in positions) != sells
    ):
        errors.append("POSITION_HISTORY_MISMATCH")
    referenced_orders = {r.order_id for r in receipts if r.order_id is not None}
    all_orders = set(
        session.scalars(
            select(OrderRow.order_id).where(
                OrderRow.portfolio_id == identity.portfolio_id
            )
        )
    )
    if referenced_orders != all_orders:
        errors.append("UNTRACKED_DAILY_ORDER")
    snapshots = list(
        session.scalars(
            select(SnapshotRow).where(SnapshotRow.portfolio_id == identity.portfolio_id)
        )
    )
    if not snapshots:
        errors.append("MISSING_SNAPSHOT")
    for snapshot in snapshots:
        expected_cash, expected_quantity = D(50000), D(0)
        for receipt in receipts:
            if (
                receipt.side is None
                or receipt.effective_at > snapshot.valued_at
                or receipt.recorded_at > snapshot.recorded_at
            ):
                continue
            if receipt.side == "BUY":
                expected_cash -= receipt.gross + receipt.commission
                expected_quantity += receipt.quantity
            else:
                expected_cash += receipt.gross - receipt.commission
                expected_quantity -= receipt.quantity
        if (snapshot.cash, snapshot.quantity_btc) != (expected_cash, expected_quantity):
            errors.append("SNAPSHOT_LEDGER_MISMATCH")
        if snapshot.equity != snapshot.cash + snapshot.quantity_btc * (
            snapshot.valuation_price or D(0)
        ):
            errors.append("SNAPSHOT_EQUITY_MISMATCH")
    current = [
        s
        for s in snapshots
        if (s.cash, s.quantity_btc, s.valuation_price, s.equity, s.valued_at)
        == (p.cash, p.quantity_btc, p.valuation_price, p.equity, p.updated_at)
    ]
    if not current:
        errors.append("CURRENT_SNAPSHOT_MISSING")
    for row in session.scalars(
        select(BrokerDaily).where(BrokerDaily.portfolio_id == identity.portfolio_id)
    ):
        try:
            daily = validate_daily(
                DailyRiskState.model_validate(row.evidence), broker.policy
            )
            if daily.identity != identity or daily.utc_day != row.utc_day:
                errors.append("DAILY_CONTEXT_MISMATCH")
            if not any(
                s.valued_at == daily.observed_at and s.equity == daily.observed_equity
                for s in snapshots
            ):
                errors.append("DAILY_OBSERVATION_MISSING")
        except ValueError:
            errors.append("INVALID_DAILY_STATE")
    clock = session.get(BrokerClock, identity.portfolio_id)
    if clock is None or clock.effective_at < p.updated_at or clock.revision < 0:
        errors.append("INVALID_TEMPORAL_STATE")
    else:
        latest = clock.evidence.get("request_id")
        if clock.evidence.get("kind") not in ("INITIAL", "CONTROL", "LEGACY"):
            related = next((r for r in receipts if str(r.request_id) == latest), None)
            if (
                related is None
                or related.result.get("temporal", {}).get("revision") != clock.revision
            ):
                errors.append("TEMPORAL_RECEIPT_MISMATCH")
            elif clock.evidence.get("kind") != {
                "SIGNAL": "SIGNAL",
                "PROTECT": "PROTECTION",
                "VALUE": "VALUATION",
            }.get(related.request.get("operation")):
                errors.append("TEMPORAL_PHASE_MISMATCH")
            elif clock.evidence.get("quote") != (
                related.request["input"]
                .get("context", related.request["input"])
                .get("quote")
            ):
                errors.append("TEMPORAL_QUOTE_MISMATCH")
        interval_ends = []
        for receipt in receipts:
            temporal = receipt.result.get("temporal")
            if temporal is None:
                continue
            if (
                temporal.get("revision", -1) > clock.revision
                or receipt.effective_at > clock.effective_at
            ):
                errors.append("TEMPORAL_CLOCK_REVERSED")
            if temporal.get("interval_consumed"):
                try:
                    candle = MarketCandle.model_validate(
                        receipt.request["input"]["candle"]
                    )
                    interval_ends.append(candle.close_time)
                    if candle.close_time != receipt.effective_at:
                        errors.append("INVALID_INTERVAL_RECEIPT")
                except (ValueError, KeyError):
                    errors.append("INVALID_INTERVAL_RECEIPT")
        if clock.processed_interval_end != (
            max(interval_ends) if interval_ends else None
        ):
            errors.append("INTERVAL_CURSOR_MISMATCH")
    no_order_ids = {
        r.result.get("decision_id")
        for r in receipts
        if r.result.get("status") == "NO_ORDER"
    }
    persisted_no_orders = {
        str(d)
        for d in session.scalars(
            select(DecisionRow.decision_id).where(
                DecisionRow.portfolio_id == identity.portfolio_id,
                DecisionRow.result == "NO_ORDER",
            )
        )
    }
    if no_order_ids != persisted_no_orders:
        errors.append("UNTRACKED_NO_ORDER_DECISION")
    for phase in session.scalars(
        select(BrokerSignalPhase).where(
            BrokerSignalPhase.portfolio_id == identity.portfolio_id
        )
    ):
        try:
            phase_request = SignalRequest.model_validate(phase.decision_request)
            if phase.quote is not None:
                quote = ExecutionQuote.model_validate(phase.quote)
                ctx = phase_request.context
                broker._quote(quote, ctx.effective_at, identity, ctx.evidence_scope)
                if quote.acquired_at < ctx.decision_at:
                    errors.append("INVALID_SIGNAL_PHASE_QUOTE")
            if (
                phase_request.request_id != phase.request_id
                or phase_request.context.identity != identity
                or phase_request.context.quote is not None
                or len(phase.state_hash) != 64
                or (phase.quote is None) != (phase.bound_at is None)
                or (phase.bound_at is not None and phase.bound_at < phase.recorded_at)
            ):
                errors.append("INVALID_SIGNAL_PHASE")
        except (ValueError, TypeError):
            errors.append("INVALID_SIGNAL_PHASE")
    return dict(
        ok=not errors,
        errors=sorted(set(errors)),
        cash=str(cash),
        quantity_btc=str(quantity),
        realized_pnl=str(pnl),
    )
