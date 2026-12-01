"""Synthetic 014.1 evidence; never rewrites 014 evidence or calls external services."""

import json
import sys
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [
    str(ROOT / "backend"),
    str(ROOT / "backend/tests"),
    str(ROOT / "backend/tests/integration"),
]

from app.db.financial import BrokerClock
from app.db.session import transaction
from app.trading.boundary import controlled_simulation
from paper_fixtures import NOW, context
from test_paper_broker import buy, changed, observation
from test_paper_extended import obs_at, replay
from test_paper_revision import (
    held_context,
    interval,
    reference,
    request,
    start,
)


def save(name, data):
    (ROOT / f"docs/evidence/paper-014.1-{name}.json").write_text(
        json.dumps(data, indent=2), encoding="utf-8"
    )


def main():
    signals, causal, holds, protections, accounting = [], [], [], [], []
    for forecast, sma, action in (
        (0.0005, "60000", "BUY"),
        (0.0006, "59999", "BUY"),
        (0.0005, "60000", "HOLD_CASH"),
    ):
        with controlled_simulation() as b:
            broker = b.broker()
            ctx = reference(context(), forecast, sma, action)
            if action == "HOLD_CASH":
                ctx = changed(ctx, quote=None)
            start(broker, ctx)
            result = broker.signal(request(broker, ctx, "REFERENCE_ADAPTER"))
            signals.append(
                {
                    "forecast": forecast,
                    "close": str(ctx.snapshot.close),
                    "sma20": sma,
                    "supplied_action": action,
                    "origin": "REFERENCE_ADAPTER",
                    "result": result,
                    "state": broker.inspect(ctx.identity),
                }
            )
    for staged in (False, True):
        with controlled_simulation() as b:
            broker = b.broker()
            ctx = changed(context(), decision_at=NOW)
            start(broker, ctx)
            if staged:
                phase = broker.stage_decision(request(broker, changed(ctx, quote=None)))
                req = b.broker().bind_execution(phase, ctx.quote)
            else:
                ctx = changed(
                    ctx,
                    quote=changed(ctx.quote, acquired_at=NOW - timedelta(seconds=30)),
                )
                req = request(broker, ctx)
            result = broker.signal(req)
            causal.append(
                {
                    "backend_phases": staged,
                    "request": req.model_dump(mode="json"),
                    "result": result,
                    "state": b.broker().inspect(ctx.identity),
                }
            )
    for held in (False, True):
        with controlled_simulation() as b:
            broker = b.broker()
            ctx = replay() if held else context(action="HOLD_CASH")
            start(broker, ctx)
            if held:
                ctx = held_context(broker, ctx)
            else:
                ctx = changed(ctx, quote=None)
            before = broker.inspect(ctx.identity)
            req = request(broker, ctx)
            result = broker.signal(req)
            after = broker.inspect(ctx.identity)
            same = b.broker().signal(req)
            holds.append(
                {
                    "position": held,
                    "before": before,
                    "result": result,
                    "after": after,
                    "identical_retry": same == result,
                    "reconciliation": broker.reconcile(ctx.identity),
                }
            )
    for kind in ("LIVE_OHLC", "REPLAY_VALID", "REPLAY_SUPERSEDED", "REPLAY_NO_HIT"):
        with controlled_simulation() as b:
            broker = b.broker()
            ctx = context() if kind == "LIVE_OHLC" else replay()
            start(broker, ctx)
            buy(broker, ctx)
            req = interval(
                broker, ctx, high="61000" if kind == "REPLAY_NO_HIT" else "65000"
            )
            if kind == "REPLAY_SUPERSEDED":
                broker.value(obs_at(broker, ctx, req.effective_at))
                later = req.effective_at + timedelta(hours=1)
                broker.value(obs_at(broker, ctx, later))
                req = changed(
                    req,
                    effective_at=later,
                    observed_at=later,
                    quote=changed(req.quote, acquired_at=later),
                )
            result = broker.protect(req)
            record = {
                "kind": kind,
                "request": req.model_dump(mode="json"),
                "result": result,
                "state": b.broker().inspect(ctx.identity),
            }
            if kind == "REPLAY_NO_HIT":
                record["retry_identical"] = b.broker().protect(req) == result
                record["new_event_same_interval"] = b.broker().protect(
                    changed(req, request_id=uuid4())
                )
                with transaction(broker.engine) as s:
                    clock = s.get(BrokerClock, ctx.identity.portfolio_id)
                    record["recovered_clock"] = {
                        "effective_at": clock.effective_at.isoformat(),
                        "processed_interval_end": clock.processed_interval_end.isoformat(),
                        "revision": clock.revision,
                        "evidence": clock.evidence,
                    }
            protections.append(record)
    for scenario in ("OFFICIAL", "SENSITIVITY"):
        with controlled_simulation() as b:
            broker = b.broker()
            ctx = context(scenario)
            start(broker, ctx)
            _, entry = buy(broker, ctx)
            exit_result = broker.protect(observation(broker, ctx, "64832.4"))
            expected = (
                (
                    "0.205760",
                    "12351.7728",
                    "37648.2272",
                    "49993.8272",
                    "981.471866688",
                    "50981.471866688",
                )
                if scenario == "OFFICIAL"
                else (
                    "0.200897",
                    "12065.876833455",
                    "37934.123166545",
                    "49987.943166545",
                    "945.7364508408657",
                    "50945.7364508408657",
                )
            )
            observed = (
                entry["movement"]["quantity"],
                entry["movement"]["flow"],
                entry["cash"],
                entry["equity"],
                exit_result["realized_pnl"],
                exit_result["equity"],
            )
            if any(
                Decimal(a) != Decimal(e)
                for a, e in zip(observed, expected, strict=True)
            ):
                raise RuntimeError("Frozen accounting changed")
            accounting.append(
                {
                    "scenario": scenario,
                    "buy": entry,
                    "sell": exit_result,
                    "frozen_expected": expected,
                    "exact_match": True,
                    "reconciliation": broker.reconcile(ctx.identity),
                }
            )
    save("signals", signals)
    save("causality", causal)
    save("no-order", holds)
    save("protection", protections)
    save("accounting", accounting)
    print("Produced controlled 014.1 evidence; all frozen accounting examples match.")


if __name__ == "__main__":
    main()
