"""Internal historical frontier; reuses frozen sizing and accounting equations.

No SimulationAuthorization or LiveAuthorization is issued. The diagnostic plan
remains diagnostic. Only the owning replay phase can commit its financial state.
"""

from datetime import datetime
from decimal import ROUND_FLOOR, Decimal

from app.replay.config import fingerprint
from app.replay.contracts import (
    NativeContext,
    ReplayIdentity,
    ReplayPlan,
    ReplayProtection,
)
from app.risk.config import bounded, bounded_result, load_policy
from app.risk.engine import diagnostic_plan
from app.risk.types import ExecutionQuote, MarketConstraints
from app.schemas.common import Action
from app.trading.accounting import movement, stringify

D = Decimal


def market_constraints(state, effective_at):
    if state["identity"]["provenance"] == "AUTHENTIC_HISTORICAL_REPLAY":
        from app.replay.authentic import config

        return MarketConstraints(
            symbol="BTCUSDT",
            verified=True,
            spot_allowed=True,
            acquired_at=effective_at,
            source=(
                "Approved Paper convention; not observed historical exchange metadata"
            ),
            synthetic=True,
            **config()["market_convention"],
        )
    return MarketConstraints(
        symbol="BTCUSDT",
        verified=True,
        spot_allowed=True,
        acquired_at=effective_at,
        source="SYNTHETIC_TEST no market minimum",
        synthetic=True,
        quantity_step="0.000001",
        min_quantity="0",
        min_notional="0",
        quantity_precision=6,
        money_precision=18,
    )


class NativePlanInput(NativeContext):
    """Native strategy action, not a fabricated LLMProposal or response."""

    def __init__(self, state, price, action):
        policy = load_policy()
        identity = state["identity"]
        typed_identity = ReplayIdentity(
            session_id=identity["session_id"],
            portfolio_id=identity["portfolio_id"],
            mode="HISTORICAL_REPLAY",
            policy_id="risk-v1",
            policy_hash=policy.fingerprint,
            scenario=identity["scenario"],
            strategy=identity["strategy"],
        )
        effective_at = datetime.fromisoformat(
            state["clock"]["execution_effective_time"]
        )
        # Explicit fixture-only convention. Not historical exchangeInfo evidence.
        constraints = market_constraints(state, effective_at)
        evidence = dict(
            identity=identity,
            context=state["context"],
            decision=state["decision"],
            opening=state["opening"],
            cash=state["cash"],
            quantity=state["quantity"],
            phase="OPEN_REVEALED",
            action=action,
        )

        super().__init__(
            identity=typed_identity,
            effective_at=effective_at,
            candle={"candle_date": state["context"]["observed_date"]},
            proposal={"action": Action(action)},
            portfolio={
                "cash": state["cash"],
                "quantity_btc": state["quantity"],
                "equity": D(state["cash"]) + D(state["quantity"]) * price,
                "valuation_price": price,
            },
            quote=ExecutionQuote(
                symbol="BTCUSDT",
                reference_price=price,
                acquired_at=effective_at,
                source="REPLAY"
                if identity["provenance"] == "AUTHENTIC_HISTORICAL_REPLAY"
                else "SYNTHETIC",
            ),
            constraints=constraints,
            evidence_scope="SYNTHETIC_DIAGNOSTIC",
            evidence=evidence,
        )


def validate_position(state):
    """Validate protection before consuming a position, including SELL signals."""
    from app.risk.protection import diagnostic_protection

    for name in ("cash", "quantity", "entry_cost", "daily_reference"):
        if bounded_result(state[name]) < 0:
            raise ValueError("Invalid historical balance")
    if D(state["daily_reference"]) <= 0 or state["control"] not in (
        "RUNNING",
        "PAUSED",
        "STOPPED",
    ):
        raise ValueError("Invalid financial controls")
    if not D(state["quantity"]):
        if D(state["entry_cost"]) or any(
            state.get(k) is not None
            for k in ("entry_price", "position_id", "protection", "entry_evidence")
        ):
            raise ValueError("Empty position contains stale financial evidence")
        return
    from app.risk.engine import _down

    if _down(D(state["quantity"]), D("0.000001")) != D(state["quantity"]):
        raise ValueError("Position violates Paper quantity increment")
    if state["identity"]["strategy"] == "BUY_AND_HOLD":
        return
    identity = state["identity"]
    typed = ReplayIdentity(
        session_id=identity["session_id"],
        portfolio_id=identity["portfolio_id"],
        mode="HISTORICAL_REPLAY",
        policy_id="risk-v1",
        policy_hash=load_policy().fingerprint,
        scenario=identity["scenario"],
        strategy=identity["strategy"],
    )
    plan = ReplayProtection.model_validate(state["protection"])
    if diagnostic_protection(
        plan,
        typed,
        D(state["quantity"]),
        D(state["entry_price"]),
        plan.effective_at,
        load_policy(),
        ReplayProtection,
    ):
        raise ValueError("Invalid protection before financial authorization")


def financial_blocks(state, price, *, passive=False):
    policy = load_policy()
    equity = D(state["cash"]) + D(state["quantity"]) * price
    codes = []
    if state["control"] != "RUNNING":
        codes.append("HUMAN_CONTROL")
    if equity <= 0:
        codes.append("INVALID_EQUITY")
    if not passive and (
        state["daily_locked"]
        or max(D(0), D(state["daily_reference"]) - equity) / D(state["daily_reference"])
        >= policy.daily_loss_limit
    ):
        codes.append("DAILY_LOSS_LIMIT")
    if (
        not passive
        and equity > 0
        and D(state["quantity"]) * price / equity > policy.exposure_limit
    ):
        codes.append("EXPOSURE_LIMIT")
    return codes


def financial_guard(state, price, *, passive=False):
    codes = financial_blocks(state, price, passive=passive)
    return codes[0] if codes else None


def observe(state, price, point, *, opening_phase=False, passive=False):
    policy = load_policy()
    equity = D(state["cash"]) + D(state["quantity"]) * price
    loss = max(D(0), D(state["daily_reference"]) - equity)
    state["daily_locked"] = (
        state["daily_locked"]
        or loss / D(state["daily_reference"]) >= policy.daily_loss_limit
    )
    exposure = D(state["quantity"]) * price / equity if equity > 0 else D(1)
    state["risk_observations"].append(
        dict(
            point=point,
            reference_price=str(price),
            blocking_codes=financial_blocks(state, price, passive=passive),
            control=state["control"],
            equity=str(equity),
            loss=str(loss),
            daily_locked=state["daily_locked"],
            exposure=str(exposure),
            target_date=state["target_date"],
            quantity=state["quantity"],
            cash=state["cash"],
            availability_time=state["clock"]["execution_effective_time"]
            if point == "OPEN" or opening_phase
            else state["clock"]["close_available_at"],
        )
    )
    return financial_guard(state, price, passive=passive)


def execute(state, side, price, origin, phase, passive=False):
    validate_position(state)
    if origin not in ("STRATEGY_SIGNAL", "PASSIVE_ENTRY", "STOP_LOSS", "TAKE_PROFIT"):
        raise ValueError("Unknown financial origin cannot authorize a movement")
    if passive and (
        state["identity"]["strategy"] != "BUY_AND_HOLD"
        or side != "BUY"
        or state["target_number"] != 1
    ):
        raise ValueError("Invalid passive benchmark order")
    if origin in ("STOP_LOSS", "TAKE_PROFIT") and phase == "OPEN_REVEALED":
        plan = state["protection"]
        if plan is None or not (
            price <= D(plan["stop_price"])
            if origin == "STOP_LOSS"
            else price >= D(plan["target_price"])
        ):
            raise ValueError("Opening protective condition not reached")
    if bounded(price) <= 0:
        raise ValueError("Invalid execution reference")
    if block := financial_guard(state, price, passive=passive):
        return block
    policy = load_policy()
    cash, quantity = D(state["cash"]), D(state["quantity"])
    scenario = state["identity"]["scenario"]
    plan = None
    if side == "BUY":
        if quantity:
            raise ValueError("Rebuy forbidden")
        if passive:
            fee = (
                policy.official_fee
                if scenario == "OFFICIAL"
                else policy.sensitivity_fee
            )
            execution = price * (1 + policy.slippage)
            quantity = (
                (cash / (execution * (1 + fee))) / D("0.000001")
            ).to_integral_value(rounding=ROUND_FLOOR) * D("0.000001")
        else:
            plan, error = diagnostic_plan(
                NativePlanInput(state, price, side),
                policy,
                ReplayPlan,
                ReplayProtection,
            )
            if error:
                return error
            if (D(state["daily_reference"]) - plan.post_cost_equity) / D(
                state["daily_reference"]
            ) >= policy.daily_loss_limit:
                return "DAILY_LOSS_LIMIT"
            quantity = plan.quantity
    elif side != "SELL" or not quantity:
        raise ValueError("Invalid financial movement")
    move = movement(side, quantity, price, scenario, policy)
    if state["identity"]["provenance"] == "AUTHENTIC_HISTORICAL_REPLAY":
        rules = market_constraints(
            state, datetime.fromisoformat(state["clock"]["execution_effective_time"])
        )
        gross = quantity * D(move["price"])
        if quantity < rules.min_quantity or gross < rules.min_notional:
            return "BELOW_MARKET_MINIMUM"
        if rules.max_notional is not None and gross > rules.max_notional:
            return "ABOVE_MARKET_MAXIMUM"
    new_cash = cash - move["flow"] if side == "BUY" else cash + move["flow"]
    if new_cash < 0 or quantity <= 0:
        raise ValueError("Negative balance or zero quantity forbidden")
    decision = state["decision"]
    receipt = dict(
        receipt_id=fingerprint(
            dict(identity=state["identity"], target=state["target_date"], origin=origin)
        ),
        origin=origin,
        phase=phase,
        target_date=state["target_date"],
        movement=stringify(move),
        decision_hash=fingerprint(decision),
        position_id=state["position_id"],
        provenance=state["identity"]["provenance"],
        authorization_kind="HISTORICAL_INTERNAL",
        mode="HISTORICAL_REPLAY",
        context_fingerprint=fingerprint(state["context"]),
        plan=None if plan is None else plan.model_dump(mode="json"),
    )
    if any(r["receipt_id"] == receipt["receipt_id"] for r in state["receipts"]):
        raise ValueError("Duplicate financial receipt")
    state["cash"] = str(new_cash)
    if side == "BUY":
        state["quantity"] = str(quantity)
        state["entry_cost"] = str(move["flow"])
        state["entry_price"] = str(move["price"])
        state["position_id"] = fingerprint(
            dict(receipt_id=receipt["receipt_id"], kind="position")
        )
        receipt["position_id"] = state["position_id"]
        state["entry_target"] = state["target_date"]
        state["entry_evidence"] = dict(
            position_id=state["position_id"],
            receipt_id=receipt["receipt_id"],
            decision_hash=fingerprint(decision),
            opening_hash=fingerprint(state["opening"]),
            phase="OPEN_RESOLVED",
        )
        state["protection"] = (
            None if plan is None else plan.protection.model_dump(mode="json")
        )
    else:
        pnl = move["flow"] - D(state["entry_cost"])
        receipt["realized_pnl"] = str(pnl)
        state["closed_pnls"].append(str(pnl))
        state["quantity"], state["entry_cost"] = "0", "0"
        state["entry_price"] = state["position_id"] = state["protection"] = None
        state["entry_evidence"] = None
    state["receipts"].append(receipt)
    if side == "SELL":
        state["realized_pnl"] = str(D(state.get("realized_pnl", "0")) + pnl)
    observe(
        state,
        price,
        "POST_PROTECTIVE_FILL"
        if origin in ("STOP_LOSS", "TAKE_PROFIT")
        else "POST_SIGNAL_FILL",
        opening_phase=phase == "OPEN_REVEALED",
        passive=passive,
    )
    state["risk_observations"][-1].update(
        receipt_id=receipt["receipt_id"], realized_pnl=receipt.get("realized_pnl")
    )
    return None


def protection(state, opening=None, candle=None):
    if not D(state["quantity"]) or state["protection"] is None:
        return False
    validate_position(state)
    plan = state["protection"]
    stop, target = D(plan["stop_price"]), D(plan["target_price"])
    reason = None
    ambiguous = False
    if opening is not None:
        prior = state.get("opening_protection")
        if (
            prior
            and prior["target_date"] == state["target_date"]
            and prior["position_id"] == state["position_id"]
        ):
            return prior["outcome"] == "EXECUTED"
        if opening <= stop:
            reason, price = "STOP_LOSS", opening
        elif opening >= target:
            reason, price = "TAKE_PROFIT", opening
    else:
        # Same-day equality requires the actual persisted opening receipt, decision,
        # quote binding and protection in the predecessor phase. Timestamp alone
        # is never considered entry evidence.
        evidence = state["entry_evidence"]
        receipt_series = state["receipts"]
        entry = (
            receipt_series.lookup(evidence["receipt_id"])
            if evidence and hasattr(receipt_series, "lookup")
            else next(
                (
                    r
                    for r in state["receipts"]
                    if evidence and r["receipt_id"] == evidence["receipt_id"]
                ),
                None,
            )
        )
        if (
            not evidence
            or evidence["position_id"] != state["position_id"]
            or not entry
            or entry["phase"] != "OPEN_REVEALED"
            or entry["movement"]["side"] != "BUY"
            or entry["position_id"] != state["position_id"]
            or D(entry["movement"]["quantity"]) != D(state["quantity"])
            or D(entry["movement"]["price"]) != D(state["entry_price"])
            or entry["decision_hash"] != evidence["decision_hash"]
        ):
            raise ValueError("Full interval ownership unverified")
        if state["entry_target"] == state["target_date"] and (
            evidence["decision_hash"] != fingerprint(state["decision"])
            or evidence["opening_hash"] != fingerprint(state["opening"])
        ):
            raise ValueError("Same-day opening succession unverified")
        prior = state.get("opening_protection")
        blocked_reason = (
            prior["reason"]
            if prior
            and prior["blocked"]
            and prior["position_id"] == state["position_id"]
            and prior["target_date"] == state["target_date"]
            else None
        )
        stop_hit = candle.low <= stop <= candle.high and blocked_reason != "STOP_LOSS"
        target_hit = (
            candle.low <= target <= candle.high and blocked_reason != "TAKE_PROFIT"
        )
        ambiguous = stop_hit and target_hit
        if stop_hit:
            reason, price = "STOP_LOSS", stop
        elif target_hit:
            reason, price = "TAKE_PROFIT", target
    if reason is None:
        return False
    point = "OPEN" if opening is not None else "PROTECTIVE_LEVEL_BEFORE_FILL"
    block = observe(state, price, point)
    event = dict(
        reason=reason,
        price=str(price),
        level=str(stop if reason == "STOP_LOSS" else target),
        ambiguous=ambiguous,
        crossing="OPEN" if opening is not None else "INTRABAR",
        target_date=state["target_date"],
        position_id=state["position_id"],
        available_at=state["clock"]["execution_effective_time"]
        if opening is not None
        else state["clock"]["close_available_at"],
        exact_crossing_time=None,
        blocked=block,
        blocking_codes=financial_blocks(state, price),
        phase="OPEN_REVEALED" if opening is not None else "CLOSE_REVEALED",
        entry_order=state["entry_evidence"]["receipt_id"],
        context_fingerprint=fingerprint(state["context"]),
        outcome="BLOCKED" if block else "EXECUTED",
    )
    state["protections"].append(event)
    if opening is not None:
        state["opening_protection"] = event
    if block:
        return False
    error = execute(
        state,
        "SELL",
        price,
        reason,
        "OPEN_REVEALED" if opening is not None else "CLOSE_REVEALED",
    )
    if error:
        raise ValueError(error)
    return True


def resolve_open(state):
    strategy = state["identity"]["strategy"]
    price = D(state["opening"]["price"])
    if strategy == "CASH":
        state["outcome"] = None  # No fabricated benchmark decision/cycle.
        return
    if strategy == "BUY_AND_HOLD":
        if state["target_number"] == 1:
            execute(state, "BUY", price, "PASSIVE_ENTRY", "OPEN_REVEALED", passive=True)
        state["outcome"] = None
        return
    block = observe(state, price, "OPEN")
    exited = protection(state, opening=price)
    if exited:
        state["outcome"] = "REJECTED"
        state["rejection"] = "PROTECTIVE_EXIT_PRIORITY"
        return
    action = state["decision"]["action"]
    quantity = D(state["quantity"])
    incompatible = (quantity == 0 and action not in ("BUY", "HOLD_CASH")) or (
        quantity > 0 and action not in ("SELL", "HOLD_POSITION")
    )
    if block or incompatible:
        state["outcome"], state["rejection"] = "REJECTED", block or "POSITION_CHANGED"
    elif action.startswith("HOLD"):
        state["outcome"] = "NO_ORDER"
    else:
        error = execute(state, action, price, "STRATEGY_SIGNAL", "OPEN_REVEALED")
        state["outcome"] = "REJECTED" if error else "EXECUTED"
        state["rejection"] = error


def reconcile(state):
    cash, quantity, entry_cost = D(50000), D(0), D(0)
    pnls, ids = [], set()
    policy = load_policy()
    for receipt in state["receipts"]:
        if (
            receipt["receipt_id"] in ids
            or receipt["authorization_kind"] != "HISTORICAL_INTERNAL"
            or receipt["mode"] != "HISTORICAL_REPLAY"
            or receipt["provenance"] != state["identity"]["provenance"]
        ):
            raise ValueError("Invalid historical receipt")
        ids.add(receipt["receipt_id"])
        m = receipt["movement"]
        computed = movement(
            m["side"],
            D(m["quantity"]),
            D(m["reference"]),
            state["identity"]["scenario"],
            policy,
        )
        if stringify(computed) != m:
            raise ValueError("Accounting mismatch")
        if m["side"] == "BUY":
            if quantity:
                raise ValueError("Ledger rebuy")
            cash -= computed["flow"]
            quantity = computed["quantity"]
            entry_cost = computed["flow"]
        else:
            if quantity != computed["quantity"]:
                raise ValueError("Partial/duplicate exit")
            cash += computed["flow"]
            pnls.append(str(computed["flow"] - entry_cost))
            quantity, entry_cost = D(0), D(0)
        if cash < 0:
            raise ValueError("Negative ledger cash")
    if (
        cash != D(state["cash"])
        or quantity != D(state["quantity"])
        or entry_cost != D(state["entry_cost"])
        or pnls != state["closed_pnls"]
    ):
        raise ValueError("Financial reconciliation failed")
    if quantity and state["identity"]["strategy"] != "BUY_AND_HOLD":
        from app.risk.protection import diagnostic_protection

        identity = state["identity"]
        typed_identity = ReplayIdentity(
            session_id=identity["session_id"],
            portfolio_id=identity["portfolio_id"],
            mode="HISTORICAL_REPLAY",
            policy_id="risk-v1",
            policy_hash=policy.fingerprint,
            scenario=identity["scenario"],
            strategy=identity["strategy"],
        )
        plan = ReplayProtection.model_validate(state["protection"])
        if diagnostic_protection(
            plan,
            typed_identity,
            quantity,
            D(state["entry_price"]),
            plan.effective_at,
            policy,
            ReplayProtection,
        ):
            raise ValueError("Position protection mismatch")
    return dict(ok=True, receipts=len(ids))
