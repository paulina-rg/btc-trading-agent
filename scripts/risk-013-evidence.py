"""Reproduce small synthetic examples; no broker, network or database access."""

import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def main():
    from app.risk.config import load_policy
    from app.risk.daily import observe_day
    from app.risk.engine import assess

    fixtures = runpy.run_path(str(ROOT / "backend/tests/unit/test_risk.py"))
    context, held = fixtures["context"], fixtures["held"]
    changed, detect = fixtures["changed"], fixtures["detection"]
    now, midnight = fixtures["NOW"], fixtures["MIDNIGHT"]
    policy = load_policy()
    common = {
        "kind": "synthetic diagnostic fixture; no executed or historical trades",
        "policy": policy.model_dump(mode="json"),
        "policy_hash": policy.fingerprint,
        "limitations": [
            "Synthetic quantity lattice and ticker freshness; not verified MEXC rules",
            "Pure transitions/serialization; no operational persistence or execution",
            "No guaranteed maximum loss; no external approval of ADR-014",
        ],
    }
    sizing = {}
    for scenario in ("OFFICIAL", "SENSITIVITY"):
        ctx = context(scenario)
        sizing[scenario] = {
            "inputs": ctx.model_dump(mode="json"),
            "assessment": assess(ctx, policy).model_dump(mode="json"),
        }
    daily = context().daily
    losses = []
    for equity in ("49001", "49000", "48000", "51000"):
        losses.append(observe_day(daily, equity, now, policy).model_dump(mode="json"))
    locked = observe_day(daily, "49000", midnight, policy)
    recovered = observe_day(locked, "50000", now, policy)
    blocked = {}
    for name, ctx in (
        (
            "STOPPED",
            changed(context(), state=changed(context().state, status="STOPPED")),
        ),
        ("PAUSED", changed(context(), state=changed(context().state, status="PAUSED"))),
        (
            "UNVERIFIED_RULES",
            changed(
                context(), constraints=changed(context().constraints, verified=False)
            ),
        ),
        (
            "FRESHNESS_MISSING",
            changed(context(), quote=changed(context().quote, max_age_seconds=None)),
        ),
        ("DUPLICATE", changed(context(), duplicate_cycle=True)),
    ):
        blocked[name] = assess(ctx, policy).model_dump(mode="json")
    ctx = held()
    protections = {}
    for status, lock in (
        ("RUNNING", False),
        ("RUNNING", True),
        ("STOPPED", False),
        ("PAUSED", False),
    ):
        key = status + ("_DAILY_LOCK" if lock else "")
        protections[key] = detect(
            ctx, ctx.protection.stop_price, status=status, locked=lock
        ).model_dump(mode="json")
    reports = {
        "sizing": sizing,
        "limits": {
            "daily_thresholds": losses,
            "recovery_lock_retained": recovered.model_dump(mode="json"),
            "blocked_cases": blocked,
        },
        "protections": protections,
    }
    for name, examples in reports.items():
        (ROOT / f"docs/evidence/risk-013-{name}.json").write_text(
            json.dumps({**common, "examples": examples}, indent=2), encoding="utf-8"
        )
    print(json.dumps({"policy_hash": policy.fingerprint, "reports": list(reports)}))


if __name__ == "__main__":
    main()
