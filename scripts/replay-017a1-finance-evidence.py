"""Reproduce corrected synthetic boundaries without touching the operating DB."""

import json
import sys
from decimal import Decimal, localcontext
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.replay import checkpoints
from app.replay.broker import protection, resolve_open
from app.replay.checkpoints import Store
from app.replay.data import HistoricalData, synthetic_candles
from app.replay.engine import run
from app.replay.export import export, results
from app.replay.phases import PhaseProof
from app.risk.config import ARITHMETIC
from tests.unit.test_replay_revision import candle, position


def main():
    output = {"provenance": "SYNTHETIC_TEST", "cases": []}
    with TemporaryDirectory(dir=ROOT / ".cache", prefix="replay-017a1-finance-") as tmp:
        checkpoints.ROOT = Path(tmp)
        store = Store.create()
        with localcontext(ARITHMETIC):
            for scenario, price, daily in (
                ("OFFICIAL", "55635.43", "50096.7072"),
                ("SENSITIVITY", "55518.50", "50088.391666545"),
            ):
                state = position(store, scenario)
                row = candle("300000", "310000", "250000", "280000")
                state["opening"] = {"price": str(row.open)}
                resolve_open(state)
                protection(state, candle=row)
                assert len(state["receipts"]) == 1
                output["cases"].append(
                    {
                        "case": "blocked_TP_gap",
                        "scenario": scenario,
                        "opening_protection": state["opening_protection"],
                        "quantity_after_full_candle": state["quantity"],
                        "new_sell_receipts": 0,
                        "low": str(row.low),
                        "high": str(row.high),
                    }
                )
                state = position(store, scenario)
                state["daily_reference"] = daily
                state["opening"] = {"price": price}
                before = Decimal(state["cash"]) + Decimal(state["quantity"]) * Decimal(
                    price
                )
                resolve_open(state)
                assert state["daily_locked"] and Decimal(state["quantity"]) == 0
                output["cases"].append(
                    {
                        "case": "post_fill_immediate_lock",
                        "scenario": scenario,
                        "before_equity": str(before),
                        "after_cash": state["cash"],
                        "quantity": state["quantity"],
                        "daily_locked_immediately": state["daily_locked"],
                        "receipt": state["receipts"][-1],
                        "post_fill_observation": state["risk_observations"][-1],
                    }
                )
        partial = Store.create()
        run(partial, checkpoint_budget=7)
        _, summaries, _ = results(partial)
        output["partial_after_fill_before_first_close"] = summaries[
            "LSTM_REFERENCE:OFFICIAL"
        ]
        assert output["partial_after_fill_before_first_close"]["metrics"] is None
        causal = Store.create()
        run(causal, checkpoint_budget=5)
        with causal.connect() as con:
            event = causal.latest(con, "LSTM_REFERENCE:OFFICIAL")
        proof = PhaseProof(causal, event["combination"], event["event_hash"])
        data = HistoricalData(synthetic_candles())
        correct = event["state"]["identity"]
        output["causal_opening_positive"] = str(
            data.opening(21, proof, identity=correct)
        )
        negatives = {}
        changed = synthetic_candles()
        changed[-1].close += 1
        changed[-1].high += 1
        for name, provider, identity in (
            ("missing_identity", data, None),
            (
                "foreign_combination",
                data,
                causal.identity("LSTM_REFERENCE", "SENSITIVITY"),
            ),
            (
                "foreign_experiment",
                data,
                partial.identity("LSTM_REFERENCE", "OFFICIAL"),
            ),
            ("foreign_dataset", HistoricalData(changed), correct),
        ):
            try:
                provider.opening(21, proof, identity=identity)
            except ValueError as exc:
                negatives[name] = str(exc)
            else:
                raise RuntimeError("Causal negative unexpectedly accepted")
        output["causal_negatives_rejected"] = negatives
        recovered = Store.create()

        def stop(when, combination, day, phase):
            if when == "after" and phase == "DECISION_COMMITTED":
                raise RuntimeError("synthetic lost reply")

        try:
            run(recovered, interrupt=stop)
        except RuntimeError as exc:
            assert str(exc) == "synthetic lost reply"
        else:
            raise RuntimeError("Recovery fixture did not interrupt")
        run(Store(recovered.id), resume=True)
        directory = export(recovered)
        _, summaries, _ = results(recovered)
        metrics = summaries["LSTM_REFERENCE:OFFICIAL"]["metrics"]
        assert metrics["failed_attempts"] == metrics["recovered_attempts"] == 1
        assert metrics["failed_cycles"] == 0
        output["recovery_after_committed_decision"] = {
            "failure_export": [
                json.loads(line)
                for line in (directory / "failures.jsonl").read_text().splitlines()
            ],
            "recovery_export": [
                json.loads(line)
                for line in (directory / "recoveries.jsonl").read_text().splitlines()
            ],
            "failed_attempts": metrics["failed_attempts"],
            "recovered_attempts": metrics["recovered_attempts"],
            "failed_daily_cycles": metrics["failed_cycles"],
        }
    (ROOT / "docs/evidence/replay-017a.1-corrected-finance.json").write_text(
        json.dumps(output, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
