"""Deterministic, side-effect-free risk planning for either paper mode."""

import hashlib
import json
from datetime import timedelta
from decimal import ROUND_FLOOR, Decimal, DecimalException, localcontext

from pydantic import ValidationError

from app.risk.config import ARITHMETIC, RiskPolicy, bounded
from app.risk.observation import observe_finances, quote_evidence_error
from app.risk.protection import detect_protection, validate_protection
from app.risk.types import (
    FinancialObservationContext,
    OrderPlan,
    PositionProtection,
    RiskAssessment,
    RiskContext,
)
from app.schemas.common import Action, AgentStatus, ExecutionMode, RiskResult, Strategy
from app.schemas.decision import RiskValidation


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _down(quantity, step):
    return (quantity / step).to_integral_value(rounding=ROUND_FLOOR) * step


def _integrity(ctx, policy):
    p, i, s = ctx.portfolio, ctx.identity, ctx.state
    if i.policy_hash != policy.fingerprint or i.policy_id != policy.policy_id:
        return "INVALID_CONTEXT"
    if (p.portfolio_id, p.mode, p.strategy) != (i.portfolio_id, i.mode, i.strategy):
        return "INVALID_PORTFOLIO"
    if (s.portfolio_id, s.session_id, s.mode) != (i.portfolio_id, i.session_id, i.mode):
        return "INVALID_CONTEXT"
    if i.strategy == Strategy.BUY_AND_HOLD:
        return "STRATEGY_POLICY_PENDING"
    if s.changed_at > ctx.effective_at or ctx.decision_at > ctx.effective_at:
        return "INVALID_CONTEXT"
    if p.updated_at > ctx.effective_at or p.initial_capital != policy.initial_capital:
        return "INVALID_PORTFOLIO"
    for value in (
        p.cash,
        p.quantity_btc,
        p.equity,
        p.valuation_price,
        p.average_entry_price,
    ):
        if value is not None:
            bounded(value)
    if p.equity is None or p.equity <= 0:
        return "INVALID_PORTFOLIO"
    if p.quantity_btc:
        if not p.average_entry_price or not p.valuation_price:
            return "INVALID_PORTFOLIO"
        if p.equity != p.cash + p.quantity_btc * p.valuation_price:
            return "INVALID_PORTFOLIO"
    elif p.average_entry_price is not None:
        return "INVALID_PORTFOLIO"
    return None


def _temporal(ctx, policy):
    c, snap, pred = ctx.candle, ctx.snapshot, ctx.prediction
    for value in (c.open, c.close, c.high, c.low, snap.close, snap.sma20):
        bounded(value)
    if (
        c.close_time > ctx.decision_at
        or c.candle_date != ctx.decision_at.date() - timedelta(days=1)
        or c.candle_date != ctx.effective_at.date() - timedelta(days=1)
        or ctx.effective_at - c.close_time
        > timedelta(seconds=policy.candle_max_age_seconds)
    ):
        return "STALE_MARKET_DATA"
    if snap.candle_date != c.candle_date or snap.close != c.close:
        return "INVALID_CONTEXT"
    if (
        pred.observed_candle_date != c.candle_date
        or pred.target_date != c.candle_date + timedelta(days=1)
    ):
        return "INVALID_PREDICTION_CONTEXT"
    if ctx.identity.mode == ExecutionMode.LIVE_PAPER:
        if ctx.replay_timing is not None:
            return "INVALID_CLOCK_CONTEXT"
        if not c.close_time <= pred.generated_at <= ctx.decision_at:
            return "INVALID_PREDICTION_CONTEXT"
    else:
        timing = ctx.replay_timing
        if timing is None or not (
            c.close_time <= timing.data_cutoff <= ctx.decision_at <= ctx.effective_at
        ):
            return "INVALID_REPLAY_DATA_CUTOFF"
        if timing.processed_at is not None and pred.generated_at > timing.processed_at:
            return "INVALID_REAL_PROCESSING_CONTEXT"
    if ctx.proposal.candle_date != c.candle_date:
        return "INVALID_CONTEXT"
    return None


def _quote_error(ctx):
    quote = ctx.quote
    error = quote_evidence_error(
        quote, ctx.effective_at, ctx.identity.mode, ctx.evidence_scope
    )
    if error:
        return error
    if ctx.portfolio.quantity_btc and (
        ctx.portfolio.valuation_price != quote.reference_price
        or ctx.portfolio.updated_at != quote.acquired_at
    ):
        # Caller must explicitly provide a coherent newly valued portfolio.
        return "VALUATION_CONTEXT_MISMATCH"
    return None


def _plan(ctx, policy):
    return diagnostic_plan(ctx, policy, OrderPlan, PositionProtection)


def diagnostic_plan(ctx, policy, plan_model, protection_model):
    """Shared diagnostic arithmetic; model factories never authorize execution.

    The operational caller keeps the original contracts. Historical replay uses
    separate identity/plan models to avoid altering operational SQLite enums.
    """
    p, rules, quote = ctx.portfolio, ctx.constraints, ctx.quote
    from app.risk.operational import verified_context

    if (ctx.evidence_scope == "REAL_MARKET" and not verified_context(ctx)) or (
        rules is not None
        and rules.synthetic
        and ctx.evidence_scope != "SYNTHETIC_DIAGNOSTIC"
    ):
        return None, "MARKET_RULES_PROVENANCE_MISMATCH"
    if rules is None or not rules.verified or not rules.spot_allowed:
        return None, "MARKET_RULES_UNVERIFIED"
    if rules.acquired_at > ctx.effective_at:
        return None, "MARKET_RULES_UNVERIFIED"
    f = (
        policy.official_fee
        if ctx.identity.scenario == "OFFICIAL"
        else policy.sensitivity_fee
    )
    s, price = policy.slippage, quote.reference_price
    buying = ctx.proposal.action == Action.BUY
    execution = price * (1 + s if buying else 1 - s)
    budget = p.equity * policy.risk_fraction
    entry_debit = execution * (1 + f)
    stop = execution * (1 - policy.stop_fraction)
    target = execution * (1 + policy.target_fraction)
    unit_loss = entry_debit - stop * (1 - s) * (1 - f)
    if buying:
        # q*P/(E-q*(D-P)) <= exposure_limit, including adverse entry costs.
        exposure_bound = (
            policy.exposure_limit
            * p.equity
            / (price + policy.exposure_limit * (entry_debit - price))
        )
        limits = [
            budget / unit_loss,
            p.cash / entry_debit,
            p.equity * policy.exposure_limit / entry_debit,
            exposure_bound,
        ]
        if rules.max_quantity is not None:
            limits.append(rules.max_quantity)
        if rules.max_notional is not None:
            limits.append(rules.max_notional / execution)
        quantity = _down(min(limits), rules.quantity_step)
    else:
        quantity = p.quantity_btc
        if _down(quantity, rules.quantity_step) != quantity:
            return None, "INVALID_QUANTITY"
    if quantity <= 0:
        return None, "INVALID_QUANTITY"
    gross = quantity * execution
    fee = gross * f
    flow = gross + fee if buying else gross - fee
    cash = p.cash - flow if buying else p.cash + flow
    value = quantity * price if buying else Decimal(0)
    equity = cash + value
    exposure = value / equity if equity > 0 else Decimal(1)
    loss = quantity * unit_loss if buying else Decimal(0)
    profit = (
        quantity * (target * (1 - s) * (1 - f) - entry_debit) if buying else Decimal(0)
    )
    if quantity < rules.min_quantity or gross < rules.min_notional:
        return None, "MINIMUM_ORDER_NOT_MET"
    if (rules.max_quantity is not None and quantity > rules.max_quantity) or (
        rules.max_notional is not None and gross > rules.max_notional
    ):
        return None, "MARKET_MAXIMUM_EXCEEDED"
    if cash < 0 or (not buying and quantity > p.quantity_btc):
        return None, "INSUFFICIENT_BALANCE"
    if exposure > policy.exposure_limit:
        return None, "EXPOSURE_LIMIT"
    if buying and (loss > budget or flow > p.equity * policy.exposure_limit):
        return None, "RISK_BUDGET_EXCEEDED"
    context_hash = digest(ctx.model_dump(mode="json"))
    protection = None
    if buying:
        protection = protection_model(
            plan_id=digest({"context": context_hash, "kind": "protection"}),
            identity=ctx.identity,
            quantity=quantity,
            entry_price=execution,
            stop_price=stop,
            target_price=target,
            risk_budget=budget,
            estimated_loss=loss,
            effective_at=ctx.effective_at,
        )
    fields = dict(
        context_hash=context_hash,
        identity=ctx.identity,
        action=ctx.proposal.action,
        effective_at=ctx.effective_at,
        candle_date=ctx.candle.candle_date,
        quantity=quantity,
        reference_price=price,
        execution_price=execution,
        gross=gross,
        commission=fee,
        slippage_cost=quantity * abs(execution - price),
        cash_flow=flow,
        remaining_cash=cash,
        position_market_value=value,
        post_cost_equity=equity,
        exposure=exposure,
        risk_budget=budget if buying else Decimal(0),
        estimated_loss=loss,
        estimated_profit=profit,
        net_reward_risk=profit / loss if buying else None,
        protection=protection,
        evidence_scope=ctx.evidence_scope,
    )
    # Bind every financial result as well as the entire evaluated input context.
    provisional = plan_model(authorization_id="0" * 64, **fields)
    serialized = provisional.model_dump(mode="json", exclude={"authorization_id"})
    return plan_model(authorization_id=digest(serialized), **fields), None


def assess(context: RiskContext, policy: RiskPolicy) -> RiskAssessment:
    """Invalid boundary data raises validation errors; valid requests get a verdict.

    Public nested models are reconstructed to reject mutated/model_construct data.
    The returned authorization is a plan, never a consumable execution capability.
    """
    ctx = RiskContext.model_validate(context.model_dump())
    policy = RiskPolicy.model_validate(policy.model_dump())
    checks = []
    daily = None
    protective = None
    financial = None

    def finish(code=None, plan=None, hold=False):
        return RiskAssessment(
            identity=ctx.identity,
            original_proposal=ctx.proposal,
            evaluated_action=ctx.proposal.action,
            validation=RiskValidation(
                result=RiskResult.REJECTED
                if code
                else (RiskResult.NOT_APPLICABLE if hold else RiskResult.APPROVED),
                rejection_codes=[code] if code else [],
                authorized_quantity=None if plan is None else plan.quantity,
                validated_at=ctx.effective_at,
            ),
            plan=plan,
            checks=tuple(checks),
            daily_state=daily,
            protective_intent=protective,
            financial_observation=financial,
        )

    with localcontext(ARITHMETIC):
        try:
            observation_context = FinancialObservationContext(
                identity=ctx.identity,
                portfolio=ctx.portfolio,
                effective_at=ctx.effective_at,
                daily=ctx.daily,
                quote=ctx.quote,
                evidence_scope=ctx.evidence_scope,
            )
            financial = observe_finances(observation_context, policy)
            daily = financial.daily_state
            error = _integrity(ctx, policy)
            if error:
                return finish(error)
            checks.append("IDENTITY_PORTFOLIO_POLICY")
            # Continue protective detection even when agent status blocks orders.
            status_error = ctx.state.status != AgentStatus.RUNNING
            if ctx.portfolio.quantity_btc and ctx.quote is not None:
                protective = detect_protection(
                    identity=ctx.identity,
                    plan=ctx.protection,
                    quantity=ctx.portfolio.quantity_btc,
                    entry_price=ctx.portfolio.average_entry_price,
                    observed_price=ctx.quote.reference_price,
                    acquired_at=ctx.quote.acquired_at,
                    effective_at=ctx.effective_at,
                    agent_status=ctx.state.status,
                    daily_locked=daily is not None and daily.locked,
                    policy=policy,
                    financial_context=observation_context,
                )
            if status_error:
                return finish("AGENT_NOT_RUNNING")
            error = _temporal(ctx, policy)
            if error:
                return finish(error)
            checks.append("DAILY_TEMPORAL_CONTEXT")
            if not financial.observation_valid:
                return finish(financial.rejection_codes[0])
            checks.append("VALID_FINANCIAL_OBSERVATION")
            if ctx.duplicate_cycle:
                return finish("DUPLICATE_CYCLE")
            if daily.locked:
                return finish("DAILY_LOSS_LIMIT")
            checks.append("DAILY_UNLOCKED")
            p = ctx.portfolio
            if (
                p.quantity_btc
                and p.quantity_btc * p.valuation_price / p.equity
                > policy.exposure_limit
            ):
                return finish("EXPOSURE_LIMIT")
            if (
                p.quantity_btc == 0
                and ctx.proposal.action not in (Action.BUY, Action.HOLD_CASH)
            ) or (
                p.quantity_btc > 0
                and ctx.proposal.action not in (Action.SELL, Action.HOLD_POSITION)
            ):
                return finish("INCOMPATIBLE_ACTION")
            if ctx.proposal.action != Action.HOLD_CASH:
                error = _quote_error(ctx)
                if error:
                    return finish(error)
            if p.quantity_btc:
                error = validate_protection(
                    ctx.protection,
                    ctx.identity,
                    p.quantity_btc,
                    p.average_entry_price,
                    ctx.effective_at,
                    policy,
                )
                if error:
                    return finish(error)
            checks.append("ACTION_QUOTE_PROTECTION")
            if ctx.proposal.action in (Action.HOLD_CASH, Action.HOLD_POSITION):
                return finish(hold=True)
            plan, error = _plan(ctx, policy)
            if error:
                return finish(error)
            checks.extend(("MARKET_CONSTRAINTS", "COSTS", "FINAL_RISK_BUDGET_EXPOSURE"))
            return finish(plan=plan)
        except (ValueError, ValidationError, DecimalException):
            return finish("INVALID_CONTEXT")
