"""Verify real persisted predecessors before any historical financial commit."""

from datetime import datetime
from decimal import Decimal, localcontext
from functools import lru_cache

from app.replay.config import canonical, fingerprint, strict_json
from app.replay.data import synthetic_candles
from app.replay.history import HISTORY_KEYS, History
from app.risk.config import ARITHMETIC
from app.trading.accounting import movement, stringify

D = Decimal


@lru_cache(maxsize=6)
def authorized_rows(fixture):
    return tuple(
        canonical(c.model_dump(mode="json")) for c in synthetic_candles(fixture)
    )


def validate_commit(old, state, phase):
    from app.replay.broker import NativePlanInput, financial_guard, validate_position
    from app.replay.contracts import ReplayPlan, ReplayProtection
    from app.risk.config import load_policy
    from app.risk.engine import diagnostic_plan

    before = old["state"]
    for key in HISTORY_KEYS:
        prior = before[key]
        current = state.get(key)
        if not isinstance(current, History) or (
            current.store.id,
            current.combination,
            current.kind,
            current.count,
            current.head,
        ) != (prior.store.id, prior.combination, prior.kind, prior.count, prior.head):
            raise ValueError("Historical stream identity or cursor changed")
    if state["identity"] != before["identity"] or state["control"] != before["control"]:
        raise ValueError("Financial identity/control changed without evidence")
    if phase != "DAY_READY":
        if state["daily_reference"] != before["daily_reference"] or (
            before["daily_locked"] and not state["daily_locked"]
        ):
            raise ValueError("Daily reference or lock was reset")
        if old["phase"] not in (
            "DAY_READY",
            "CONTEXT_PREPARED",
            "PREDICTION_STARTED",
            "PREDICTION_PERSISTED",
        ) and fingerprint(before["decision"]) != fingerprint(state["decision"]):
            raise ValueError("Committed decision changed")
    else:
        expected = D(before["cash"]) + D(before["quantity"]) * D(
            before["candle"]["close"]
        )
        if D(state["daily_reference"]) != expected or state["daily_locked"]:
            raise ValueError("Unverified new UTC daily reference")
    store = before["receipts"].store
    rows = store.authorized_rows()
    row = strict_json(rows[state["target_number"] + 20])
    if phase == "CONTEXT_PREPARED":
        from app.market.indicators import build_snapshot
        from app.schemas.market import MarketCandle

        index = state["target_number"] + 20
        expected = build_snapshot(
            [
                MarketCandle.model_validate(strict_json(c))
                for c in rows[index - 21 : index]
            ]
        )
        context = state["context"]
        if (
            context["snapshot"] != expected.model_dump(mode="json")
            or context["identity"] != before["identity"]
            or context["cash"] != before["cash"]
            or context["quantity"] != before["quantity"]
            or datetime.fromisoformat(context["cutoff"])
            != datetime.fromisoformat(row["open_time"])
        ):
            raise ValueError("Context differs from authorized causal window/portfolio")
    if phase == "OPEN_REVEALED" and D(state["opening"]["price"]) != D(row["open"]):
        raise ValueError("Opening not bound to authorized dataset")
    if phase == "CLOSE_REVEALED" and state["candle"] != row:
        raise ValueError("Candle not bound to authorized dataset")
    if phase == "DECISION_COMMITTED" and state["identity"]["strategy"] in (
        "LSTM_REFERENCE",
        "LINEAR_REFERENCE",
    ):
        from app.replay.strategies import reference
        from app.schemas.market import MarketSnapshot

        model = (
            "LINEAR_REFERENCE"
            if state["identity"]["strategy"] == "LINEAR_REFERENCE"
            else "LSTM_ENSEMBLE"
        )
        expected = reference(
            MarketSnapshot.model_validate(before["context"]["snapshot"]),
            D(before["quantity"]),
            D(before["predictions"]["values"][model]),
        )
        if state["decision"]["action"] != expected:
            raise ValueError("Frozen reference action mismatch")
    pending = state["receipts"].pending
    if len(pending) > 1:
        raise ValueError("Multiple movements or same-day reentry in one phase")
    cash, quantity = D(before["cash"]), D(before["quantity"])
    cost = D(before["entry_cost"])
    pnl = D(before.get("realized_pnl", "0"))
    with localcontext(ARITHMETIC):
        for receipt in pending:
            if (
                receipt["origin"]
                not in ("STRATEGY_SIGNAL", "PASSIVE_ENTRY", "STOP_LOSS", "TAKE_PROFIT")
                or receipt["mode"] != "HISTORICAL_REPLAY"
                or receipt["authorization_kind"] != "HISTORICAL_INTERNAL"
                or receipt["provenance"] != state["identity"]["provenance"]
            ):
                raise ValueError("Receipt label cannot authorize an unknown movement")
            if (
                phase not in ("OPEN_RESOLVED", "PROTECTION_RESOLVED")
                or receipt["phase"] != old["phase"]
            ):
                raise ValueError("Financial movement requires committed causal phase")
            if receipt["decision_hash"] != fingerprint(before["decision"]) or receipt[
                "context_fingerprint"
            ] != fingerprint(before["context"]):
                raise ValueError("Receipt decision/context mismatch")
            validate_position(before)
            m = receipt["movement"]
            price = D(m["reference"])
            passive = state["identity"]["strategy"] == "BUY_AND_HOLD"
            if receipt["origin"] == "STRATEGY_SIGNAL" and (
                before["decision"]["action"] != m["side"]
                or (m["side"] == "BUY" and D(before["quantity"]) > 0)
            ):
                raise ValueError("Signal action or position incompatible")
            if state["identity"]["strategy"] == "CASH" or (
                passive
                and (
                    m["side"] != "BUY"
                    or state["target_number"] != 1
                    or len(before["receipts"])
                    or receipt["origin"] != "PASSIVE_ENTRY"
                )
            ):
                raise ValueError("Passive benchmark cannot issue this movement")
            if financial_guard(before, price, passive=passive):
                raise ValueError("Financial restrictions block commit")
            if phase == "OPEN_RESOLVED":
                if price != D(before["opening"]["price"]):
                    raise ValueError("Opening receipt price mismatch")
                if receipt["origin"] in ("STOP_LOSS", "TAKE_PROFIT"):
                    p = before["protection"]
                    condition = (
                        price <= D(p["stop_price"])
                        if receipt["origin"] == "STOP_LOSS"
                        else price >= D(p["target_price"])
                    )
                    if not condition:
                        raise ValueError("Opening protective condition not reached")
            else:
                plan = before["protection"]
                reason = receipt["origin"]
                expected = D(
                    plan["stop_price"]
                    if reason == "STOP_LOSS"
                    else plan["target_price"]
                )
                gap = before.get("opening_protection")
                if (
                    reason not in ("STOP_LOSS", "TAKE_PROFIT")
                    or price != expected
                    or not D(row["low"]) <= price <= D(row["high"])
                    or (gap and gap["blocked"] and gap["reason"] == reason)
                ):
                    raise ValueError("Invalid or consumed protective crossing")
            policy = load_policy()
            computed = movement(
                m["side"],
                D(m["quantity"]),
                price,
                state["identity"]["scenario"],
                policy,
            )
            if state["identity"]["provenance"] == "AUTHENTIC_HISTORICAL_REPLAY":
                from app.replay.broker import market_constraints

                rules = market_constraints(
                    before,
                    datetime.fromisoformat(before["clock"]["execution_effective_time"]),
                )
                size, gross = D(m["quantity"]), D(m["quantity"]) * D(computed["price"])
                if (
                    size < rules.min_quantity
                    or gross < rules.min_notional
                    or (rules.max_notional is not None and gross > rules.max_notional)
                ):
                    raise ValueError("Paper market convention blocks financial commit")
            if stringify(computed) != m:
                raise ValueError("Financial movement altered")
            if m["side"] == "BUY":
                if quantity:
                    raise ValueError("Rebuy forbidden")
                if passive:
                    from app.risk.engine import _down

                    unit = movement(
                        "BUY", D(1), price, state["identity"]["scenario"], policy
                    )["flow"]
                    if D(m["quantity"]) != _down(cash / unit, D("0.000001")):
                        raise ValueError(
                            "Passive benchmark must invest maximum available cash"
                        )
                if not passive:
                    plan, error = diagnostic_plan(
                        NativePlanInput(before, price, "BUY"),
                        policy,
                        ReplayPlan,
                        ReplayProtection,
                    )
                    if error or plan.model_dump(mode="json") != receipt["plan"]:
                        raise ValueError("Risk sizing changed")
                    if (D(before["daily_reference"]) - plan.post_cost_equity) / D(
                        before["daily_reference"]
                    ) >= policy.daily_loss_limit:
                        raise ValueError("BUY costs exceed daily limit")
                cash -= computed["flow"]
                quantity = D(m["quantity"])
                cost = computed["flow"]
            elif m["side"] == "SELL" and quantity == D(m["quantity"]):
                cash += computed["flow"]
                realized = computed["flow"] - cost
                if D(receipt["realized_pnl"]) != realized:
                    raise ValueError("Realized PnL mismatch")
                pnl += realized
                cost = D(0)
                quantity = D(0)
            else:
                raise ValueError("Partial/invalid order")
            point = (
                "POST_PROTECTIVE_FILL"
                if receipt["origin"] in ("STOP_LOSS", "TAKE_PROFIT")
                else "POST_SIGNAL_FILL"
            )
            matching = [
                o
                for o in state["risk_observations"].pending
                if o["point"] == point
                and o.get("receipt_id") == receipt["receipt_id"]
                and D(o["cash"]) == cash
                and D(o["quantity"]) == quantity
            ]
            if not matching:
                raise ValueError("Post-fill financial observation missing")
            equity = cash + quantity * price
            expected_lock = (
                before["daily_locked"]
                or max(D(0), D(before["daily_reference"]) - equity)
                / D(before["daily_reference"])
                >= policy.daily_loss_limit
            )
            if D(matching[-1]["equity"]) != equity or (
                expected_lock
                and not passive
                and (not state["daily_locked"] or not matching[-1]["daily_locked"])
            ):
                raise ValueError("Post-fill equity or immediate lock mismatch")
        if D(state["cash"]) != cash or D(state["quantity"]) != quantity:
            raise ValueError("Unreceipted financial mutation")
        if D(state["entry_cost"]) != cost or D(state.get("realized_pnl", "0")) != pnl:
            raise ValueError("Unreceipted economic cost/PnL mutation")
        validate_position(state)
