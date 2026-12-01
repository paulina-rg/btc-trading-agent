"""Reproduce corrected synthetic examples without changing evidence from 013."""

import json
import runpy
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "backend/tests/unit")]


def main():
    from app.risk.config import load_policy
    from app.risk.engine import assess

    fixture = runpy.run_path(str(ROOT / "backend/tests/unit/test_risk_revision.py"))
    context, held, changed = (fixture[n] for n in ("context", "held", "changed"))
    replay, at_price, independent = (
        fixture[n] for n in ("replay", "at_price", "independent")
    )
    now, policy = fixture["NOW"], load_policy()
    common = {
        "kind": "synthetic diagnostic fixtures; no financial execution or backtest",
        "policy_hash": policy.fingerprint,
        "operational_authorization": False,
    }
    ctx = held()
    old = now - timedelta(minutes=10)
    valuation = changed(
        ctx,
        portfolio=changed(
            ctx.portfolio, valuation_price="54000", equity="48800", updated_at=old
        ),
    )
    protective = at_price(acquired_at=old)
    real = context()
    real = changed(
        real,
        quote=changed(
            real.quote,
            source="MEXC_TICKER",
            freshness_evidence="arbitrary claimed approval",
        ),
    )
    reports = {}
    for name, ctx in (
        ("replay_clock", replay()),
        ("old_valuation", valuation),
        ("stale_protection", protective),
        ("arbitrary_freshness", real),
    ):
        reports[name] = {
            "effective_at": ctx.effective_at.isoformat(),
            "prediction_generated_at": ctx.prediction.generated_at.isoformat(),
            "replay_timing": None
            if ctx.replay_timing is None
            else ctx.replay_timing.model_dump(mode="json"),
            "portfolio": ctx.portfolio.model_dump(mode="json"),
            "quote": ctx.quote.model_dump(mode="json"),
            "assessment": assess(ctx, policy).model_dump(mode="json"),
        }
    (ROOT / "docs/evidence/risk-013.1-findings.json").write_text(
        json.dumps({**common, "findings": reports}, indent=2), encoding="utf-8"
    )
    old_sizing = json.loads(
        (ROOT / "docs/evidence/risk-013-sizing.json").read_text(encoding="utf-8")
    )
    financial_keys = (
        "quantity",
        "reference_price",
        "execution_price",
        "gross",
        "commission",
        "slippage_cost",
        "cash_flow",
        "remaining_cash",
        "position_market_value",
        "post_cost_equity",
        "exposure",
        "risk_budget",
        "estimated_loss",
        "estimated_profit",
        "net_reward_risk",
    )
    sizing = {}
    for scenario in ("OFFICIAL", "SENSITIVITY"):
        current = assess(context(scenario), policy).plan.model_dump(mode="json")
        previous = old_sizing["examples"][scenario]["assessment"]["plan"]
        fields = {
            name: {
                "original": previous[name],
                "current": current[name],
                "exactly_equal": previous[name] == current[name],
            }
            for name in financial_keys
        }
        if not all(item["exactly_equal"] for item in fields.values()):
            raise RuntimeError("Original financial amounts changed")
        sizing[scenario] = fields
    (ROOT / "docs/evidence/risk-013.1-sizing.json").write_text(
        json.dumps(
            {**common, "all_financial_fields_exactly_equal": True, "scenarios": sizing},
            indent=2,
        ),
        encoding="utf-8",
    )
    protections = {}
    for price, reason in (("57000", "SL"), ("65000", "TP")):
        ctx = at_price(price)
        for kind, quote in (
            ("valid", ctx.quote),
            ("stale", changed(ctx.quote, acquired_at=old)),
            ("future", changed(ctx.quote, acquired_at=now + timedelta(seconds=1))),
            ("unverified", changed(ctx.quote, freshness_scope=None)),
        ):
            protections[f"{reason}_{kind}"] = independent(
                changed(ctx, quote=quote)
            ).model_dump(mode="json")
    (ROOT / "docs/evidence/risk-013.1-protections.json").write_text(
        json.dumps({**common, "protections": protections}, indent=2), encoding="utf-8"
    )
    print(
        json.dumps(
            {"corrected_findings": list(reports), "financial_examples_unchanged": True}
        )
    )


if __name__ == "__main__":
    main()
