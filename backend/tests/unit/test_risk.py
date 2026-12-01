"""Synthetic deterministic financial evidence; no market requests or trades."""

import json
from datetime import UTC, datetime, timedelta
from decimal import ROUND_UP, Context, Decimal, getcontext, localcontext
from fractions import Fraction
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.market.types import SymbolRules, Ticker
from app.risk.config import RiskPolicy, bounded, load_policy, unique_pairs
from app.risk.daily import observe_day, start_day, validate_daily
from app.risk.engine import assess
from app.risk.market import constraints_from_symbol_rules, quote_from_ticker
from app.risk.protection import detect_protection
from app.risk.types import (
    DailyRiskState,
    ExecutionQuote,
    Identity,
    MarketConstraints,
    RiskContext,
)
from app.schemas.common import Action

D = Decimal
NOW = datetime(2026, 11, 30, 1, tzinfo=UTC)
MIDNIGHT = NOW.replace(hour=0)
DAY = (NOW - timedelta(days=1)).date()


def changed(value, **updates):
    return type(value).model_validate({**value.model_dump(), **updates})


def context(scenario="OFFICIAL", action="BUY"):
    policy = load_policy()
    identity = Identity(
        session_id=UUID(int=1),
        portfolio_id=UUID(int=2),
        mode="LIVE_PAPER",
        policy_id="risk-v1",
        policy_hash=policy.fingerprint,
        scenario=scenario,
        strategy="LLM_AGENT",
    )
    return RiskContext(
        identity=identity,
        evidence_scope="SYNTHETIC_DIAGNOSTIC",
        state=dict(
            status="RUNNING",
            mode="LIVE_PAPER",
            portfolio_id=UUID(int=2),
            session_id=UUID(int=1),
            changed_at=MIDNIGHT,
        ),
        portfolio=dict(
            portfolio_id=UUID(int=2),
            mode="LIVE_PAPER",
            strategy="LLM_AGENT",
            base_currency="BTC",
            quote_currency="USDT",
            initial_capital="50000",
            cash="50000",
            quantity_btc="0",
            equity="50000",
            updated_at=NOW,
        ),
        effective_at=NOW,
        decision_at=NOW,
        candle=dict(
            symbol="BTCUSDT",
            interval="1d",
            candle_date=DAY,
            open_time=MIDNIGHT - timedelta(days=1),
            close_time=MIDNIGHT,
            open="60000",
            high="61000",
            low="59000",
            close="60000",
            volume_base="1",
        ),
        snapshot=dict(
            symbol="BTCUSDT",
            candle_date=DAY,
            close="60000",
            returns20=[0.0] * 20,
            sma20="60000",
            sma20_distance=0.0,
            volatility20=0.0,
        ),
        prediction=dict(
            prediction_id=UUID(int=3),
            symbol="BTCUSDT",
            observed_candle_date=DAY,
            target_date=NOW.date(),
            predicted_return=0.0005,
            model_version="synthetic",
            generated_at=MIDNIGHT,
        ),
        proposal=dict(
            action=action, symbol="BTCUSDT", candle_date=DAY, reason="Synthetic"
        ),
        daily=start_day(
            identity, "50000", MIDNIGHT, "synthetic midnight fixture", policy
        ),
        quote=ExecutionQuote(
            symbol="BTCUSDT",
            reference_price="60000",
            acquired_at=NOW,
            source="SYNTHETIC",
            max_age_seconds=60,
            freshness_evidence="synthetic test convention only",
            freshness_scope="SYNTHETIC_DIAGNOSTIC",
        ),
        constraints=MarketConstraints(
            symbol="BTCUSDT",
            verified=True,
            spot_allowed=True,
            acquired_at=NOW,
            source="synthetic quantity lattice; not MEXC",
            synthetic=True,
            quantity_precision=8,
            money_precision=2,
            quantity_step="0.000001",
            min_quantity="0.000001",
            min_notional="1",
            max_notional="4000000",
        ),
    )


def held(scenario="OFFICIAL", action="SELL"):
    ctx = context(scenario)
    plan = assess(ctx, load_policy()).plan
    p = changed(
        ctx.portfolio,
        cash="38000",
        quantity_btc="0.2",
        average_entry_price=plan.execution_price,
        valuation_price="60000",
        equity="50000",
    )
    with localcontext(Context(prec=100)):
        protection = changed(
            plan.protection,
            quantity="0.2",
            estimated_loss=plan.protection.estimated_loss * D("0.2") / plan.quantity,
        )
    return changed(
        ctx,
        portfolio=p,
        protection=protection,
        proposal=changed(ctx.proposal, action=action),
    )


@pytest.mark.parametrize("scenario", ["OFFICIAL", "SENSITIVITY"])
def test_independent_rational_sizing(scenario):
    ctx = context(scenario)
    before = ctx.model_dump(mode="json")
    assessment = assess(ctx, load_policy())
    assert assessment.validation.result == "APPROVED"
    plan = assessment.plan
    # Independent exact rational oracle, without calling financial implementation.
    f = Fraction(0) if scenario == "OFFICIAL" else Fraction(1, 2000)
    buy = Fraction(60000) * Fraction(2001, 2000)
    stop = buy * Fraction(96, 100)
    target = buy * Fraction(108, 100)
    debit = buy * (1 + f)
    loss_unit = debit - stop * Fraction(1999, 2000) * (1 - f)
    raw = Fraction(500) / loss_unit
    steps = raw // Fraction(1, 1000000)
    expected_q = Fraction(steps, 1000000)
    assert Fraction(plan.quantity) == expected_q
    assert Fraction(plan.execution_price) == buy
    assert Fraction(plan.protection.stop_price) == stop
    assert Fraction(plan.protection.target_price) == target
    assert Fraction(plan.cash_flow) == expected_q * debit
    assert Fraction(plan.commission) == expected_q * buy * f
    assert Fraction(plan.estimated_loss) == expected_q * loss_unit
    assert Fraction(plan.estimated_profit) == expected_q * (
        target * Fraction(1999, 2000) * (1 - f) - debit
    )
    assert plan.risk_budget == D(500)
    assert plan.estimated_loss <= 500
    assert plan.exposure <= D("0.5")
    assert plan.remaining_cash == D(50000) - plan.cash_flow
    assert plan.slippage_cost == plan.quantity * D(30)
    assert ctx.model_dump(mode="json") == before
    assert assess(ctx, load_policy()) == assessment


@pytest.mark.parametrize(
    "value",
    [
        True,
        False,
        0.01,
        "NaN",
        "Infinity",
        "-Infinity",
        "1e9999",
        "0." + "1" * 100,
        "1e-1000",
    ],
)
def test_exact_input_rejection(value):
    with pytest.raises(ValueError):
        bounded(value)


@pytest.mark.parametrize(
    "field,value",
    [
        ("risk_fraction", "0.02"),
        ("stop_fraction", "0"),
        ("target_fraction", "0.04"),
        ("policy_id", "risk-v2"),
        ("execution", "REAL"),
        ("shorts", "ALLOWED"),
        ("leverage", "ALLOWED"),
        ("initial_capital", "-1"),
        ("max_positions", True),
        ("official_fee", 0.0),
        ("new_parameter", "1"),
    ],
)
def test_policy_rejects_unapproved(field, value):
    with pytest.raises(ValidationError):
        changed(load_policy(), **{field: value})


def test_policy_complete_immutable_duplicates():
    p = load_policy()
    with pytest.raises(ValidationError):
        p.risk_fraction = D("0.02")
    data = p.model_dump()
    del data["stop_fraction"]
    with pytest.raises(ValidationError):
        RiskPolicy.model_validate(data)
    with pytest.raises(ValueError):
        json.loads('{"a":1,"a":2}', object_pairs_hook=unique_pairs)


@pytest.mark.parametrize(
    "equity,locked",
    [("49001", False), ("49000", True), ("48000", True), ("51000", False), ("0", True)],
)
def test_daily_threshold(equity, locked):
    ctx, p = context(), load_policy()
    state = observe_day(ctx.daily, equity, NOW, p)
    assert state.locked is locked
    assert state.loss == max(0, D(50000) - D(equity))
    assert state.loss_fraction == state.loss / D(50000)
    recovered = observe_day(state, "50000", NOW + timedelta(seconds=1), p)
    assert recovered.locked is locked
    assert DailyRiskState.model_validate_json(recovered.model_dump_json()) == recovered


def test_daily_no_reset_or_implicit_day_reference():
    ctx, p = context(), load_policy()
    locked = observe_day(ctx.daily, "49000", NOW, p)
    with pytest.raises(ValueError):
        validate_daily(changed(locked, locked=False, activated_at=None), p)
    with pytest.raises(ValueError):
        observe_day(locked, "50000", NOW + timedelta(days=1), p)
    with pytest.raises(ValueError):
        observe_day(locked, "50000", MIDNIGHT, p)
    with pytest.raises(ValueError):
        start_day(ctx.identity, "50000", NOW, "not midnight", p)
    with pytest.raises(ValueError):
        start_day(ctx.identity, "0", MIDNIGHT, "invalid", p)


@pytest.mark.parametrize("has_btc", [False, True])
@pytest.mark.parametrize("action", list(Action))
def test_transition_matrix(has_btc, action):
    ctx = held(action=action) if has_btc else context(action=action)
    result = assess(ctx, load_policy())
    allowed = (
        {Action.SELL, Action.HOLD_POSITION}
        if has_btc
        else {Action.BUY, Action.HOLD_CASH}
    )
    if action not in allowed:
        assert result.validation.rejection_codes == ["INCOMPATIBLE_ACTION"]
    elif action in (Action.HOLD_POSITION, Action.HOLD_CASH):
        assert result.validation.result == "NOT_APPLICABLE"
        assert result.plan is None
    else:
        assert result.validation.result == "APPROVED"
        assert result.plan.quantity > 0
        if has_btc:
            assert result.plan.quantity == ctx.portfolio.quantity_btc


@pytest.mark.parametrize("status", ["STOPPED", "PAUSED"])
def test_agent_blocks_all_orders_and_hold(status):
    for ctx in (context(), held(), context(action="HOLD_CASH")):
        result = assess(
            changed(ctx, state=changed(ctx.state, status=status)), load_policy()
        )
        assert result.validation.rejection_codes == ["AGENT_NOT_RUNNING"]
        assert result.plan is None


@pytest.mark.parametrize(
    "change,code",
    [
        ("duplicate", "DUPLICATE_CYCLE"),
        ("daily", "DAILY_REFERENCE_UNVERIFIED"),
        ("quote", "EXECUTION_QUOTE_MISSING"),
        ("freshness", "TICKER_FRESHNESS_UNVERIFIED"),
        ("future_quote", "FUTURE_PRICE"),
        ("stale_quote", "STALE_EXECUTION_QUOTE"),
        ("constraints", "MARKET_RULES_UNVERIFIED"),
        ("unverified", "MARKET_RULES_UNVERIFIED"),
        ("proposal", "INVALID_CONTEXT"),
        ("prediction", "INVALID_PREDICTION_CONTEXT"),
        ("future_decision", "INVALID_CONTEXT"),
        ("zero", "INVALID_PORTFOLIO"),
        ("previous_candle", "STALE_MARKET_DATA"),
        ("future_candle", "STALE_MARKET_DATA"),
        ("old_candle", "STALE_MARKET_DATA"),
        ("other_session", "INVALID_CONTEXT"),
    ],
)
def test_context_rejections(change, code):
    ctx = context()
    updates = {
        "duplicate": lambda: dict(duplicate_cycle=True),
        "daily": lambda: dict(daily=None),
        "quote": lambda: dict(quote=None),
        "freshness": lambda: dict(quote=changed(ctx.quote, max_age_seconds=None)),
        "future_quote": lambda: dict(
            quote=changed(ctx.quote, acquired_at=NOW + timedelta(seconds=1))
        ),
        "stale_quote": lambda: dict(
            quote=changed(ctx.quote, acquired_at=NOW - timedelta(seconds=61))
        ),
        "constraints": lambda: dict(constraints=None),
        "unverified": lambda: dict(
            constraints=changed(ctx.constraints, verified=False)
        ),
        "proposal": lambda: dict(
            proposal=changed(ctx.proposal, candle_date=DAY - timedelta(days=1))
        ),
        "prediction": lambda: dict(
            prediction=changed(ctx.prediction, generated_at=NOW + timedelta(seconds=1))
        ),
        "future_decision": lambda: dict(decision_at=NOW + timedelta(seconds=1)),
        "zero": lambda: dict(portfolio=changed(ctx.portfolio, cash="0", equity="0")),
        "previous_candle": lambda: dict(
            effective_at=MIDNIGHT + timedelta(days=1),
            decision_at=MIDNIGHT + timedelta(days=1),
        ),
        "future_candle": lambda: dict(
            effective_at=MIDNIGHT - timedelta(seconds=1),
            decision_at=MIDNIGHT - timedelta(seconds=1),
            state=changed(ctx.state, changed_at=MIDNIGHT - timedelta(days=2)),
            portfolio=changed(ctx.portfolio, updated_at=MIDNIGHT - timedelta(days=2)),
        ),
        "old_candle": lambda: dict(effective_at=NOW + timedelta(days=2)),
        "other_session": lambda: dict(
            state=changed(ctx.state, session_id=UUID(int=99))
        ),
    }
    result = assess(changed(ctx, **updates[change]()), load_policy())
    assert result.validation.rejection_codes == [code]
    assert result.plan is None
    assert result.validation.authorized_quantity is None


@pytest.mark.parametrize(
    "field", ["session_id", "portfolio_id", "mode", "scenario", "policy_hash"]
)
def test_daily_context_mismatch(field):
    ctx = context()
    value = {
        "session_id": UUID(int=99),
        "portfolio_id": UUID(int=99),
        "mode": "HISTORICAL_REPLAY",
        "scenario": "SENSITIVITY",
        "policy_hash": "0" * 64,
    }[field]
    state = changed(ctx.daily, identity=changed(ctx.identity, **{field: value}))
    assert (
        assess(changed(ctx, daily=state), load_policy()).validation.result == "REJECTED"
    )


@pytest.mark.parametrize(
    "field,value,code",
    [
        ("min_notional", "30000", "MINIMUM_ORDER_NOT_MET"),
        ("min_quantity", "1", "MINIMUM_ORDER_NOT_MET"),
        ("quantity_step", "1", "INVALID_QUANTITY"),
    ],
)
def test_market_minima_never_round_up(field, value, code):
    ctx = context()
    result = assess(
        changed(ctx, constraints=changed(ctx.constraints, **{field: value})),
        load_policy(),
    )
    assert result.validation.rejection_codes == [code]


def test_market_maximum_reduces_candidate_and_exact_minimum():
    ctx = context()
    constrained = changed(ctx.constraints, max_notional="100", min_notional="1")
    result = assess(changed(ctx, constraints=constrained), load_policy())
    assert result.plan.gross <= 100
    assert result.plan.quantity == D("0.001665")
    exact = changed(
        constrained, min_quantity=result.plan.quantity, min_notional=result.plan.gross
    )
    assert (
        assess(changed(ctx, constraints=exact), load_policy()).validation.result
        == "APPROVED"
    )


@pytest.mark.parametrize(
    "updates",
    [
        dict(min_quantity="2", max_quantity="1"),
        dict(min_notional="2", max_notional="1"),
        dict(quantity_step=None),
        dict(money_precision=None),
        dict(spot_allowed=False),
        dict(quantity_step="0.000000001"),
    ],
)
def test_contradictory_rules(updates):
    with pytest.raises(ValidationError):
        changed(context().constraints, **updates)


@pytest.mark.parametrize("scenario", ["OFFICIAL", "SENSITIVITY"])
@pytest.mark.parametrize("capital", ["1", "100", "50000", "1000000"])
@pytest.mark.parametrize("price", ["1", "60000", "1000000"])
def test_systematic_financial_invariants(capital, price, scenario):
    ctx = context(scenario)
    ctx = changed(
        ctx,
        portfolio=changed(ctx.portfolio, cash=capital, equity=capital),
        daily=start_day(ctx.identity, capital, MIDNIGHT, "synthetic", load_policy()),
        quote=changed(ctx.quote, reference_price=price),
    )
    result = assess(ctx, load_policy())
    if result.plan:
        plan = result.plan
        assert plan.estimated_loss <= D(capital) * D("0.01")
        assert plan.cash_flow <= D(capital) * D("0.5")
        assert plan.exposure <= D("0.5")
        assert plan.remaining_cash >= 0
        assert plan.quantity % ctx.constraints.quantity_step == 0
    else:
        assert result.validation.result == "REJECTED"


def detection(ctx, price, **kwargs):
    return detect_protection(
        identity=ctx.identity,
        plan=ctx.protection,
        quantity=ctx.portfolio.quantity_btc,
        entry_price=ctx.portfolio.average_entry_price,
        observed_price=price,
        acquired_at=NOW,
        effective_at=NOW,
        agent_status=kwargs.pop("status", "RUNNING"),
        daily_locked=kwargs.pop("locked", False),
        policy=load_policy(),
        **kwargs,
    )


@pytest.mark.parametrize(
    "offset,expected", [("0", "STOP_LOSS"), ("-1", "STOP_LOSS"), ("1", None)]
)
def test_stop_point(offset, expected):
    ctx = held()
    result = detection(ctx, ctx.protection.stop_price + D(offset))
    assert result.reason == expected
    assert result.authorized is False


@pytest.mark.parametrize(
    "offset,expected", [("0", "TAKE_PROFIT"), ("1", "TAKE_PROFIT"), ("-1", None)]
)
def test_target_point(offset, expected):
    ctx = held()
    assert detection(ctx, ctx.protection.target_price + D(offset)).reason == expected


@pytest.mark.parametrize(
    "status,locked", [("STOPPED", False), ("PAUSED", False), ("RUNNING", True)]
)
def test_detect_but_block_protective_intent(status, locked):
    ctx = held()
    result = detection(ctx, ctx.protection.stop_price, status=status, locked=locked)
    assert result.reason == "STOP_LOSS"
    assert not result.eligible and not result.authorized
    assert "PROTECTIVE_EXIT_BLOCKED" in result.rejection_codes


@pytest.mark.parametrize(
    "kind", ["missing", "identity", "quantity", "entry", "policy", "scenario", "stop"]
)
def test_invalid_protection(kind):
    ctx = held()
    updates = {
        "missing": None,
        "identity": changed(
            ctx.protection, identity=changed(ctx.identity, portfolio_id=UUID(int=99))
        ),
        "quantity": changed(ctx.protection, quantity="0.1"),
        "entry": changed(ctx.protection, entry_price="60000"),
        "policy": changed(
            ctx.protection, identity=changed(ctx.identity, policy_hash="0" * 64)
        ),
        "scenario": changed(
            ctx.protection, identity=changed(ctx.identity, scenario="SENSITIVITY")
        ),
        "stop": changed(ctx.protection, stop_price="50000"),
    }
    result = assess(changed(ctx, protection=updates[kind]), load_policy())
    assert result.validation.result == "REJECTED"
    assert result.plan is None


@pytest.mark.parametrize(
    "opening,reason,gap,crossing",
    [
        ("60000", "STOP_LOSS", False, "INTRABAR"),
        ("50000", "STOP_LOSS", True, "OPEN"),
        ("70000", "TAKE_PROFIT", False, "OPEN"),
    ],
)
def test_ohlc_stop_first_and_open_gaps(opening, reason, gap, crossing):
    ctx = held()
    protection = changed(ctx.protection, effective_at=MIDNIGHT - timedelta(days=2))
    ctx = changed(ctx, protection=protection)
    candle = changed(ctx.candle, open=opening, high="71000", low="49000")
    result = detection(ctx, "60000", candle=candle, position_opened_at=candle.open_time)
    assert (result.reason, result.possible_adverse_gap, result.crossing) == (
        reason,
        gap,
        crossing,
    )
    assert not result.authorized


def test_no_future_ohlc_or_preentry_extremes():
    ctx = held()
    candle = changed(ctx.candle, high="70000", low="50000")
    result = detection(ctx, "60000", candle=candle, position_opened_at=NOW)
    assert not result.eligible
    assert "INCOMPLETE_POSITION_INTERVAL" in result.rejection_codes
    candle = changed(
        candle,
        candle_date=NOW.date(),
        open_time=MIDNIGHT,
        close_time=MIDNIGHT + timedelta(days=1),
    )
    result = detection(ctx, "60000", candle=candle, position_opened_at=MIDNIGHT)
    assert "FUTURE_CANDLE" in result.rejection_codes


def test_daily_loss_includes_unrealized_and_never_authorizes_exit():
    ctx = held()
    p = changed(ctx.portfolio, valuation_price="50000", equity="48000")
    ctx = changed(ctx, portfolio=p, quote=changed(ctx.quote, reference_price="50000"))
    result = assess(ctx, load_policy())
    assert result.validation.rejection_codes == ["DAILY_LOSS_LIMIT"]
    assert result.daily_state.locked
    assert result.protective_intent.reason == "STOP_LOSS"
    assert not result.protective_intent.eligible
    assert result.original_proposal.action == "SELL"


def test_portfolio_coherence_exposure_and_no_partial_close():
    ctx = held()
    assert assess(
        changed(ctx, portfolio=changed(ctx.portfolio, equity="50001")), load_policy()
    ).validation.rejection_codes == ["INVALID_PORTFOLIO"]
    p = changed(ctx.portfolio, cash="1000", equity="13000")
    assert assess(
        changed(
            ctx,
            portfolio=p,
            daily=start_day(
                ctx.identity, "13000", MIDNIGHT, "synthetic", load_policy()
            ),
        ),
        load_policy(),
    ).validation.rejection_codes == ["EXPOSURE_LIMIT"]
    rules = changed(ctx.constraints, max_quantity="0.1")
    result = assess(changed(ctx, constraints=rules), load_policy())
    assert result.validation.rejection_codes == ["MARKET_MAXIMUM_EXCEEDED"]
    rules = changed(ctx.constraints, quantity_step="0.3")
    assert assess(
        changed(ctx, constraints=rules), load_policy()
    ).validation.rejection_codes == ["INVALID_QUANTITY"]


def test_ambient_decimal_context_and_replay_are_identical():
    ctx, policy = context(), load_policy()
    expected = assess(ctx, policy)
    previous = getcontext().copy()
    with localcontext(Context(prec=4, rounding=ROUND_UP)):
        assert assess(ctx, policy) == expected
        assert getcontext().prec == 4
    assert getcontext() == previous or getcontext().prec == previous.prec
    identity = changed(ctx.identity, mode="HISTORICAL_REPLAY")
    replay = changed(
        ctx,
        identity=identity,
        state=changed(ctx.state, mode=identity.mode),
        portfolio=changed(ctx.portfolio, mode=identity.mode),
        daily=changed(ctx.daily, identity=identity),
        replay_timing=dict(data_cutoff=MIDNIGHT, processed_at=NOW + timedelta(days=2)),
        prediction=changed(ctx.prediction, generated_at=NOW + timedelta(days=1)),
    )
    actual = assess(replay, policy)
    assert actual.plan.quantity == expected.plan.quantity
    assert actual.plan.authorization_id != expected.plan.authorization_id


def test_mexc_adapter_does_not_invent_step_or_freshness():
    rules = SymbolRules(
        dict(
            symbol="BTCUSDT",
            baseAsset="BTC",
            quoteAsset="USDT",
            status="1",
            isSpotTradingAllowed=True,
            baseAssetPrecision=8,
            quoteAssetPrecision=2,
            baseSizePrecision=D("0.000001"),
            quoteAmountPrecisionMarket=D(1),
            maxQuoteAmountMarket=D(4000000),
        ),
        NOW,
    )
    converted = constraints_from_symbol_rules(rules)
    assert not converted.verified and converted.quantity_step is None
    assert converted.min_quantity == D("0.000001")
    quote = quote_from_ticker(Ticker(D("60000"), NOW))
    assert quote.max_age_seconds is None


def test_boundary_revalidates_mutations_and_rejects_symbol():
    ctx = context()
    ctx.portfolio.cash = 2.5
    with pytest.raises(ValidationError):
        assess(ctx, load_policy())
    with pytest.raises(ValidationError):
        changed(context().quote, symbol="ETHUSDT")


def test_pure_module_imports_no_execution_dependencies():
    import ast
    from pathlib import Path

    forbidden = {"fastapi", "httpx", "sqlalchemy", "subprocess", "socket", "requests"}
    for path in (Path(__file__).parents[2] / "app/risk").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                assert all(
                    alias.name.split(".")[0] not in forbidden for alias in node.names
                )
            if isinstance(node, ast.ImportFrom):
                assert node.module.split(".")[0] not in forbidden


@pytest.mark.parametrize("price", ["0", "-1", True, 60000.0, "NaN", "Infinity"])
def test_invalid_execution_prices(price):
    with pytest.raises(ValidationError):
        changed(context().quote, reference_price=price)


@pytest.mark.parametrize(
    "field,updates",
    [
        ("portfolio", {"updated_at": NOW + timedelta(seconds=1)}),
        ("portfolio", {"average_entry_price": None}),
        ("portfolio", {"valuation_price": None, "equity": None}),
        ("portfolio", {"valuation_price": "60001", "equity": "50000.2"}),
        ("quote", {"acquired_at": NOW - timedelta(seconds=1)}),
    ],
)
def test_position_valuation_integrity(field, updates):
    ctx = held()
    ctx = changed(ctx, **{field: changed(getattr(ctx, field), **updates)})
    assert assess(ctx, load_policy()).validation.result == "REJECTED"


def test_freshness_inclusive_boundary_and_cash_insufficient_for_minimum():
    ctx = context()
    quote = changed(ctx.quote, acquired_at=NOW - timedelta(seconds=60))
    assert (
        assess(changed(ctx, quote=quote), load_policy()).validation.result == "APPROVED"
    )
    tiny = changed(ctx.portfolio, cash="0.01", equity="0.01")
    ctx = changed(
        ctx,
        portfolio=tiny,
        daily=start_day(ctx.identity, "0.01", MIDNIGHT, "synthetic", load_policy()),
    )
    assert assess(ctx, load_policy()).validation.result == "REJECTED"


def test_protective_intent_does_not_replace_hold_or_invalid_proposal():
    ctx = held(action="HOLD_POSITION")
    ctx = changed(
        ctx,
        portfolio=changed(
            ctx.portfolio, cash="39000", valuation_price="57000", equity="50400"
        ),
        quote=changed(ctx.quote, reference_price="57000"),
    )
    result = assess(ctx, load_policy())
    assert result.validation.result == "NOT_APPLICABLE"
    assert result.original_proposal.action == "HOLD_POSITION"
    assert result.protective_intent.reason == "STOP_LOSS"
    assert not result.protective_intent.authorized and result.plan is None
    invalid = changed(ctx, proposal=changed(ctx.proposal, candle_date=NOW.date()))
    result = assess(invalid, load_policy())
    assert result.validation.result == "REJECTED" and result.plan is None
    assert result.original_proposal == invalid.proposal


@pytest.mark.parametrize("target", [True, False])
def test_completed_ohlc_target_only_and_no_cross(target):
    ctx = held()
    ctx = changed(
        ctx,
        protection=changed(ctx.protection, effective_at=MIDNIGHT - timedelta(days=2)),
    )
    candle = changed(ctx.candle, high="70000" if target else "61000")
    result = detection(ctx, "60000", candle=candle, position_opened_at=candle.open_time)
    assert result.reason == ("TAKE_PROFIT" if target else None)
    assert not result.authorized


def test_daily_forged_loss_future_date_and_policy_rejected():
    ctx, policy = context(), load_policy()
    for state in (
        changed(ctx.daily, loss="1"),
        changed(ctx.daily, observed_at=NOW + timedelta(days=1)),
        changed(ctx.daily, identity=changed(ctx.identity, policy_hash="0" * 64)),
    ):
        with pytest.raises(ValueError):
            validate_daily(state, policy)
    forged = policy.model_copy(update={"daily_loss_limit": D("1")})
    with pytest.raises(ValueError):
        validate_daily(ctx.daily, forged)
