"""Reproducible synthetic accounting examples; no operational database or network."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [
    str(ROOT / "backend"),
    str(ROOT / "backend/tests"),
    str(ROOT / "backend/tests/integration"),
]

from app.trading.boundary import controlled_simulation
from paper_fixtures import MIDNIGHT, NOW, context
from test_paper_broker import buy, observation


def main():
    examples = []
    for scenario in ("OFFICIAL", "SENSITIVITY"):
        with controlled_simulation() as boundary:
            broker, ctx = boundary.broker(), context(scenario)
            initial = broker.initialize(ctx.identity, MIDNIGHT)
            broker.set_status(ctx.identity, "RUNNING", NOW)
            request, entry = buy(broker, ctx)
            opened = broker.inspect(ctx.identity)
            recovered = boundary.broker()
            same = recovered.signal(request)
            recovered_open = recovered.inspect(ctx.identity)
            exit_request = observation(recovered, ctx, "64832.4")
            exit_result = recovered.protect(exit_request)
            examples.append(
                {
                    "provenance": "SYNTHETIC_DIAGNOSTIC",
                    "identity": ctx.identity.model_dump(mode="json"),
                    "initial": initial.model_dump(mode="json"),
                    "buy": entry,
                    "opened": opened,
                    "recovered_protection_equal": recovered_open["protection"]
                    == opened["protection"],
                    "retry_recovers_identical_result": same == entry,
                    "sell": exit_result,
                    "final": recovered.inspect(ctx.identity),
                    "reconciliation": recovered.reconcile(ctx.identity),
                }
            )
    evidence = ROOT / "docs/evidence"
    protective_examples = []
    for price in ("57628.8", "57000", "55000"):
        with controlled_simulation() as boundary:
            broker, ctx = boundary.broker(), context()
            broker.initialize(ctx.identity, MIDNIGHT)
            broker.set_status(ctx.identity, "RUNNING", NOW)
            buy(broker, ctx)
            before = broker.inspect(ctx.identity)
            result = broker.protect(observation(broker, ctx, price))
            protective_examples.append(
                {
                    "provenance": "SYNTHETIC_DIAGNOSTIC",
                    "reference_price": price,
                    "before": before,
                    "result": result,
                    "after": broker.inspect(ctx.identity),
                    "reconciliation": broker.reconcile(ctx.identity),
                }
            )
    (evidence / "paper-014-accounting.json").write_text(
        json.dumps(examples, indent=2), encoding="utf-8"
    )
    for name, contents in {
        "protection": [
            {
                "identity": e["identity"],
                "protection": e["opened"]["protection"],
                "exit": e["sell"],
            }
            for e in examples
        ]
        + protective_examples,
        "idempotency": [
            {
                "scenario": e["identity"]["scenario"],
                "request_id": e["buy"]["request_id"],
                "recovered_identical": e["retry_recovers_identical_result"],
            }
            for e in examples
        ],
        "recovery": [
            {
                "identity": e["identity"],
                "recovered_receipt": e["retry_recovers_identical_result"],
                "final": e["final"],
            }
            for e in examples
        ],
        "reconciliation": [
            {"scenario": e["identity"]["scenario"], "result": e["reconciliation"]}
            for e in examples
        ],
    }.items():
        (evidence / f"paper-014-{name}.json").write_text(
            json.dumps(contents, indent=2), encoding="utf-8"
        )
    print("Two controlled scenarios executed, recovered, closed and reconciled.")


if __name__ == "__main__":
    main()
