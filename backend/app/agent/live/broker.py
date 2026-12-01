"""Live Paper authorization inside the original financial transaction."""

from contextvars import ContextVar
from datetime import timedelta
from typing import Literal
from uuid import UUID, uuid4

from app.agent.broker import LedgerReferenceBroker, position_signature
from app.agent.controls import provider_block
from app.agent.errors import AgentError
from app.agent.live.activation import storage_guard
from app.agent.live.database import Initializer, LiveDatabase
from app.db.agent import AgentControl
from app.risk.operational import (
    _CONSTRUCTION as _OPERATION,
)
from app.risk.operational import VerifiedOperation, _verified_scope
from app.risk.protection import detect_protection
from app.risk.types import (
    DailyRiskState,
    FinancialObservationContext,
    PositionProtection,
)
from app.trading.contracts import (
    ObservationRequest,
    SignalRequest,
    SimulationAuthorization,
)
from app.trading.service import PaperBroker

_DISPATCH = ContextVar("live_paper_dispatch", default=None)


class LiveAuthorization(SimulationAuthorization):
    kind: Literal["LIVE_PAPER_INTERNAL"] = "LIVE_PAPER_INTERNAL"
    runtime_id: UUID
    generation: int
    evidence_ids: tuple[UUID, ...]


class LiveBroker(LedgerReferenceBroker):
    authorization_model = LiveAuthorization
    initialization_label = Initializer.initialization_label
    initial_reference = Initializer.initial_reference
    ledger_kind = "Live Paper"

    def __init__(self, key, boundary, engine, clock, evidence):
        if type(boundary) is not LiveDatabase:
            raise AgentError("LIVE_DATABASE_REQUIRED")
        super().__init__(key, boundary, engine, clock)
        self.evidence = evidence

    def _reference_snapshot(self, session, p, at, cash, quantity, price, equity):
        # Historical midnight valuation reconstructed from the same ledger as
        # the reference. It does not replace or revalue the current portfolio.
        historical = p.model_copy(
            update={
                "updated_at": at,
                "cash": cash,
                "quantity_btc": quantity,
                "valuation_price": price,
                "equity": equity,
            }
        )
        self._snapshot(session, historical)

    def dispatch_verified(self, request, generation, signature, *, operation="SIGNAL"):
        token = _DISPATCH.set((generation, signature, operation))
        try:
            if operation == "SIGNAL":
                return self.signal(request)
            if operation == "PROTECT":
                return self.protect(request)
            if operation == "VALUE":
                return self.value(request)
            raise AgentError("INVALID_OPERATION")
        finally:
            _DISPATCH.reset(token)

    def _dispatch(self, session, request, protective, valuation):
        permit = _DISPATCH.get()
        if permit is None:
            raise AgentError("LIVE_PERMIT_MISSING")
        signal = isinstance(request, SignalRequest)
        identity = request.context.identity if signal else request.identity
        quote = request.context.quote if signal else request.quote
        rules = request.context.constraints if signal else request.constraints
        scope = request.context.evidence_scope if signal else request.scope
        if identity != self._boundary.identity or scope != "REAL_MARKET":
            raise AgentError("LIVE_CONTEXT_MISMATCH")
        control = session.get(AgentControl, identity.portfolio_id)
        account, _ = self._load(session, identity)
        status = self._state(session, account, identity).status
        if (
            control is None
            or control.generation != permit[0]
            or status not in (("RUNNING", "PAUSED") if valuation else ("RUNNING",))
            or control.recovery_error
            or control.policy_hash != self.operational.fingerprint
            or control.cooldown.get("review_required")
        ):
            raise AgentError("CONTROL_INVALIDATED")
        if position_signature(self, session, identity) != permit[1]:
            raise AgentError("POSITION_CHANGED")
        if reason := provider_block(control.cooldown, self.clock()):
            raise AgentError(reason)
        self.evidence.verify_request(session, request)

        def revalidate():
            storage_guard()
            now = self.clock()
            if rules is None or rules.synthetic or not rules.verified:
                raise AgentError("LIVE_RULES_REQUIRED")
            if not timedelta(0) <= now - rules.acquired_at <= timedelta(seconds=86400):
                raise AgentError("RULES_EXPIRED")
            if quote is not None:
                self.evidence.verify_quote(quote, now)
            effective = request.context.effective_at if signal else request.effective_at
            if not 0 <= (now - effective).total_seconds() <= 30:
                raise AgentError("EXECUTION_TIME_INVALID")

        revalidate()
        operation = VerifiedOperation(
            _OPERATION,
            identity,
            quote,
            rules,
            request.context if signal else None,
            revalidate,
        )
        with _verified_scope(operation):
            # Original arithmetic, savepoint, idempotence, receipts and reconciliation.
            position = self._position(session, identity)
            if signal and position is not None and quote is not None:
                observation = ObservationRequest(
                    request_id=uuid4(),
                    identity=identity,
                    quote=quote,
                    effective_at=request.context.effective_at,
                    observed_at=quote.acquired_at,
                    scope="REAL_MARKET",
                    constraints=rules,
                    position_id=position.position_id,
                )
                protection = PaperBroker._dispatch(
                    self, session, observation, True, False
                )
                if protection.get("status") == "EXECUTED":
                    self._reject_signal(session, request, "PROTECTIVE_EXIT_PRIORITY")
                    self._receipt(
                        session,
                        request,
                        identity,
                        "SIGNAL_EXIT",
                        {"status": "REJECTED", "reason": "PROTECTIVE_EXIT_PRIORITY"},
                        request.context.effective_at,
                    )
                    revalidate()
                    return protection | {"signal_outcome": "PROTECTIVE_EXIT_PRIORITY"}
            result = PaperBroker._dispatch(
                self, session, request, protective, valuation
            )
            if valuation and result.get("status") == "VALUED" and position is not None:
                _, current = self._load(session, identity)
                daily = DailyRiskState.model_validate(result["daily"])
                result["paused_detection"] = detect_protection(
                    identity=identity,
                    plan=PositionProtection.model_validate(position.protection),
                    quantity=current.quantity_btc,
                    entry_price=current.average_entry_price,
                    observed_price=quote.reference_price,
                    acquired_at=quote.acquired_at,
                    effective_at=request.effective_at,
                    agent_status="PAUSED",
                    daily_locked=daily.locked,
                    policy=self.policy,
                    position_opened_at=position.opened_at,
                    financial_context=FinancialObservationContext(
                        identity=identity,
                        portfolio=current,
                        effective_at=request.effective_at,
                        daily=daily,
                        quote=quote,
                        evidence_scope="REAL_MARKET",
                    ),
                ).model_dump(mode="json")
            revalidate()
        return result

    def _make_authorization(self, **fields):
        permit = _DISPATCH.get()
        if permit is None:
            raise AgentError("LIVE_PERMIT_MISSING")
        # Evidence has already been verified in the owning transaction. Obtain its
        # persisted IDs again from the registry, never from HTTP authorization data.
        return LiveAuthorization(
            **fields,
            runtime_id=self._boundary.runtime_id,
            generation=permit[0],
            evidence_ids=self.evidence.current_ids(),
        )
