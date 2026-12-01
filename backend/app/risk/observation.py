"""Validate financial observations before deriving daily losses, without a signal."""

from datetime import timedelta
from decimal import DecimalException, localcontext

from pydantic import ValidationError

from app.risk.config import ARITHMETIC, RiskPolicy, bounded
from app.risk.daily import observe_day, validate_daily
from app.risk.types import (
    ExecutionQuote,
    FinancialObservationAssessment,
    FinancialObservationContext,
)


def quote_evidence_error(quote, effective_at, mode, scope):
    if quote is None:
        return "EXECUTION_QUOTE_MISSING"
    quote = ExecutionQuote.model_validate(quote.model_dump())
    if quote.acquired_at > effective_at:
        return "FUTURE_PRICE"
    # No user-supplied string, flag or diagnostic criterion approves production.
    if quote.source == "MEXC_TICKER":
        from app.risk.operational import verified_quote

        if verified_quote(quote, effective_at, mode, scope):
            return None
        return "OPERATIONAL_FRESHNESS_UNAPPROVED"
    if scope == "REAL_MARKET":
        return "QUOTE_PROVENANCE_MISMATCH"
    if quote.source == "REPLAY" and (
        mode != "HISTORICAL_REPLAY" or scope != "HISTORICAL_DIAGNOSTIC"
    ):
        return "QUOTE_PROVENANCE_MISMATCH"
    if quote.source == "SYNTHETIC" and scope != "SYNTHETIC_DIAGNOSTIC":
        return "QUOTE_PROVENANCE_MISMATCH"
    if (
        quote.freshness_scope != scope
        or quote.max_age_seconds is None
        or not quote.freshness_evidence
        or not quote.freshness_evidence.strip()
    ):
        return "TICKER_FRESHNESS_UNVERIFIED"
    if effective_at - quote.acquired_at > timedelta(seconds=quote.max_age_seconds):
        return "STALE_EXECUTION_QUOTE"
    return None


def portfolio_error(portfolio, identity, effective_at, policy):
    p = portfolio
    if (
        (p.portfolio_id, p.mode, p.strategy)
        != (identity.portfolio_id, identity.mode, identity.strategy)
        or identity.policy_hash != policy.fingerprint
        or p.initial_capital != policy.initial_capital
        or p.updated_at > effective_at
    ):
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
    elif p.equity != p.cash or p.average_entry_price is not None:
        return "INVALID_PORTFOLIO"
    return None


def observe_finances(context: FinancialObservationContext, policy: RiskPolicy):
    """Preserve valid prior evidence on rejection; never fabricate a new lock.

    Cash valuation needs no ticker. An open position requires a coherent, fresh,
    explicitly diagnostic observation. Operational MEXC freshness is unapproved.
    """
    ctx = FinancialObservationContext.model_validate(context.model_dump())
    policy = RiskPolicy.model_validate(policy.model_dump())
    previous = None

    def result(code=None, state=None, updated=False):
        return FinancialObservationAssessment(
            identity=ctx.identity,
            effective_at=ctx.effective_at,
            observation_valid=code is None,
            daily_state=previous if state is None else state,
            daily_state_updated=updated,
            rejection_codes=() if code is None else (code,),
        )

    with localcontext(ARITHMETIC):
        try:
            if ctx.daily is None or ctx.daily.identity != ctx.identity:
                return result("DAILY_REFERENCE_UNVERIFIED")
            candidate = validate_daily(ctx.daily, policy)
            if candidate.observed_at > ctx.effective_at:
                return result("DAILY_REFERENCE_UNVERIFIED")
            previous = candidate
            if candidate.utc_day != ctx.effective_at.date():
                return result("DAILY_REFERENCE_UNVERIFIED")
            error = portfolio_error(
                ctx.portfolio, ctx.identity, ctx.effective_at, policy
            )
            if error:
                return result(error)
            p = ctx.portfolio
            if p.quantity_btc:
                error = quote_evidence_error(
                    ctx.quote, ctx.effective_at, ctx.identity.mode, ctx.evidence_scope
                )
                if error:
                    return result(error)
                if (
                    p.valuation_price != ctx.quote.reference_price
                    or p.updated_at != ctx.quote.acquired_at
                ):
                    return result("VALUATION_CONTEXT_MISMATCH")
            # Timestamp is the actual financial observation, not processing time.
            # No old observation may replace a more recent daily observation.
            at = p.updated_at if p.quantity_btc else ctx.effective_at
            state = observe_day(previous, p.equity, at, policy)
            return result(state=state, updated=True)
        except (ValueError, DecimalException, ValidationError):
            return result("INVALID_FINANCIAL_OBSERVATION")
