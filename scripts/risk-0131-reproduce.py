"""Reproduce the four reported findings using the fixed, hash-verified 013 ZIP.

Pure synthetic planning only. Imports old sources from ZIP in this fresh process;
does not extract, modify sources, start services or execute trades.
"""

import hashlib
import json
import sys
import zipfile
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT.parent / "btc-trading-agent-review-013.zip"
EXPECTED = "0f9824ccf5ceee36210a416a72746e207821efcc33b3ec4799eef33f177023f9"


def main():
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != EXPECTED:
        raise RuntimeError("Fixed 013 archive hash mismatch")
    sys.path.insert(0, str(ARCHIVE) + "/backend")
    from app.risk.config import RiskPolicy
    from app.risk.engine import assess

    with zipfile.ZipFile(ARCHIVE) as archive:
        policy = RiskPolicy.model_validate(json.loads(archive.read("config/risk.json")))
    sys.path.insert(0, str(ARCHIVE) + "/backend/tests/unit")
    import test_risk

    fixture = vars(test_risk)
    fixture["load_policy"] = lambda: policy
    context, held, changed = (fixture[n] for n in ("context", "held", "changed"))
    now = fixture["NOW"]
    ctx = context()
    identity = changed(ctx.identity, mode="HISTORICAL_REPLAY")
    replay = changed(
        ctx,
        identity=identity,
        state=changed(ctx.state, mode=identity.mode),
        portfolio=changed(ctx.portfolio, mode=identity.mode),
        daily=changed(ctx.daily, identity=identity),
        prediction=changed(ctx.prediction, generated_at=now + timedelta(days=300)),
    )
    ctx = held()
    old = now - timedelta(minutes=10)
    valuation = changed(
        ctx,
        portfolio=changed(
            ctx.portfolio, valuation_price="54000", equity="48800", updated_at=old
        ),
    )
    protective = changed(
        ctx,
        portfolio=changed(
            ctx.portfolio, valuation_price="57000", equity="49400", updated_at=old
        ),
        quote=changed(ctx.quote, reference_price="57000", acquired_at=old),
    )
    real = context()
    real = changed(
        real,
        quote=changed(
            real.quote,
            source="MEXC_TICKER",
            freshness_evidence="arbitrary claimed approval",
        ),
    )
    results = {}
    for name, ctx in (
        ("replay_clock", replay),
        ("old_valuation", valuation),
        ("stale_protection", protective),
        ("arbitrary_freshness", real),
    ):
        result = assess(ctx, policy)
        results[name] = {
            "validation": result.validation.model_dump(mode="json"),
            "daily_state": None
            if result.daily_state is None
            else result.daily_state.model_dump(mode="json"),
            "protective_intent": None
            if result.protective_intent is None
            else result.protective_intent.model_dump(mode="json"),
        }
    if (
        results["replay_clock"]["validation"]["rejection_codes"]
        != ["INVALID_PREDICTION_CONTEXT"]
        or not results["old_valuation"]["daily_state"]["locked"]
        or not results["stale_protection"]["protective_intent"]["eligible"]
        or results["arbitrary_freshness"]["validation"]["result"] != "APPROVED"
    ):
        raise RuntimeError("Reported baseline findings did not reproduce")
    report = {
        "kind": "pure synthetic reproduction of defects in fixed original ZIP 013",
        "baseline_sha256": EXPECTED,
        "all_four_reproduced": True,
        "results": results,
    }
    (ROOT / "docs/evidence/risk-013.1-reproduction.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps({"all_four_reproduced": True}))


if __name__ == "__main__":
    main()
