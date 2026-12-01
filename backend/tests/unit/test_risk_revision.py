"""013.1 regressions: synthetic evidence, separated clocks, no execution."""

from datetime import timedelta
from decimal import Decimal, localcontext

import pytest
from pydantic import ValidationError
from test_risk import MIDNIGHT, NOW, changed, context, held

from app.risk.config import ARITHMETIC, load_policy
from app.risk.daily import observe_day
from app.risk.engine import assess
from app.risk.observation import observe_finances
from app.risk.protection import detect_protection
from app.risk.types import FinancialObservationContext


def financial(ctx):
    return FinancialObservationContext(
        identity=ctx.identity,
        portfolio=ctx.portfolio,
        effective_at=ctx.effective_at,
        daily=ctx.daily,
        quote=ctx.quote,
        evidence_scope=ctx.evidence_scope,
    )


def at_price(price="57000", **updates):
    ctx = held(action="HOLD_POSITION")
    with localcontext(ARITHMETIC):
        equity = ctx.portfolio.cash + ctx.portfolio.quantity_btc * Decimal(price)
    return changed(
        ctx,
        portfolio=changed(ctx.portfolio, valuation_price=price, equity=equity),
        quote=changed(ctx.quote, reference_price=price, **updates),
    )


def replay():
    ctx = context()
    identity = changed(ctx.identity, mode="HISTORICAL_REPLAY")
    return changed(
        ctx,
        identity=identity,
        state=changed(ctx.state, mode=identity.mode),
        portfolio=changed(ctx.portfolio, mode=identity.mode),
        daily=changed(ctx.daily, identity=identity),
        evidence_scope="HISTORICAL_DIAGNOSTIC",
        quote=changed(
            ctx.quote, source="REPLAY", freshness_scope="HISTORICAL_DIAGNOSTIC"
        ),
        constraints=changed(
            ctx.constraints,
            synthetic=False,
            source="historical diagnostic fixture, not current MEXC",
        ),
        replay_timing=dict(
            data_cutoff=MIDNIGHT, processed_at=NOW + timedelta(days=400)
        ),
        prediction=changed(ctx.prediction, generated_at=NOW + timedelta(days=300)),
    )


def independent(ctx):
    return detect_protection(
        identity=ctx.identity,
        plan=ctx.protection,
        quantity=ctx.portfolio.quantity_btc,
        entry_price=ctx.portfolio.average_entry_price,
        observed_price=ctx.quote.reference_price,
        acquired_at=ctx.quote.acquired_at,
        effective_at=ctx.effective_at,
        agent_status=ctx.state.status,
        daily_locked=False,
        policy=load_policy(),
        financial_context=financial(ctx),
    )


def test_replay_real_generation_is_not_simulated_decision():
    ctx = replay()
    result = assess(ctx, load_policy())
    assert result.validation.result == "APPROVED"
    assert ctx.prediction.generated_at > ctx.decision_at
    assert result.plan.quantity == assess(context(), load_policy()).plan.quantity
    assert result.plan.diagnostic_only and not result.operational_authorization


@pytest.mark.parametrize(
    "changes,code",
    [
        ("missing", "INVALID_REPLAY_DATA_CUTOFF"),
        ("before_close", "INVALID_REPLAY_DATA_CUTOFF"),
        ("future_data", "INVALID_REPLAY_DATA_CUTOFF"),
        ("real_future", "INVALID_REAL_PROCESSING_CONTEXT"),
        ("proposal", "INVALID_CONTEXT"),
        ("snapshot", "INVALID_CONTEXT"),
        ("observed", "INVALID_PREDICTION_CONTEXT"),
    ],
)
def test_replay_domains_invalid(changes, code):
    ctx = replay()
    mapping = {
        "missing": dict(replay_timing=None),
        "before_close": dict(
            replay_timing=changed(
                ctx.replay_timing, data_cutoff=MIDNIGHT - timedelta(seconds=1)
            )
        ),
        "future_data": dict(
            replay_timing=changed(
                ctx.replay_timing, data_cutoff=NOW + timedelta(seconds=1)
            )
        ),
        "real_future": dict(
            replay_timing=changed(
                ctx.replay_timing,
                processed_at=ctx.prediction.generated_at - timedelta(seconds=1),
            )
        ),
        "proposal": dict(proposal=changed(ctx.proposal, candle_date=NOW.date())),
        "snapshot": dict(snapshot=changed(ctx.snapshot, candle_date=NOW.date())),
        "observed": dict(
            prediction=changed(
                ctx.prediction,
                observed_candle_date=NOW.date(),
                target_date=NOW.date() + timedelta(days=1),
            )
        ),
    }
    assert assess(
        changed(ctx, **mapping[changes]), load_policy()
    ).validation.rejection_codes == [code]


def test_target_next_day_contract_and_live_clock_remain_strict():
    ctx = context()
    with pytest.raises(ValidationError):
        changed(ctx.prediction, target_date=NOW.date() + timedelta(days=1))
    assert assess(ctx, load_policy()).validation.result == "APPROVED"
    future = changed(
        ctx, prediction=changed(ctx.prediction, generated_at=NOW + timedelta(seconds=1))
    )
    assert assess(future, load_policy()).validation.rejection_codes == [
        "INVALID_PREDICTION_CONTEXT"
    ]
    no_real_evidence = changed(replay(), replay_timing=dict(data_cutoff=MIDNIGHT))
    assert assess(no_real_evidence, load_policy()).validation.result == "APPROVED"


def test_stale_valuation_cannot_create_new_daily_lock():
    ctx = held()
    p = changed(
        ctx.portfolio,
        valuation_price="54000",
        equity="48800",
        updated_at=NOW - timedelta(minutes=10),
    )
    result = assess(changed(ctx, portfolio=p), load_policy())
    assert result.validation.rejection_codes == ["VALUATION_CONTEXT_MISMATCH"]
    assert result.daily_state == ctx.daily and not result.daily_state.locked
    assert not result.financial_observation.daily_state_updated
    assert not result.financial_observation.observation_valid


@pytest.mark.parametrize(
    "kind,code",
    [
        ("future", "FUTURE_PRICE"),
        ("stale", "STALE_EXECUTION_QUOTE"),
        ("missing", "EXECUTION_QUOTE_MISSING"),
        ("unverified", "TICKER_FRESHNESS_UNVERIFIED"),
        ("valuation", "VALUATION_CONTEXT_MISMATCH"),
    ],
)
def test_invalid_observations_preserve_prior_without_deriving_loss(kind, code):
    ctx = at_price("50000")
    modifications = {
        "future": dict(
            quote=changed(ctx.quote, acquired_at=NOW + timedelta(seconds=1))
        ),
        "stale": dict(
            quote=changed(ctx.quote, acquired_at=NOW - timedelta(minutes=10))
        ),
        "missing": dict(quote=None),
        "unverified": dict(quote=changed(ctx.quote, freshness_scope=None)),
        "valuation": dict(
            portfolio=changed(ctx.portfolio, valuation_price="54000", equity="48800")
        ),
    }
    invalid = changed(ctx, **modifications[kind])
    observation = observe_finances(financial(invalid), load_policy())
    assert observation.rejection_codes == (code,)
    assert observation.daily_state == ctx.daily
    assert not observation.daily_state_updated and not observation.daily_state.locked
    locked = observe_day(ctx.daily, "49000", MIDNIGHT, load_policy())
    invalid = changed(invalid, daily=locked)
    result = assess(invalid, load_policy())
    assert result.daily_state == locked and result.daily_state.locked
    assert not result.financial_observation.daily_state_updated


def test_current_valuation_exact_threshold_then_recovery_keeps_lock():
    ctx = at_price("55000")
    result = assess(ctx, load_policy())
    assert result.validation.rejection_codes == ["DAILY_LOSS_LIMIT"]
    assert result.daily_state.loss == 1000
    assert result.daily_state.locked and result.financial_observation.observation_valid
    recovered = changed(held(), daily=result.daily_state)
    again = assess(recovered, load_policy())
    assert again.daily_state.locked
    assert again.daily_state.reference_equity == 50000


def test_cash_observation_requires_no_ticker_but_entry_does():
    ctx = changed(context(), quote=None)
    observation = observe_finances(financial(ctx), load_policy())
    assert observation.observation_valid and observation.daily_state_updated
    assert assess(ctx, load_policy()).validation.rejection_codes == [
        "EXECUTION_QUOTE_MISSING"
    ]
    hold = changed(ctx, proposal=changed(ctx.proposal, action="HOLD_CASH"))
    assert assess(hold, load_policy()).validation.result == "NOT_APPLICABLE"
    no_reference = changed(ctx, daily=None)
    observation = observe_finances(financial(no_reference), load_policy())
    assert observation.daily_state is None and not observation.observation_valid


def test_observation_independent_of_proposal_dates_or_action():
    ctx = at_price("55000")
    for action in ("BUY", "SELL", "HOLD_POSITION", "HOLD_CASH"):
        invalid_decision = changed(
            ctx, proposal=changed(ctx.proposal, action=action, candle_date=NOW.date())
        )
        result = assess(invalid_decision, load_policy())
        assert result.daily_state.locked
        assert result.protective_intent.condition_detected
        assert result.original_proposal == invalid_decision.proposal
        assert result.plan is None


@pytest.mark.parametrize(
    "price,reason", [("57000", "STOP_LOSS"), ("65000", "TAKE_PROFIT")]
)
@pytest.mark.parametrize(
    "invalid,code",
    [
        ("stale", "STALE_EXECUTION_QUOTE"),
        ("future", "FUTURE_PRICE"),
        ("unverified", "TICKER_FRESHNESS_UNVERIFIED"),
        ("valuation", "VALUATION_CONTEXT_MISMATCH"),
    ],
)
def test_protective_crossing_preserved_but_invalid_evidence_never_eligible(
    price, reason, invalid, code
):
    ctx = at_price(price)
    if invalid == "stale":
        ctx = changed(
            ctx, quote=changed(ctx.quote, acquired_at=NOW - timedelta(minutes=10))
        )
    elif invalid == "future":
        ctx = changed(
            ctx, quote=changed(ctx.quote, acquired_at=NOW + timedelta(seconds=1))
        )
    elif invalid == "unverified":
        ctx = changed(ctx, quote=changed(ctx.quote, freshness_scope=None))
    else:
        ctx = changed(
            ctx,
            portfolio=changed(ctx.portfolio, valuation_price="60000", equity="50000"),
        )
    for result in (independent(ctx), assess(ctx, load_policy()).protective_intent):
        assert result.reason == reason and result.condition_detected
        assert (
            not result.evidence_valid and not result.eligible and not result.authorized
        )
        assert code in result.rejection_codes


@pytest.mark.parametrize(
    "status,locked,eligible",
    [
        ("RUNNING", False, True),
        ("STOPPED", False, False),
        ("PAUSED", False, False),
        ("RUNNING", True, False),
    ],
)
def test_valid_protection_state_and_lock_do_not_change_evidence(
    status, locked, eligible
):
    ctx = at_price()
    ctx = changed(ctx, state=changed(ctx.state, status=status))
    if locked:
        ctx = changed(
            ctx, daily=observe_day(ctx.daily, "49000", MIDNIGHT, load_policy())
        )
    result = independent(ctx)
    assert result.condition_detected and result.evidence_valid
    assert result.eligible is eligible and not result.authorized
    assert result.daily_locked is locked


@pytest.mark.parametrize(
    "scope", ["REAL_MARKET", "SYNTHETIC_DIAGNOSTIC", "HISTORICAL_DIAGNOSTIC"]
)
def test_arbitrary_real_ticker_freshness_never_approves(scope):
    ctx = context()
    ctx = changed(
        ctx,
        evidence_scope=scope,
        quote=changed(
            ctx.quote,
            source="MEXC_TICKER",
            freshness_scope=scope,
            max_age_seconds=60,
            freshness_evidence="arbitrary text",
        ),
    )
    result = assess(ctx, load_policy())
    assert result.validation.rejection_codes == ["OPERATIONAL_FRESHNESS_UNAPPROVED"]
    assert result.plan is None


def test_synthetic_diagnostic_scope_cannot_certify_real_market():
    ctx = context()
    result = assess(ctx, load_policy())
    assert result.plan.diagnostic_only and not result.operational_authorization
    real = changed(ctx, evidence_scope="REAL_MARKET")
    assert assess(real, load_policy()).validation.rejection_codes == [
        "QUOTE_PROVENANCE_MISMATCH"
    ]
    # Replay quote with synthetic market rules remains a provenance error.
    ctx = replay()
    ctx = changed(ctx, constraints=changed(ctx.constraints, synthetic=True))
    assert assess(ctx, load_policy()).validation.rejection_codes == [
        "MARKET_RULES_PROVENANCE_MISMATCH"
    ]
    with pytest.raises(ValidationError):
        changed(ctx, risk_fraction="0.02")
    with pytest.raises(ValidationError):
        changed(ctx.proposal, max_age_seconds=60)


@pytest.mark.parametrize("scenario", ["OFFICIAL", "SENSITIVITY"])
def test_original_financial_examples_exactly_unchanged(scenario):
    import json
    from pathlib import Path

    original = json.loads(
        (
            Path(__file__).resolve().parents[3] / "docs/evidence/risk-013-sizing.json"
        ).read_text(encoding="utf-8")
    )
    previous = original["examples"][scenario]["assessment"]["plan"]
    current = assess(context(scenario), load_policy()).plan.model_dump(mode="json")
    for name, value in previous.items():
        if name in {"context_hash", "authorization_id", "protection"}:
            continue
        assert current[name] == value
    for name, value in previous["protection"].items():
        if name != "plan_id":
            assert current["protection"][name] == value


def test_missing_protective_evidence_is_never_eligible():
    ctx = at_price()
    result = detect_protection(
        identity=ctx.identity,
        plan=ctx.protection,
        quantity=ctx.portfolio.quantity_btc,
        entry_price=ctx.portfolio.average_entry_price,
        observed_price="57000",
        acquired_at=NOW,
        effective_at=NOW,
        agent_status="RUNNING",
        daily_locked=False,
        policy=load_policy(),
    )
    assert result.condition_detected and not result.evidence_valid
    assert not result.eligible and not result.authorized
    assert "PROTECTIVE_EVIDENCE_UNVERIFIED" in result.rejection_codes


def test_real_protective_price_never_becomes_eligible_from_arbitrary_text():
    ctx = at_price()
    ctx = changed(
        ctx,
        quote=changed(
            ctx.quote,
            source="MEXC_TICKER",
            freshness_evidence="arbitrary claimed approval",
        ),
    )
    result = independent(ctx)
    assert result.reason == "STOP_LOSS" and not result.eligible
    assert "OPERATIONAL_FRESHNESS_UNAPPROVED" in result.rejection_codes


def test_wrong_or_future_reference_is_not_carried_as_verified_current_state():
    ctx = held()
    from uuid import UUID

    for daily in (
        changed(ctx.daily, identity=changed(ctx.identity, session_id=UUID(int=88))),
        changed(ctx.daily, observed_at=NOW + timedelta(days=1)),
    ):
        result = observe_finances(financial(changed(ctx, daily=daily)), load_policy())
        assert not result.observation_valid and result.daily_state is None
        assert not result.daily_state_updated
