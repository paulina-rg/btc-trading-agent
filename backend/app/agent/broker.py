"""Additive adapter: financial equations and old simulation contracts unchanged."""

from contextvars import ContextVar
from datetime import timedelta
from decimal import Decimal, localcontext

from sqlalchemy import select

from app.agent.config import load_config
from app.agent.errors import AgentError
from app.db.agent import AgentControl
from app.db.financial import BrokerDaily, BrokerReceipt
from app.db.models import CandleRow
from app.risk.config import ARITHMETIC
from app.risk.daily import start_day
from app.risk.engine import digest
from app.trading.service import PaperBroker

PERMIT = ContextVar("agent_test_permit", default=None)


def position_signature(broker, session, identity):
    _, p = broker._load(session, identity)
    position = broker._position(session, identity)
    return digest(
        dict(
            cash=str(p.cash),
            quantity=str(p.quantity_btc),
            entry=str(p.average_entry_price),
            position=None if position is None else str(position.position_id),
            protection=None if position is None else position.protection,
        )
    )


class LedgerReferenceBroker(PaperBroker):
    ledger_kind = "controlled"

    def __init__(self, key, boundary, engine, clock):
        super().__init__(key, boundary, engine)
        self.clock = clock
        self.operational = load_config()

    def _daily(self, session, identity, p, at):
        if session.get(BrokerDaily, (identity.portfolio_id, at.date())) is not None:
            return super()._daily(session, identity, p, at)
        midnight = at.replace(hour=0, minute=0, second=0, microsecond=0)
        receipts = session.scalars(
            select(BrokerReceipt)
            .where(
                BrokerReceipt.portfolio_id == identity.portfolio_id,
                BrokerReceipt.effective_at < midnight,
            )
            .order_by(
                BrokerReceipt.effective_at,
                BrokerReceipt.recorded_at,
                BrokerReceipt.request_id,
            )
        ).all()
        # A missing reference with movements exactly at midnight is ambiguous;
        # never guess ordering or replace it with the current portfolio.
        if (
            session.scalar(
                select(BrokerReceipt.request_id).where(
                    BrokerReceipt.portfolio_id == identity.portfolio_id,
                    BrokerReceipt.effective_at == midnight,
                    BrokerReceipt.side.is_not(None),
                )
            )
            is not None
        ):
            raise AgentError("MIDNIGHT_ORDERING_UNVERIFIED")
        with localcontext(ARITHMETIC):
            cash, quantity = Decimal("50000"), Decimal("0")
            for receipt in receipts:
                if receipt.side == "BUY":
                    cash -= receipt.gross + receipt.commission
                    quantity += receipt.quantity
                elif receipt.side == "SELL":
                    cash += receipt.gross - receipt.commission
                    quantity -= receipt.quantity
            if quantity:
                candle = session.scalar(
                    select(CandleRow).where(
                        CandleRow.symbol == "BTCUSDT", CandleRow.close_time == midnight
                    )
                )
                if candle is None:
                    raise AgentError("DAILY_REFERENCE_UNVERIFIED")
                equity = cash + quantity * candle.close
                source = (
                    f"{self.ledger_kind} ledger before UTC midnight"
                    " + persisted previous close"
                )
            else:
                equity = cash
                source = f"{self.ledger_kind} ledger cash before UTC midnight"
            daily = start_day(identity, equity, midnight, source, self.policy)
        self._save_daily(session, daily)
        self._reference_snapshot(
            session,
            p,
            midnight,
            cash,
            quantity,
            candle.close if quantity else None,
            equity,
        )
        return daily

    def _reference_snapshot(self, session, p, at, cash, quantity, price, equity):
        pass


class IntegratedTestBroker(LedgerReferenceBroker):
    def dispatch_controlled(
        self, request, generation, signature, *, operation="SIGNAL", duration=None
    ):
        token = PERMIT.set((generation, signature, duration))
        try:
            if operation == "SIGNAL":
                return self.signal(request)
            if operation == "PROTECT":
                return self.protect(request)
            if operation == "VALUE":
                return self.value(request)
            raise AgentError("INVALID_OPERATION")
        finally:
            PERMIT.reset(token)

    def _dispatch(self, session, request, protective, valuation):
        # All checks run under the SAME BEGIN IMMEDIATE as the financial commit.
        permit = PERMIT.get()
        if permit is None:
            raise AgentError("CONTROL_PERMIT_MISSING")
        signal = hasattr(request, "context")
        identity = request.context.identity if signal else request.identity
        control = session.get(AgentControl, identity.portfolio_id)
        account, _ = self._load(session, identity)
        state = self._state(session, account, identity)
        if (
            control is None
            or control.generation != permit[0]
            or state.status
            not in (("RUNNING", "PAUSED") if valuation else ("RUNNING",))
            or control.recovery_error
            or control.policy_hash != self.operational.fingerprint
        ):
            raise AgentError("CONTROL_INVALIDATED")
        if permit[1] != position_signature(self, session, identity):
            raise AgentError("POSITION_CHANGED")
        at = self.clock()
        quote = request.context.quote if signal else request.quote
        scope = request.context.evidence_scope if signal else request.scope
        if scope != "SYNTHETIC_DIAGNOSTIC":
            raise AgentError("TEST_PROVENANCE_REQUIRED")
        if quote is not None:
            if quote.source != "SYNTHETIC" or quote.max_age_seconds != 30:
                raise AgentError("TEST_QUOTE_REQUIRED")
            age = (at - quote.acquired_at).total_seconds()
            if not 0 <= age <= 30:
                raise AgentError("TICKER_STALE")
            if permit[2] is None or not 0 <= permit[2] <= 10:
                raise AgentError("TICKER_ACQUISITION_EXCEEDED")
        rules = request.context.constraints if signal else request.constraints
        if rules is None or not rules.synthetic or not rules.verified:
            raise AgentError("TEST_RULES_REQUIRED")
        if not timedelta(0) <= at - rules.acquired_at <= timedelta(seconds=86400):
            raise AgentError("RULES_EXPIRED")
        if rules.quantity_step != Decimal("0.000001"):
            raise AgentError("PAPER_INCREMENT_INCOMPATIBLE")
        # Revalidate quote at commit time without relaxing legacy chronology.
        effective = request.context.effective_at if signal else request.effective_at
        if effective > at or (at - effective).total_seconds() > 30:
            raise AgentError("EXECUTION_TIME_INVALID")
        result = super()._dispatch(session, request, protective, valuation)
        # Still inside the owning financial transaction: expiry rolls back writes.
        if (
            quote is not None
            and not 0 <= (self.clock() - quote.acquired_at).total_seconds() <= 30
        ):
            raise AgentError("TICKER_STALE_AT_COMMIT")
        if (
            not timedelta(0)
            <= self.clock() - rules.acquired_at
            <= timedelta(seconds=86400)
        ):
            raise AgentError("RULES_EXPIRED_AT_COMMIT")
        return result
