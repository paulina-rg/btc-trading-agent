"""Transactional controlled broker; no HTTP, scheduler, inference or real orders."""

from datetime import UTC, datetime, time
from decimal import Decimal, localcontext
from uuid import uuid4

from sqlalchemy import select

from app.db.finalization import finalize_in_session
from app.db.financial import (
    _BROKER_WRITE,
    BrokerAccount,
    BrokerClock,
    BrokerDaily,
    BrokerPosition,
    BrokerReceipt,
)
from app.db.models import PortfolioRow, SnapshotRow, StateRow
from app.db.repositories import (
    ContextRepository,
    MarketRepository,
    RunRepository,
    SessionRecord,
)
from app.db.session import transaction
from app.risk.config import ARITHMETIC, load_policy
from app.risk.daily import observe_day, start_day, validate_daily
from app.risk.engine import assess, digest
from app.risk.observation import quote_evidence_error
from app.risk.protection import detect_protection
from app.risk.types import (
    DailyRiskState,
    FinancialObservationContext,
    Identity,
    PositionProtection,
    RiskContext,
)
from app.schemas.agent import AgentState
from app.schemas.decision import AgentDecision, RiskValidation
from app.schemas.portfolio import Portfolio
from app.schemas.trading import PaperOrder
from app.trading.accounting import movement, stringify
from app.trading.boundary import _CONSTRUCTION
from app.trading.contracts import (
    ObservationRequest,
    SignalRequest,
    SimulationAuthorization,
    canonical_request,
)
from app.trading.errors import SimulationError
from app.trading.signals import reference_action
from app.trading.temporal import (
    advance,
    bind_execution,
    clock_for,
    stage_decision,
    validate_interval,
    validate_signal_phase,
)

D = Decimal


class PaperBroker:
    authorization_model = SimulationAuthorization
    initialization_label = "controlled simulation"
    initial_reference = "initial capital; new empty controlled portfolio"

    def __init__(self, key, boundary, engine):
        if key is not _CONSTRUCTION or not boundary._active:
            raise SimulationError("UNAUTHORIZED_DATABASE")
        self._boundary, self.engine = boundary, engine
        self.policy = load_policy()

    def close(self):
        self.engine.dispose()

    def _active(self):
        if not self._boundary._active:
            raise SimulationError("CLOSED_SIMULATION")

    def initialize(self, identity, at):
        self._active()
        identity = Identity.model_validate(identity.model_dump())
        state = AgentState(
            status="STOPPED",
            mode=identity.mode,
            session_id=identity.session_id,
            portfolio_id=identity.portfolio_id,
            changed_at=at,
        )
        at = state.changed_at
        if (
            identity.policy_hash != self.policy.fingerprint
            or identity.strategy == "BUY_AND_HOLD"
        ):
            raise SimulationError("INVALID_CONTEXT")
        with transaction(self.engine) as session:
            session.info["broker_write"] = _BROKER_WRITE
            repo = ContextRepository(session)
            if session.get(PortfolioRow, identity.portfolio_id):
                raise SimulationError("ALREADY_INITIALIZED")
            existing = repo.get_session(identity.session_id)
            if existing is None:
                repo.create_session(
                    SessionRecord(
                        identity.session_id,
                        identity.mode,
                        datetime.now(UTC),
                        self.initialization_label,
                    )
                )
            if identity.mode == "LIVE_PAPER" and session.get(StateRow, "live"):
                raise SimulationError("LIVE_CONTEXT_ALREADY_BOUND")
            p = Portfolio(
                portfolio_id=identity.portfolio_id,
                mode=identity.mode,
                strategy=identity.strategy,
                base_currency="BTC",
                quote_currency="USDT",
                initial_capital="50000",
                cash="50000",
                quantity_btc="0",
                equity="50000",
                updated_at=at,
            )
            repo.save_portfolio(p, identity.session_id)
            session.add(
                BrokerAccount(
                    portfolio_id=identity.portfolio_id,
                    identity=identity.model_dump(mode="json"),
                    replay_status="STOPPED"
                    if identity.mode == "HISTORICAL_REPLAY"
                    else None,
                    changed_at=at,
                    blocked_reason=None,
                )
            )
            session.flush()
            session.add(
                BrokerClock(
                    portfolio_id=identity.portfolio_id,
                    effective_at=at,
                    processed_interval_end=None,
                    revision=0,
                    evidence=dict(kind="INITIAL"),
                )
            )
            if identity.mode == "LIVE_PAPER":
                repo.save_state(state)
            daily = start_day(
                identity,
                "50000",
                at.replace(hour=0, minute=0, second=0, microsecond=0),
                self.initial_reference,
                self.policy,
            )
            daily = observe_day(daily, p.equity, at, self.policy)
            self._save_daily(session, daily)
            self._snapshot(session, p)
        return p

    def set_status(self, identity, status, at):
        self._active()
        with transaction(self.engine) as session:
            session.info["broker_write"] = _BROKER_WRITE
            account, p = self._load(session, identity)
            state = AgentState(
                status=status,
                mode=identity.mode,
                portfolio_id=identity.portfolio_id,
                session_id=identity.session_id,
                changed_at=at,
            )
            if state.changed_at < max(account.changed_at, p.updated_at):
                raise SimulationError("CLOCK_REVERSED")
            if identity.mode == "LIVE_PAPER":
                ContextRepository(session).save_state(state)
            else:
                account.replay_status = state.status
            account.changed_at = state.changed_at
            clock = clock_for(session, identity)
            advance(clock, state.changed_at, "CONTROL", uuid4())

    def stage_decision(self, request):
        """Record decision inputs WITHOUT execution quote; no financial effects."""
        self._active()
        request = SignalRequest.model_validate(request.model_dump())
        with transaction(self.engine) as session:
            session.info["broker_write"] = _BROKER_WRITE
            phase_id = stage_decision(self, session, request)
        return phase_id

    def bind_execution(self, phase_id, quote):
        """Ingest a controlled quote only after the decision phase committed."""
        self._active()
        with transaction(self.engine) as session:
            session.info["broker_write"] = _BROKER_WRITE
            request = bind_execution(self, session, phase_id, quote)
        return request

    def _load(self, session, identity):
        identity = Identity.model_validate(identity.model_dump())
        account = session.get(BrokerAccount, identity.portfolio_id)
        if account is None or Identity.model_validate(account.identity) != identity:
            raise SimulationError("CONTEXT_MISMATCH")
        if identity.policy_hash != self.policy.fingerprint:
            raise SimulationError("POLICY_MISMATCH")
        p = ContextRepository(session).get_portfolio(identity.portfolio_id)
        if p is None:
            raise SimulationError("PORTFOLIO_MISSING")
        return account, p

    def _state(self, session, account, identity):
        if identity.mode == "LIVE_PAPER":
            state = ContextRepository(session).get_state()
            if state is None or (state.portfolio_id, state.session_id) != (
                identity.portfolio_id,
                identity.session_id,
            ):
                raise SimulationError("STATE_CONTEXT_MISMATCH")
            return state
        return AgentState(
            status=account.replay_status,
            mode=identity.mode,
            portfolio_id=identity.portfolio_id,
            session_id=identity.session_id,
            changed_at=account.changed_at,
        )

    def _position(self, session, identity):
        return session.scalar(
            select(BrokerPosition).where(
                BrokerPosition.portfolio_id == identity.portfolio_id,
                BrokerPosition.closing_id.is_(None),
            )
        )

    def _daily(self, session, identity, p, at):
        row = session.get(BrokerDaily, (identity.portfolio_id, at.date()))
        if row is not None:
            daily = validate_daily(
                DailyRiskState.model_validate(row.evidence), self.policy
            )
            if daily.identity != identity:
                raise SimulationError("DAILY_CONTEXT_MISMATCH")
            return daily
        # Flat cash is demonstrably constant across midnight, with serialized ledger.
        if p.quantity_btc == 0 and p.updated_at < at.replace(
            hour=0, minute=0, second=0, microsecond=0
        ):
            daily = start_day(
                identity,
                p.cash,
                at.replace(hour=0, minute=0, second=0, microsecond=0),
                "persisted flat cash across UTC midnight",
                self.policy,
            )
            self._save_daily(session, daily)
            return daily
        raise SimulationError("DAILY_REFERENCE_UNVERIFIED")

    def _save_daily(self, session, daily):
        row = session.get(BrokerDaily, (daily.identity.portfolio_id, daily.utc_day))
        if row is None:
            session.add(
                BrokerDaily(
                    portfolio_id=daily.identity.portfolio_id,
                    utc_day=daily.utc_day,
                    evidence=daily.model_dump(mode="json"),
                )
            )
        else:
            old = DailyRiskState.model_validate(row.evidence)
            if (
                old.identity,
                old.reference_equity,
                old.reference_at,
                old.reference_evidence,
            ) != (
                daily.identity,
                daily.reference_equity,
                daily.reference_at,
                daily.reference_evidence,
            ):
                raise SimulationError("DAILY_REFERENCE_CONFLICT")
            if old.locked and not daily.locked:
                raise SimulationError("DAILY_UNLOCK_FORBIDDEN")
            row.evidence = daily.model_dump(mode="json")
        session.flush()

    def _snapshot(self, session, p):
        session.add(
            SnapshotRow(
                equity_snapshot_id=uuid4(),
                portfolio_id=p.portfolio_id,
                mode=p.mode,
                valued_at=p.updated_at,
                cash=p.cash,
                quantity_btc=p.quantity_btc,
                valuation_price=p.valuation_price,
                equity=p.equity,
                recorded_at=datetime.now(UTC),
            )
        )
        session.flush()

    def _write_portfolio(self, session, p, identity):
        session.info["broker_write"] = _BROKER_WRITE
        try:
            ContextRepository(session).save_portfolio(p, identity.session_id)
        finally:
            session.info["broker_write"] = _BROKER_WRITE

    def _quote(self, quote, at, identity, scope):
        error = quote_evidence_error(quote, at, identity.mode, scope)
        if error:
            raise SimulationError(error)

    def _value(self, p, quote, at):
        if quote.acquired_at < p.updated_at or at < p.updated_at:
            raise SimulationError("CLOCK_REVERSED")
        return Portfolio.model_validate(
            p.model_dump()
            | dict(
                valuation_price=quote.reference_price,
                equity=p.cash + p.quantity_btc * quote.reference_price,
                updated_at=quote.acquired_at,
            )
        )

    def _rules(self, rules, quantity, gross, at, scope):
        if (
            not rules.verified
            or not rules.spot_allowed
            or rules.acquired_at > at
            or (rules.synthetic and scope != "SYNTHETIC_DIAGNOSTIC")
        ):
            raise SimulationError("MARKET_RULES_UNVERIFIED")
        if (
            quantity <= 0
            or quantity % rules.quantity_step != 0
            or quantity.as_tuple().exponent < -rules.quantity_precision
        ):
            raise SimulationError("INVALID_QUANTITY")
        if quantity < rules.min_quantity or gross < rules.min_notional:
            raise SimulationError("MINIMUM_ORDER_NOT_MET")
        if (rules.max_quantity is not None and quantity > rules.max_quantity) or (
            rules.max_notional is not None and gross > rules.max_notional
        ):
            raise SimulationError("MARKET_MAXIMUM_EXCEEDED")

    def _receipt(
        self,
        session,
        request,
        identity,
        origin,
        result,
        at,
        auth=None,
        move=None,
        order_id=None,
        pnl=D(0),
    ):
        operation = (
            "SIGNAL"
            if isinstance(request, SignalRequest)
            else ("VALUE" if origin == "VALUATION" else "PROTECT")
        )
        raw = canonical_request(request, operation)
        clock = clock_for(session, identity)
        if clock.evidence.get("request_id") == str(request.request_id):
            result["temporal"] = dict(
                revision=clock.revision,
                effective_at=clock.effective_at.isoformat(),
                interval_consumed=clock.evidence.get("candle") is not None,
            )
        move = move or dict(
            side=None,
            quantity=D(0),
            price=D(0),
            gross=D(0),
            commission=D(0),
            slippage=D(0),
        )
        session.add(
            BrokerReceipt(
                request_id=request.request_id,
                portfolio_id=identity.portfolio_id,
                request_hash=digest(raw),
                request=raw,
                result=result,
                authorization=auth,
                origin=origin,
                order_id=order_id,
                effective_at=at,
                recorded_at=datetime.now(UTC),
                realized_pnl=pnl,
                **{
                    key: move[key]
                    for key in (
                        "side",
                        "quantity",
                        "price",
                        "gross",
                        "commission",
                        "slippage",
                    )
                },
            )
        )
        session.flush()
        return result

    def _repeat(self, session, request, operation):
        previous = session.get(BrokerReceipt, request.request_id)
        if previous is None:
            return None
        if previous.request_hash != digest(canonical_request(request, operation)):
            raise SimulationError("IDEMPOTENCY_CONFLICT")
        return previous.result

    def signal(self, request):
        self._active()
        request = SignalRequest.model_validate(request.model_dump())
        with localcontext(ARITHMETIC), transaction(self.engine) as session:
            session.info["broker_write"] = _BROKER_WRITE
            result = self._dispatch(session, request, protective=False, valuation=False)
        return result  # transaction has committed before success is visible

    def protect(self, request):
        return self._observation(request, protective=True)

    def value(self, request):
        return self._observation(request, protective=False)

    def _observation(self, request, protective):
        self._active()
        request = ObservationRequest.model_validate(request.model_dump())
        with localcontext(ARITHMETIC), transaction(self.engine) as session:
            session.info["broker_write"] = _BROKER_WRITE
            result = self._dispatch(
                session, request, protective=protective, valuation=not protective
            )
        return result

    def _dispatch(self, session, request, protective, valuation):
        session.info["broker_write"] = _BROKER_WRITE
        operation = (
            "SIGNAL"
            if isinstance(request, SignalRequest)
            else ("VALUE" if valuation else "PROTECT")
        )
        prior = self._repeat(session, request, operation)
        if prior is not None:
            return prior
        signal = isinstance(request, SignalRequest)
        identity = request.context.identity if signal else request.identity
        at = request.context.effective_at if signal else request.effective_at
        origin = (
            (
                "SIGNAL_ENTRY"
                if request.context.proposal.action == "BUY"
                else "SIGNAL_EXIT"
            )
            if signal
            else ("VALUATION" if valuation else "PROTECTION")
        )
        account, original = self._load(session, identity)
        # Savepoint is required even if an outer caller catches a write failure.
        with session.begin_nested():
            report = self._reconcile(session, identity)
            if not report["ok"]:
                account.blocked_reason = "RECONCILIATION_FAILED"
            try:
                if account.blocked_reason:
                    raise SimulationError(account.blocked_reason)
                quote = request.context.quote if signal else request.quote
                scope = request.context.evidence_scope if signal else request.scope
                cash_hold = (
                    signal
                    and request.context.proposal.action == "HOLD_CASH"
                    and original.quantity_btc == 0
                )
                clock = clock_for(session, identity)
                if at < clock.effective_at:
                    raise SimulationError("CLOCK_REVERSED")
                state = self._state(session, account, identity)
                causal_phase = None
                causal_error = None
                if quote is None and not cash_hold:
                    raise SimulationError("EXECUTION_QUOTE_MISSING")
                if quote is not None:
                    self._quote(quote, at, identity, scope)
                if signal and request.context.proposal.action in ("BUY", "SELL"):
                    # An independently valid valuation can survive causal rejection.
                    try:
                        causal_phase = validate_signal_phase(self, session, request)
                    except SimulationError as error:
                        causal_error = str(error)
                if not signal:
                    if (
                        request.observed_at > quote.acquired_at
                        or request.observed_at > at
                    ):
                        raise SimulationError("FUTURE_OBSERVATION")
                    if (
                        at - request.observed_at
                    ).total_seconds() > quote.max_age_seconds:
                        raise SimulationError("STALE_OBSERVATION")
                    if protective:
                        opened = self._position(session, identity)
                        if opened is None or request.position_id != opened.position_id:
                            raise SimulationError("POSITION_CONTEXT_MISMATCH")
                        if (
                            request.candle is None
                            and request.observed_at <= opened.opened_at
                        ):
                            raise SimulationError("OBSERVATION_NOT_AFTER_OPEN")
                        if request.candle is not None and (
                            request.candle.open_time <= opened.opened_at
                            or request.candle.close_time > at
                            or quote.acquired_at < request.candle.close_time
                        ):
                            raise SimulationError("INCOMPLETE_POSITION_INTERVAL")
                        if request.candle is not None:
                            validate_interval(request, clock, state)
                p = (
                    Portfolio.model_validate(
                        original.model_dump() | dict(updated_at=at)
                    )
                    if quote is None
                    else self._value(original, quote, at)
                )
                position = self._position(session, identity)
                if (
                    session.get(BrokerDaily, (identity.portfolio_id, at.date())) is None
                    and original.quantity_btc > 0
                    and at.time() == time()
                    and quote is not None
                    and quote.acquired_at == at
                ):
                    daily = start_day(
                        identity,
                        p.equity,
                        at,
                        "controlled fresh observation exactly at UTC midnight",
                        self.policy,
                    )
                    self._save_daily(session, daily)
                else:
                    daily = self._daily(session, identity, original, at)
                daily = observe_day(
                    daily,
                    p.equity,
                    at if quote is None else quote.acquired_at,
                    self.policy,
                )
                # Valid observations survive an ordinary risk rejection.
                self._write_portfolio(session, p, identity)
                self._save_daily(session, daily)
                self._snapshot(session, p)
                advance(
                    clock,
                    at,
                    "SIGNAL"
                    if signal
                    else ("VALUATION" if valuation else "PROTECTION"),
                    request.request_id,
                    quote=quote,
                    candle=request.candle if protective else None,
                )
                session.flush()
                if valuation:
                    return self._receipt(
                        session,
                        request,
                        identity,
                        origin,
                        dict(
                            status="VALUED",
                            equity=str(p.equity),
                            daily=daily.model_dump(mode="json"),
                            excessive_exposure=p.quantity_btc * quote.reference_price
                            > p.equity * self.policy.exposure_limit,
                        ),
                        at,
                    )
                if state.changed_at > at:
                    raise SimulationError("FUTURE_STATE")
                plan = None
                detection = None
                if signal:
                    ctx = RiskContext.model_validate(
                        request.context.model_dump()
                        | dict(
                            portfolio=p.model_dump(),
                            state=state.model_dump(),
                            daily=daily.model_dump(),
                            protection=None
                            if position is None
                            else position.protection,
                        )
                    )
                    if (request.origin == "REFERENCE_ADAPTER") != (
                        identity.strategy == "LSTM_REFERENCE"
                    ):
                        raise SimulationError("SIGNAL_ORIGIN_MISMATCH")
                    if (
                        request.origin == "REFERENCE_ADAPTER"
                        and ctx.proposal.action
                        != reference_action(ctx.prediction, ctx.snapshot, p)
                    ):
                        raise SimulationError("REFERENCE_ACTION_MISMATCH")
                    if causal_error:
                        raise SimulationError(causal_error)
                    assessment = assess(ctx, self.policy)
                    if (
                        assessment.validation.result == "NOT_APPLICABLE"
                        and ctx.proposal.action in ("HOLD_CASH", "HOLD_POSITION")
                    ):
                        return self._no_order(
                            session, request, ctx, assessment, p, origin
                        )
                    if assessment.plan is None:
                        raise SimulationError(
                            assessment.validation.rejection_codes[0]
                            if assessment.validation.rejection_codes
                            else "NO_TRADE_PLAN"
                        )
                    plan = assessment.plan
                    side, quantity, reference = (
                        plan.action.value,
                        plan.quantity,
                        plan.reference_price,
                    )
                    rules = ctx.constraints
                else:
                    if position is None or request.position_id != position.position_id:
                        raise SimulationError("POSITION_CONTEXT_MISMATCH")
                    protection = PositionProtection.model_validate(position.protection)
                    detection = detect_protection(
                        identity=identity,
                        plan=protection,
                        quantity=p.quantity_btc,
                        entry_price=p.average_entry_price,
                        observed_price=quote.reference_price,
                        acquired_at=quote.acquired_at,
                        effective_at=at,
                        agent_status=state.status,
                        daily_locked=daily.locked,
                        policy=self.policy,
                        candle=request.candle,
                        position_opened_at=position.opened_at,
                        financial_context=FinancialObservationContext(
                            identity=identity,
                            portfolio=p,
                            effective_at=at,
                            daily=daily,
                            quote=quote,
                            evidence_scope=scope,
                        ),
                    )
                    if (
                        request.observed_at > quote.acquired_at
                        or request.observed_at > at
                    ):
                        raise SimulationError("FUTURE_OBSERVATION")
                    if (
                        at - request.observed_at
                    ).total_seconds() > quote.max_age_seconds:
                        raise SimulationError("STALE_OBSERVATION")
                    if request.candle is None:
                        if request.observed_at <= position.opened_at:
                            raise SimulationError("OBSERVATION_NOT_AFTER_OPEN")
                    elif request.candle.open_time <= position.opened_at:
                        # Equal opening has no approved causal phase here.
                        raise SimulationError("INCOMPLETE_POSITION_INTERVAL")
                    if not detection.eligible:
                        code = (
                            detection.rejection_codes[0]
                            if detection.rejection_codes
                            else "NO_PROTECTIVE_CONDITION"
                        )
                        return self._receipt(
                            session,
                            request,
                            identity,
                            origin,
                            dict(
                                status="REJECTED",
                                reason=code,
                                detection=detection.model_dump(mode="json"),
                            ),
                            at,
                        )
                    origin = detection.reason
                    reference = (
                        detection.configured_level
                        if detection.crossing == "INTRABAR"
                        else detection.observed_price
                    )
                    side, quantity, rules = "SELL", p.quantity_btc, request.constraints
                if state.status != "RUNNING":
                    raise SimulationError("AGENT_NOT_RUNNING")
                if daily.locked:
                    raise SimulationError("DAILY_LOSS_LIMIT")
                if (
                    p.quantity_btc * quote.reference_price
                    > p.equity * self.policy.exposure_limit
                ):
                    raise SimulationError("EXPOSURE_LIMIT")
                if side == "BUY" and (p.quantity_btc or position is not None):
                    raise SimulationError("REBUY_FORBIDDEN")
                if side == "SELL" and (
                    position is None or quantity != p.quantity_btc or quantity <= 0
                ):
                    raise SimulationError("FULL_POSITION_REQUIRED")
                move = movement(
                    side, quantity, reference, identity.scenario, self.policy
                )
                self._rules(rules, quantity, move["gross"], at, scope)
                if plan is not None and any(
                    move[k] != getattr(plan, v)
                    for k, v in (
                        ("price", "execution_price"),
                        ("gross", "gross"),
                        ("commission", "commission"),
                        ("flow", "cash_flow"),
                        ("slippage", "slippage_cost"),
                    )
                ):
                    raise SimulationError("PLAN_ACCOUNTING_MISMATCH")
                cash = p.cash - move["flow"] if side == "BUY" else p.cash + move["flow"]
                equity = cash + quantity * reference if side == "BUY" else cash
                if cash < 0:
                    raise SimulationError("INSUFFICIENT_BALANCE")
                post_daily = observe_day(daily, equity.normalize(), at, self.policy)
                if side == "BUY" and post_daily.locked:
                    raise SimulationError("ENTRY_WOULD_LOCK_DAY")
                after = Portfolio.model_validate(
                    p.model_dump()
                    | dict(
                        cash=cash,
                        quantity_btc=quantity if side == "BUY" else D(0),
                        average_entry_price=move["price"] if side == "BUY" else None,
                        valuation_price=reference,
                        equity=equity,
                        updated_at=at,
                    )
                )
                auth_context = dict(
                    portfolio=p.model_dump(mode="json"),
                    state=state.model_dump(mode="json"),
                    daily=daily.model_dump(mode="json"),
                    quote=quote.model_dump(mode="json"),
                    constraints=rules.model_dump(mode="json"),
                    effective_at=at.isoformat(),
                    causal_phase=causal_phase,
                    temporal_revision=clock.revision,
                    plan=None if plan is None else plan.model_dump(mode="json"),
                    detection=None
                    if detection is None
                    else detection.model_dump(mode="json"),
                    position_id=None if position is None else str(position.position_id),
                )
                authorization = self._make_authorization(
                    request_id=request.request_id,
                    request_hash=digest(canonical_request(request, operation)),
                    identity=identity,
                    context=auth_context,
                    movement=stringify(move),
                )
                # No public method accepts authorization objects; fresh evaluation and
                # arithmetic are consumed immediately under the same write lock.
                pnl = (
                    D(0) if side == "BUY" else move["flow"] - position.entry_total_cost
                )
                result = dict(
                    status="EXECUTED",
                    request_id=str(request.request_id),
                    origin=origin,
                    movement=stringify(move),
                    cash=str(cash),
                    equity=str(equity),
                    realized_pnl=str(pnl),
                    realized_return=None
                    if side == "BUY"
                    else str(pnl / position.entry_total_cost),
                    daily=post_daily.model_dump(mode="json"),
                )
                order_id = uuid4() if signal else None
                if signal:
                    self._finalize_signal(
                        session, request, ctx, assessment, after, order_id
                    )
                else:
                    self._write_portfolio(session, after, identity)
                self._receipt(
                    session,
                    request,
                    identity,
                    origin,
                    result,
                    at,
                    auth=authorization.model_dump(mode="json"),
                    move=move,
                    order_id=order_id,
                    pnl=pnl,
                )
                if side == "BUY":
                    session.add(
                        BrokerPosition(
                            position_id=uuid4(),
                            portfolio_id=identity.portfolio_id,
                            opening_id=request.request_id,
                            closing_id=None,
                            protection=plan.protection.model_dump(mode="json"),
                            entry_total_cost=move["flow"],
                            opened_at=at,
                            recorded_at=datetime.now(UTC),
                        )
                    )
                else:
                    position.closing_id = request.request_id
                session.flush()
                self._save_daily(session, post_daily)
                self._snapshot(session, after)
                if not (report := self._reconcile(session, identity))["ok"]:
                    # Internal failures roll back the whole transaction.
                    raise RuntimeError(
                        "POST_EXECUTION_RECONCILIATION_FAILED: " + str(report["errors"])
                    )
                return result
            except SimulationError as error:
                # Rejections retain evidence; write failures propagate.
                if signal:
                    self._reject_signal(session, request, str(error))
                return self._receipt(
                    session,
                    request,
                    identity,
                    origin,
                    dict(status="REJECTED", reason=str(error)),
                    at,
                )

    def _make_authorization(self, **fields):
        return self.authorization_model(**fields)

    def _reject_signal(self, session, request, reason):
        ctx = request.context
        run = RunRepository(session).get(request.run_id)
        if run is None or run.status != "IN_PROGRESS":
            return
        if (run.portfolio_id, run.session_id, run.mode, run.candle_date) != (
            ctx.identity.portfolio_id,
            ctx.identity.session_id,
            ctx.identity.mode,
            ctx.candle.candle_date,
        ):
            return
        MarketRepository(session).put_candle(ctx.candle)
        now, decision_id = datetime.now(UTC), uuid4()
        decision = AgentDecision(
            decision_id=decision_id,
            run_id=run.run_id,
            portfolio_id=run.portfolio_id,
            candle_date=run.candle_date,
            mode=run.mode,
            action=ctx.proposal.action,
            llm_proposal=ctx.proposal if request.origin == "LLM_PROPOSAL" else None,
            risk=RiskValidation(
                result="REJECTED",
                rejection_codes=[reason],
                validated_at=ctx.effective_at,
            ),
            result="REJECTED",
            decided_at=ctx.decision_at,
            recorded_at=now,
        )
        terminal = type(run).model_validate(
            run.model_dump()
            | dict(status="COMPLETED", finished_at=now, decision_id=decision_id)
        )
        session.info["broker_write"] = _BROKER_WRITE
        try:
            finalize_in_session(session, terminal, decision)
        finally:
            session.info["broker_write"] = _BROKER_WRITE

    def _signal_run(self, session, request, ctx):
        run = RunRepository(session).get(request.run_id)
        if run is None or (
            run.portfolio_id,
            run.session_id,
            run.mode,
            run.candle_date,
        ) != (
            ctx.identity.portfolio_id,
            ctx.identity.session_id,
            ctx.identity.mode,
            ctx.candle.candle_date,
        ):
            raise SimulationError("DAILY_RUN_CONTEXT_MISMATCH")
        if run.status != "IN_PROGRESS":
            raise SimulationError("DAILY_RUN_UNAVAILABLE")
        return run

    def _no_order(self, session, request, ctx, assessment, p, origin):
        run = self._signal_run(session, request, ctx)
        MarketRepository(session).put_candle(ctx.candle)
        now, decision_id = datetime.now(UTC), uuid4()
        decision = AgentDecision(
            decision_id=decision_id,
            run_id=run.run_id,
            portfolio_id=p.portfolio_id,
            candle_date=ctx.candle.candle_date,
            mode=p.mode,
            action=ctx.proposal.action,
            risk=assessment.validation,
            llm_proposal=ctx.proposal if request.origin == "LLM_PROPOSAL" else None,
            result="NO_ORDER",
            decided_at=ctx.decision_at,
            recorded_at=now,
        )
        terminal = type(run).model_validate(
            run.model_dump()
            | dict(status="COMPLETED", finished_at=now, decision_id=decision_id)
        )
        finalize_in_session(session, terminal, decision)
        result = dict(
            status="NO_ORDER",
            decision_id=str(decision_id),
            action=ctx.proposal.action.value,
            signal_origin=request.origin,
            risk=assessment.validation.model_dump(mode="json"),
            protective_intent=None
            if assessment.protective_intent is None
            else assessment.protective_intent.model_dump(mode="json"),
        )
        self._receipt(session, request, ctx.identity, origin, result, ctx.effective_at)
        if not self._reconcile(session, ctx.identity)["ok"]:
            raise RuntimeError("NO_ORDER_RECONCILIATION_FAILED")
        return result

    def _finalize_signal(self, session, request, ctx, assessment, after, order_id):
        run = RunRepository(session).get(request.run_id)
        if run is None or (
            run.portfolio_id,
            run.session_id,
            run.mode,
            run.candle_date,
        ) != (
            ctx.identity.portfolio_id,
            ctx.identity.session_id,
            ctx.identity.mode,
            ctx.candle.candle_date,
        ):
            # Raised as internal failure to roll back all prior financial writes.
            raise RuntimeError("DAILY_RUN_CONTEXT_MISMATCH")
        MarketRepository(session).put_candle(ctx.candle)
        decision_id = uuid4()
        now = datetime.now(UTC)
        plan = assessment.plan
        decision = AgentDecision(
            decision_id=decision_id,
            run_id=run.run_id,
            portfolio_id=after.portfolio_id,
            candle_date=ctx.candle.candle_date,
            mode=after.mode,
            action=plan.action,
            llm_proposal=ctx.proposal if request.origin == "LLM_PROPOSAL" else None,
            prediction_id=None,
            risk=assessment.validation,
            result="EXECUTED",
            order_id=order_id,
            decided_at=ctx.decision_at,
            recorded_at=now,
        )
        order = PaperOrder(
            order_id=order_id,
            decision_id=decision_id,
            portfolio_id=after.portfolio_id,
            symbol="BTCUSDT",
            side=plan.action.value,
            quantity_btc=plan.quantity,
            execution_price=plan.execution_price,
            gross_amount=plan.gross,
            commission=plan.commission,
            slippage_cost=plan.slippage_cost,
            executed_at=ctx.effective_at,
            candle_date=ctx.candle.candle_date,
            mode=after.mode,
        )
        terminal = type(run).model_validate(
            run.model_dump()
            | dict(status="COMPLETED", finished_at=now, decision_id=decision_id)
        )
        session.info["broker_write"] = _BROKER_WRITE
        try:
            finalize_in_session(session, terminal, decision, order, after)
        finally:
            session.info["broker_write"] = _BROKER_WRITE

    def reconcile(self, identity):
        self._active()
        with localcontext(ARITHMETIC), transaction(self.engine) as session:
            session.info["broker_write"] = _BROKER_WRITE
            account, _ = self._load(session, identity)
            report = self._reconcile(session, identity)
            if not report["ok"]:
                account.blocked_reason = "RECONCILIATION_FAILED"
        return report

    def inspect(self, identity):
        self._active()
        with localcontext(ARITHMETIC), transaction(self.engine) as session:
            session.info["broker_write"] = _BROKER_WRITE
            _, p = self._load(session, identity)
            position = self._position(session, identity)
            return dict(
                portfolio=p.model_dump(mode="json"),
                position_id=None if position is None else str(position.position_id),
                protection=None if position is None else position.protection,
                unrealized_pnl=str(
                    D(0)
                    if position is None
                    else p.quantity_btc * p.valuation_price - position.entry_total_cost
                ),
                portfolio_return=str(p.equity / p.initial_capital - 1),
                reconciliation=self._reconcile(session, identity),
            )

    def _reconcile(self, session, identity):
        from app.trading.reconciliation import reconcile_history

        return reconcile_history(self, session, identity)
