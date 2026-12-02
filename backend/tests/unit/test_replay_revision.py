"""017.A.1: financial guarantees, compact persistence, full synthetic audit trail."""

import json
import sqlite3
import subprocess
import sys
from copy import deepcopy
from decimal import Decimal, localcontext

import pytest

import app.replay.checkpoints as checkpoints
from app.replay.broker import execute, observe, protection, resolve_open
from app.replay.checkpoints import Store
from app.replay.config import canonical, fingerprint, load_config, load_revision
from app.replay.data import HistoricalData, synthetic_candles
from app.replay.engine import inspect, run
from app.replay.export import export, results
from app.replay.phases import PhaseProof
from app.risk.config import ARITHMETIC
from tests.unit.test_replay import seeded_state

D = Decimal


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(checkpoints, "ROOT", tmp_path)
    return Store.create()


def position(store, scenario):
    state = seeded_state(store, scenario)
    execute(state, "BUY", D(60000), "STRATEGY_SIGNAL", "OPEN_REVEALED")
    state.update(
        target_number=2,
        target_date="2035-01-23",
        daily_locked=False,
        daily_reference=str(D(state["cash"]) + D(state["quantity"]) * D(60000)),
        opening_protection=None,
    )
    state["decision"] = {"action": "HOLD_POSITION"}
    return state


def candle(opening, high, low, close):
    row = synthetic_candles()[22]
    row.open, row.high, row.low, row.close = map(D, (opening, high, low, close))
    return row


@pytest.mark.parametrize("scenario", ["OFFICIAL", "SENSITIVITY"])
@pytest.mark.parametrize(
    "name,values,control,expected",
    [
        ("TP_allowed", ("70000", "71000", "69000", "70500"), "RUNNING", "TAKE_PROFIT"),
        ("SL_allowed", ("56000", "57000", "55000", "56500"), "RUNNING", "STOP_LOSS"),
        ("TP_exposure", ("300000", "310000", "250000", "280000"), "RUNNING", None),
        ("SL_daily", ("50000", "55000", "45000", "52000"), "RUNNING", None),
        ("TP_human", ("70000", "71000", "63000", "70500"), "STOPPED", None),
        ("TP_opposite", ("300000", "310000", "54000", "60000"), "RUNNING", "STOP_LOSS"),
        ("SL_opposite_locked", ("50000", "70000", "45000", "65000"), "RUNNING", None),
        (
            "both_ambiguous",
            ("60000", "70000", "54000", "60000"),
            "RUNNING",
            "STOP_LOSS",
        ),
    ],
)
def test_gap_conventions(store, scenario, name, values, control, expected):
    with localcontext(ARITHMETIC):
        state = position(store, scenario)
        state["control"] = control
        row = candle(*values)
        state["opening"] = {"price": str(row.open)}
        resolve_open(state)
        at_open = len(state["receipts"])
        protection(state, candle=row)
        receipts = state["receipts"]
        if expected:
            assert len(receipts) == 2 and receipts[-1]["origin"] == expected
            if at_open == 2:
                assert state["rejection"] == "PROTECTIVE_EXIT_PRIORITY"
        else:
            assert len(receipts) == 1 and D(state["quantity"]) > 0
        for receipt in receipts[1:]:
            assert row.low <= D(receipt["movement"]["reference"]) <= row.high
        # Repeated processing cannot execute another crossing of a consumed level.
        before = len(receipts)
        protection(state, candle=row)
        assert len(receipts) == before
        if "exposure" in name:
            assert state["opening_protection"]["blocked"] == "EXPOSURE_LIMIT"
            assert state["opening_protection"]["phase"] == "OPEN_REVEALED"


@pytest.mark.parametrize(
    "scenario,price,reference,expected",
    [
        ("OFFICIAL", "55635.43", "50096.7072", "49090.0495037616"),
        ("SENSITIVITY", "55518.50", "50088.391666545", "49076.472549325523625"),
    ],
)
def test_post_protective_fill_locks_immediately(
    store, scenario, price, reference, expected
):
    with localcontext(ARITHMETIC):
        state = position(store, scenario)
        state["daily_reference"] = reference
        state["opening"] = {"price": price}
        resolve_open(state)
        assert D(state["cash"]) == D(expected) and D(state["quantity"]) == 0
        assert state["daily_locked"] is True
        assert state["risk_observations"][-1]["point"] == "POST_PROTECTIVE_FILL"
        assert D(state["risk_observations"][-1]["equity"]) == D(expected)
        assert (
            state["risk_observations"][-1]["availability_time"]
            == state["clock"]["execution_effective_time"]
        )
        observe(state, D(90000), "CLOSE")
        assert state["daily_locked"] is True


@pytest.mark.parametrize("scenario", ["OFFICIAL", "SENSITIVITY"])
def test_sell_and_buy_cost_boundary(store, scenario):
    with localcontext(ARITHMETIC):
        state = position(store, scenario)
        price = D(60000)
        prior = D(state["cash"]) + D(state["quantity"]) * price
        state["daily_reference"] = str((prior - D(1)) / D(".98"))
        state["decision"] = {"action": "SELL"}
        state["opening"] = {"price": str(price)}
        resolve_open(state)
        assert state["outcome"] == "EXECUTED" and state["daily_locked"] is True
        assert state["risk_observations"][-1]["point"] == "POST_SIGNAL_FILL"
        empty = seeded_state(store, scenario)
        empty["daily_reference"] = str((D(50000) - D(1)) / D(".98"))
        assert (
            execute(empty, "BUY", D(60000), "STRATEGY_SIGNAL", "OPEN_REVEALED")
            == "DAILY_LOSS_LIMIT"
        )
        assert empty["cash"] == "50000" and empty["receipts"] == []


@pytest.mark.parametrize("field", ["identity", "quantity", "entry", "stop", "target"])
def test_invalid_protection_rejected_before_consumption(store, field):
    with localcontext(ARITHMETIC):
        state = position(store, "OFFICIAL")
        if field == "identity":
            state["protection"]["identity"]["scenario"] = "SENSITIVITY"
        elif field == "quantity":
            state["protection"]["quantity"] = "0.1"
        elif field == "entry":
            state["protection"]["entry_price"] = "60000"
        elif field == "stop":
            state["protection"]["stop_price"] = "57000"
        else:
            state["protection"]["target_price"] = "66000"
        before = (state["cash"], state["quantity"], len(state["receipts"]))
        with pytest.raises(ValueError):
            execute(state, "SELL", D(60000), "STRATEGY_SIGNAL", "OPEN_REVEALED")
        assert before == (state["cash"], state["quantity"], len(state["receipts"]))


def test_protection_outside_ohlc_has_no_fill(store):
    with localcontext(ARITHMETIC):
        state = position(store, "OFFICIAL")
        assert (
            protection(state, candle=candle("300000", "310000", "250000", "280000"))
            is False
        )
        assert len(state["receipts"]) == 1


def test_compact_history_and_partial_coverage(store):
    run(store, checkpoint_budget=10)
    report, metrics, _ = results(store)
    row = metrics["LSTM_REFERENCE:OFFICIAL"]
    assert (
        row["expected_days"] == 8
        and row["finalized_days"] == 1
        and row["complete"] is False
    )
    assert row["metrics"] is None
    assert row["predictive"]["LSTM_ENSEMBLE"]["expected"] == 8
    assert len(row["predictive"]["LSTM_ENSEMBLE"]["missing"]) == 7
    assert row["predictive"]["LSTM_ENSEMBLE"]["mae"] is None
    with store.connect() as con:
        compact = json.loads(
            con.execute(
                "SELECT payload FROM journal ORDER BY sequence DESC LIMIT 1"
            ).fetchone()[0]
        )
        assert compact["receipts"]["count"] == 1
        assert (
            "$history" in compact["receipts"] and "pending" not in compact["receipts"]
        )
        assert "$blob" in compact["context"]
    assert report["status"] == "PARTIAL"
    with pytest.raises(ValueError):
        export(store)


def test_partial_after_new_fill_has_no_definitive_financial_metrics(store):
    run(store, checkpoint_budget=7)
    _, metrics, _ = results(store)
    assert metrics["LSTM_REFERENCE:OFFICIAL"]["metrics"] is None
    assert metrics["LSTM_REFERENCE:OFFICIAL"]["finalized_days"] == 0


def test_streaming_export_reconstructs_every_llm_decision(store, monkeypatch):
    run(store)
    monkeypatch.setattr(
        store,
        "events",
        lambda con: (_ for _ in ()).throw(RuntimeError("all history forbidden")),
    )
    directory = export(store)
    contexts = {
        r["record"]["context_id"]: r["record"]["context"]
        for r in map(
            json.loads, (directory / "contexts.jsonl").read_text().splitlines()
        )
    }
    inferences = {
        r["record"]["identity"]: r["record"]
        for r in map(
            json.loads, (directory / "inferences.jsonl").read_text().splitlines()
        )
    }
    tools = list(map(json.loads, (directory / "tools.jsonl").read_text().splitlines()))
    decisions = list(
        map(json.loads, (directory / "decisions.jsonl").read_text().splitlines())
    )
    count = 0
    for row in decisions:
        if row["identity"]["strategy"] != "LLM_AGENT":
            continue
        decision = row["record"]
        inference = inferences[decision["fixture_inference_identity"]]
        assert contexts[inference["context_id"]] == inference["context"]
        assert inference["validated_proposal"]["action"] == decision["action"]
        assert (
            len(
                [
                    t
                    for t in tools
                    if t["record"]["inference_id"] == inference["identity"]
                ]
            )
            == 3
        )
        assert inference["no_authentic_qwen_response"] is True
        count += 1
    assert count == 16
    assert (directory / "attempts.jsonl").stat().st_size > 0
    assert (directory / "failures.jsonl").exists() and (
        directory / "recoveries.jsonl"
    ).exists()


def test_causal_provider_combination_and_context_bindings(store):
    run(store, checkpoint_budget=5)
    with store.connect() as con:
        event = store.latest(con, "LSTM_REFERENCE:OFFICIAL")
    proof = PhaseProof(store, event["combination"], event["event_hash"])
    data = HistoricalData(synthetic_candles())
    correct = event["state"]["identity"]
    assert data.opening(21, proof, identity=correct) == D(60000)
    for identity in (
        None,
        store.identity("LSTM_REFERENCE", "SENSITIVITY"),
        Store.create().identity("LSTM_REFERENCE", "OFFICIAL"),
    ):
        with pytest.raises(ValueError):
            data.opening(21, proof, identity=identity)
    changed = synthetic_candles()
    changed[-1].close += 1
    changed[-1].high += 1
    with pytest.raises(ValueError):
        HistoricalData(changed).opening(21, proof, identity=correct)


def test_financial_commit_rejects_unreceipted_change(store):
    run(store, checkpoint_budget=6)
    with store.lease(), store.connect(write=True) as con:
        event = store.latest(con)
        state = deepcopy(event["state"])
        state["cash"] = "99999"
        with pytest.raises(ValueError):
            store.append(con, event["combination"], 1, "OPEN_RESOLVED", state)
        assert store.latest(con)["event_hash"] == event["event_hash"]


@pytest.mark.parametrize(
    "fixture", ["gaps", "postfill-official", "postfill-sensitivity"]
)
def test_recovery_with_financial_marker_committed(store, fixture):
    target = Store.create(fixture)

    def stop(when, combination, day, phase):
        if when == "after" and day == 2 and phase == "OPEN_RESOLVED":
            raise RuntimeError("lost reply")

    with pytest.raises(RuntimeError):
        run(target, interrupt=stop)
    with target.connect() as con:
        before = target.latest(con, "LSTM_REFERENCE:OFFICIAL")["state"]
    saved = len(before["receipts"])
    result = run(Store(target.id), resume=True, checkpoint_budget=1)
    assert len(result["states"]["LSTM_REFERENCE:OFFICIAL"]["receipts"]) == saved
    _, metrics, _ = results(target)
    assert metrics["LSTM_REFERENCE:OFFICIAL"]["complete"] is False


def test_old_schema_is_preserved_and_rejected(store):
    original = store.manifest_path.read_bytes()
    value = json.loads(original)
    value["schema"] = 1
    store.manifest_path.write_text(canonical(value))
    with pytest.raises(ValueError, match="Incompatible replay schema"):
        Store(store.id).manifest()
    assert store.path.exists()


def test_original_protocol_is_not_replaced():
    assert (
        fingerprint(load_config())
        == "2fc57248cdad6478f8eae5f3f146341e0178a46fa6a6525432d980f078212b6e"
    )
    assert load_revision()["original_fingerprint"] == fingerprint(load_config())


def test_history_tamper_detected_without_loading_payload_list(store):
    run(store, checkpoint_budget=10)
    with sqlite3.connect(store.path) as con:
        con.execute("DROP TRIGGER records_no_update")
        con.execute("UPDATE records SET target=99 WHERE kind='receipts'")
    with pytest.raises(ValueError):
        inspect(Store(store.id))


@pytest.mark.parametrize("origin", ["UNRECOGNIZED", "TAKE_PROFIT"])
def test_label_cannot_authorize_signal_or_protection(store, origin):
    run(store, checkpoint_budget=16)
    with store.lease(), store.connect(write=True) as con:
        event = store.latest(con)
        state = deepcopy(event["state"])
        before = (state["cash"], state["quantity"])
        with pytest.raises(ValueError):
            execute(
                state, "SELL", D(state["opening"]["price"]), origin, "OPEN_REVEALED"
            )
        assert before == (state["cash"], state["quantity"])


def test_passive_benchmarks_do_not_fabricate_inference_attempts(store):
    report = run(store)
    for strategy in ("CASH", "BUY_AND_HOLD"):
        for scenario in ("OFFICIAL", "SENSITIVITY"):
            state = report["states"][strategy + ":" + scenario]
            assert len(state["attempts"]) == 0


@pytest.mark.parametrize(
    "fixture,combination",
    [
        ("gaps", "LSTM_REFERENCE:OFFICIAL"),
        ("postfill-sensitivity", "LSTM_REFERENCE:SENSITIVITY"),
    ],
)
def test_gap_and_post_fill_survive_real_process_restart(store, fixture, combination):
    target = Store.create(fixture)
    prefix = (
        "import sys;from pathlib import Path;import app.replay.checkpoints as c;"
        "c.ROOT=Path(sys.argv[1]);from app.replay.engine import run;"
    )
    crash = (
        prefix + "import os;run(c.Store(sys.argv[2]),interrupt=lambda w,k,n,p: "
        "os._exit(73) if w=='after' and n==2 and p=='OPEN_RESOLVED' "
        f"and k=={combination!r} else None)"
    )
    child = subprocess.run(
        [sys.executable, "-c", crash, str(checkpoints.ROOT), str(target.id)],
        capture_output=True,
        text=True,
    )
    assert child.returncode == 73, child.stderr
    with target.connect() as con:
        before = target.latest(con, combination)["state"]
    resume = prefix + "run(c.Store(sys.argv[2]),resume=True,checkpoint_budget=2)"
    child = subprocess.run(
        [sys.executable, "-c", resume, str(checkpoints.ROOT), str(target.id)],
        capture_output=True,
        text=True,
    )
    assert child.returncode == 0, child.stderr
    with target.connect() as con:
        after = target.latest(con, combination)["state"]
    assert after["cash"] == before["cash"] and after["quantity"] == before["quantity"]
    assert len(after["receipts"]) == len(before["receipts"])
    if fixture == "gaps":
        assert after["opening_protection"]["blocked"] == "EXPOSURE_LIMIT"
        assert D(after["quantity"]) > 0
    else:
        assert after["daily_locked"] is True and D(after["quantity"]) == 0


def test_context_cannot_be_replaced_before_commit(store):
    from app.replay.engine import transition

    run(store, checkpoint_budget=1)
    data = HistoricalData(synthetic_candles())
    view = data.decision(21)
    with store.lease(), store.connect(write=True) as con:
        event = store.latest(con)
        proof = PhaseProof(
            store, event["combination"], event["event_hash"], connection=con
        )
        state = transition(event["state"], "CONTEXT_PREPARED", view, data, 21, proof)
        state["context"]["snapshot"]["close"] = "99999"
        with pytest.raises(ValueError):
            store.append(con, event["combination"], 1, "CONTEXT_PREPARED", state)
        assert store.latest(con)["event_hash"] == event["event_hash"]


def test_recovered_attempt_is_not_a_permanently_failed_daily_cycle(store):
    def stop(when, combination, day, phase):
        if when == "after" and phase == "DECISION_COMMITTED":
            raise RuntimeError("lost reply")

    with pytest.raises(RuntimeError):
        run(store, interrupt=stop)
    run(store, resume=True)
    _, summaries, _ = results(store)
    metrics = summaries["LSTM_REFERENCE:OFFICIAL"]["metrics"]
    assert metrics["failed_attempts"] == metrics["recovered_attempts"] == 1
    assert metrics["failed_cycles"] == 0
