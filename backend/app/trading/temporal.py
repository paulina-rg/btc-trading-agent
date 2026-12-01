"""Persistent causal watermark, and backend-issued decision/execution phases."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select

from app.db.financial import BrokerClock, BrokerDaily, BrokerSignalPhase
from app.risk.engine import digest
from app.risk.types import ExecutionQuote
from app.trading.contracts import SignalRequest
from app.trading.errors import SimulationError


def clock_for(session, identity):
    clock = session.get(BrokerClock, identity.portfolio_id)
    if clock is None:
        raise SimulationError("TEMPORAL_STATE_MISSING")
    return clock


def state_hash(broker, session, identity):
    account, portfolio = broker._load(session, identity)
    clock = clock_for(session, identity)
    daily = list(
        session.scalars(
            select(BrokerDaily)
            .where(BrokerDaily.portfolio_id == identity.portfolio_id)
            .order_by(BrokerDaily.utc_day)
        )
    )
    return digest(
        dict(
            portfolio=portfolio.model_dump(mode="json"),
            state=broker._state(session, account, identity).model_dump(mode="json"),
            clock_revision=clock.revision,
            daily=[d.evidence for d in daily],
        )
    )


def stage_decision(broker, session, request):
    if request.context.quote is not None or request.execution_phase_id is not None:
        raise SimulationError("DECISION_PHASE_MUST_EXCLUDE_QUOTE")
    ctx = request.context
    broker._load(session, ctx.identity)
    run = broker._signal_run(session, request, ctx)
    if run.status != "IN_PROGRESS":
        raise SimulationError("DAILY_RUN_UNAVAILABLE")
    if ctx.decision_at > ctx.effective_at:
        raise SimulationError("INVALID_DECISION_CLOCK")
    row = session.scalar(
        select(BrokerSignalPhase).where(
            BrokerSignalPhase.request_id == request.request_id
        )
    )
    raw = request.model_dump(mode="json")
    if row is not None:
        if row.decision_request != raw:
            raise SimulationError("IDEMPOTENCY_CONFLICT")
        return row.phase_id
    phase_id = uuid4()
    session.add(
        BrokerSignalPhase(
            phase_id=phase_id,
            portfolio_id=ctx.identity.portfolio_id,
            request_id=request.request_id,
            decision_request=raw,
            state_hash=state_hash(broker, session, ctx.identity),
            quote=None,
            recorded_at=datetime.now(UTC),
            bound_at=None,
        )
    )
    session.flush()
    return phase_id


def bind_execution(broker, session, phase_id, quote):
    row = session.get(BrokerSignalPhase, phase_id)
    if row is None:
        raise SimulationError("EXECUTION_PHASE_UNVERIFIED")
    request = SignalRequest.model_validate(row.decision_request)
    ctx = request.context
    quote = ExecutionQuote.model_validate(quote.model_dump())
    broker._quote(quote, ctx.effective_at, ctx.identity, ctx.evidence_scope)
    if quote.acquired_at < ctx.decision_at:
        raise SimulationError("QUOTE_PRECEDES_DECISION")
    if row.state_hash != state_hash(broker, session, ctx.identity):
        raise SimulationError("EXECUTION_PHASE_INVALIDATED")
    if row.quote is not None and row.quote != quote.model_dump(mode="json"):
        raise SimulationError("EXECUTION_PHASE_QUOTE_CONFLICT")
    row.quote = quote.model_dump(mode="json")
    row.bound_at = row.bound_at or datetime.now(UTC)
    session.flush()
    return SignalRequest.model_validate(
        request.model_dump()
        | dict(
            execution_phase_id=phase_id, context=ctx.model_dump() | dict(quote=quote)
        )
    )


def validate_signal_phase(broker, session, request):
    ctx, quote = request.context, request.context.quote
    if quote.acquired_at < ctx.decision_at:
        raise SimulationError("QUOTE_PRECEDES_DECISION")
    if quote.acquired_at > ctx.effective_at:
        raise SimulationError("FUTURE_PRICE")
    if request.execution_phase_id is None:
        if quote.acquired_at == ctx.decision_at:
            raise SimulationError("EXECUTION_PHASE_UNVERIFIED")
        return None
    row = session.get(BrokerSignalPhase, request.execution_phase_id)
    if row is None or row.bound_at is None or row.bound_at < row.recorded_at:
        raise SimulationError("EXECUTION_PHASE_UNVERIFIED")
    original = request.model_dump(mode="json")
    original["execution_phase_id"] = None
    original["context"]["quote"] = None
    if row.decision_request != original or row.quote != quote.model_dump(mode="json"):
        raise SimulationError("EXECUTION_PHASE_CONTEXT_MISMATCH")
    if row.state_hash != state_hash(broker, session, ctx.identity):
        raise SimulationError("EXECUTION_PHASE_INVALIDATED")
    return str(row.phase_id)


def validate_interval(request, clock, state):
    candle = request.candle
    if request.identity.mode != "HISTORICAL_REPLAY":
        raise SimulationError("OHLC_EXECUTION_REQUIRES_REPLAY")
    end = candle.close_time
    if clock.processed_interval_end is not None and end <= clock.processed_interval_end:
        raise SimulationError("INTERVAL_ALREADY_PROCESSED")
    if clock.effective_at > end or request.effective_at != end:
        raise SimulationError("HISTORICAL_INTERVAL_SUPERSEDED")
    if (
        request.quote.acquired_at != end
        or request.observed_at != end
        or request.quote.reference_price != candle.close
    ):
        raise SimulationError("INTERVAL_VALUATION_MISMATCH")
    if state.changed_at > candle.open_time:
        raise SimulationError("INTERVAL_CONTROL_PHASE_MISMATCH")
    if clock.effective_at == end:
        evidence = clock.evidence
        if evidence.get("kind") != "VALUATION" or evidence.get(
            "quote"
        ) != request.quote.model_dump(mode="json"):
            raise SimulationError("INTERVAL_PHASE_MISMATCH")


def advance(clock, at, kind, request_id, quote=None, candle=None):
    if at < clock.effective_at:
        raise SimulationError("CLOCK_REVERSED")
    clock.effective_at = at
    clock.revision += 1
    clock.evidence = dict(
        kind=kind,
        request_id=str(request_id),
        quote=None if quote is None else quote.model_dump(mode="json"),
        candle=None if candle is None else candle.model_dump(mode="json"),
    )
    if candle is not None:
        clock.processed_interval_end = candle.close_time
