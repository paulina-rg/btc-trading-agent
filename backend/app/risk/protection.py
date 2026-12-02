"""Independent protective intent detection; never creates an order."""

from decimal import localcontext

from pydantic import TypeAdapter

from app.risk.config import ARITHMETIC, Positive, RiskPolicy
from app.risk.observation import observe_finances
from app.risk.types import (
    FinancialObservationContext,
    Identity,
    PositionProtection,
    ProtectiveExitAssessment,
)
from app.schemas.common import AgentStatus, Instant
from app.schemas.market import MarketCandle


def validate_protection(plan, identity, quantity, entry, effective_at, policy):
    return diagnostic_protection(
        plan, identity, quantity, entry, effective_at, policy, PositionProtection
    )


def diagnostic_protection(
    plan, identity, quantity, entry, effective_at, policy, protection_model
):
    """Same frozen checks with a separate historical identity model; no permit."""
    if plan is None:
        return "PROTECTION_PLAN_MISSING"
    plan = protection_model.model_validate(plan.model_dump())
    with localcontext(ARITHMETIC):
        fee = (
            policy.official_fee
            if identity.scenario == "OFFICIAL"
            else policy.sensitivity_fee
        )
        loss = quantity * (
            entry * (1 + fee) - plan.stop_price * (1 - policy.slippage) * (1 - fee)
        )
        if (
            plan.identity != identity
            or plan.quantity != quantity
            or plan.entry_price != entry
            or plan.effective_at > effective_at
            or plan.stop_price != entry * (1 - policy.stop_fraction)
            or plan.target_price != entry * (1 + policy.target_fraction)
            or plan.estimated_loss != loss
            or identity.policy_hash != policy.fingerprint
        ):
            return "INVALID_PROTECTION_PLAN"
    return None


def detect_protection(
    *,
    identity: Identity,
    plan: PositionProtection | None,
    quantity,
    entry_price,
    observed_price,
    acquired_at,
    effective_at,
    agent_status: AgentStatus,
    daily_locked: bool,
    policy: RiskPolicy,
    candle: MarketCandle | None = None,
    position_opened_at=None,
    financial_context: FinancialObservationContext | None = None,
):
    """OHLC requires full-interval ownership and a completed candle."""
    policy = RiskPolicy.model_validate(policy.model_dump())
    identity = Identity.model_validate(identity.model_dump())
    price = TypeAdapter(Positive).validate_python(observed_price)
    acquired_at = TypeAdapter(Instant).validate_python(acquired_at)
    effective_at = TypeAdapter(Instant).validate_python(effective_at)
    quantity = TypeAdapter(Positive).validate_python(quantity)
    entry_price = TypeAdapter(Positive).validate_python(entry_price)
    status = AgentStatus(agent_status)
    errors = []
    reason = level = None
    crossing = "POINT"
    gap = False
    error = validate_protection(
        plan, identity, quantity, entry_price, effective_at, policy
    )
    if error:
        errors.append(error)
    # Preserve diagnostic crossings even if evidence later fails freshness.
    detection_errors = list(errors)
    if acquired_at > effective_at:
        errors.append("FUTURE_PRICE")
    if financial_context is None:
        errors.append("PROTECTIVE_EVIDENCE_UNVERIFIED")
    else:
        financial_context = FinancialObservationContext.model_validate(
            financial_context.model_dump()
        )
        observation = observe_finances(financial_context, policy)
        if not observation.observation_valid:
            errors.extend(observation.rejection_codes)
        p, quote = financial_context.portfolio, financial_context.quote
        if (
            financial_context.identity != identity
            or financial_context.effective_at != effective_at
            or p.quantity_btc != quantity
            or p.average_entry_price != entry_price
            or quote is None
            or quote.reference_price != price
            or quote.acquired_at != acquired_at
        ):
            errors.append("PROTECTIVE_OBSERVATION_MISMATCH")
        if observation.daily_state is not None and observation.daily_state.locked:
            daily_locked = True
    if candle is not None:
        candle = MarketCandle.model_validate(candle.model_dump())
        crossing = "UNKNOWN"
        opened = (
            None
            if position_opened_at is None
            else TypeAdapter(Instant).validate_python(position_opened_at)
        )
        if candle.close_time > effective_at or acquired_at < candle.close_time:
            errors.append("FUTURE_CANDLE")
        if opened is None or opened > candle.open_time:
            errors.append("INCOMPLETE_POSITION_INTERVAL")
        if plan is not None and plan.effective_at > candle.open_time:
            errors.append("INCOMPLETE_PROTECTION_INTERVAL")
        # Full-candle temporal validity is required even for diagnostic OHLC hits.
        detection_errors.extend(
            code
            for code in errors
            if code
            in (
                "FUTURE_CANDLE",
                "INCOMPLETE_POSITION_INTERVAL",
                "INCOMPLETE_PROTECTION_INTERVAL",
            )
        )
    if not detection_errors:
        if candle is None:
            if price <= plan.stop_price:
                reason, level = "STOP_LOSS", plan.stop_price
            elif price >= plan.target_price:
                reason, level = "TAKE_PROFIT", plan.target_price
        elif candle.open <= plan.stop_price:
            reason, level, crossing = "STOP_LOSS", plan.stop_price, "OPEN"
            price = candle.open
            gap = candle.open < plan.stop_price
        elif candle.open >= plan.target_price:
            reason, level, crossing = "TAKE_PROFIT", plan.target_price, "OPEN"
            price = candle.open
        elif candle.low <= plan.stop_price:
            reason, level, crossing = "STOP_LOSS", plan.stop_price, "INTRABAR"
            price = candle.low
        elif candle.high >= plan.target_price:
            reason, level, crossing = "TAKE_PROFIT", plan.target_price, "INTRABAR"
            price = candle.high
    evidence_valid = not errors
    if status != AgentStatus.RUNNING:
        errors.append("AGENT_NOT_RUNNING")
    if daily_locked:
        errors.append("DAILY_LOSS_LIMIT")
    if reason and errors:
        errors.append("PROTECTIVE_EXIT_BLOCKED")
    return ProtectiveExitAssessment(
        identity=identity,
        plan_id=None if plan is None else plan.plan_id,
        reason=reason,
        configured_level=level,
        observed_price=price,
        acquired_at=acquired_at,
        effective_at=effective_at,
        agent_status=status,
        daily_locked=daily_locked,
        eligible=reason is not None and not errors,
        condition_detected=reason is not None,
        evidence_valid=evidence_valid,
        rejection_codes=tuple(dict.fromkeys(errors)),
        crossing=crossing,
        possible_adverse_gap=gap,
    )
