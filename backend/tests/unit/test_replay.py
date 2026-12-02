"""017.A offline causal, financial, recovery and isolation regressions."""

import json
import sqlite3
import subprocess
import sys
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext
from pathlib import Path
from uuid import uuid4

import pytest

import app.replay.checkpoints as checkpoints
from app.replay.broker import NativePlanInput, execute, observe, protection, reconcile
from app.replay.checkpoints import PHASES, Store
from app.replay.config import PIN, canonical, fingerprint, load_config, strict_json
from app.replay.data import (
    HistoricalData,
    OriginalClose,
    segmented_windows,
    synthetic_candles,
)
from app.replay.engine import initial, inspect, prepare_day, run, transition
from app.replay.export import export, results
from app.replay.forecasting import HistoricalContextAdapter, SyntheticLinearAdapter
from app.replay.metrics import financial, paired, predictive
from app.replay.phases import PhaseProof
from app.replay.strategies import fixture_decision, fixture_prediction
from app.risk.config import ARITHMETIC
from app.risk.engine import diagnostic_plan

D = Decimal


@pytest.fixture(autouse=True)
def experimental_root(tmp_path, monkeypatch):
    monkeypatch.setattr(checkpoints, "ROOT", tmp_path)


@pytest.fixture
def store():
    return Store.create()


def test_configuration_and_partitions():
    config = load_config()
    assert fingerprint(config) == PIN
    tr = config["partitions"]["TR"]
    assert sum(s[2] for s in tr["segments"]) == 2265
    assert tr["calendar_days"] - sum(s[2] for s in tr["excluded_targets"]) == 2265
    assert (
        config["original_pipeline"]["partitions_sha256"]
        == "105b219b2532f2a5b5dcbd12973fb6fe07ef370ca531e606b3ec842cfcb9bb79"
    )
    assert config["execution_authorized"] == "SYNTHETIC_TEST_ONLY"


@pytest.mark.parametrize(
    "raw", ['{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}', '{"x":-Infinity}']
)
def test_strict_json(raw):
    with pytest.raises(ValueError):
        strict_json(raw)


@pytest.mark.parametrize("hours", [8, 48])
def test_original_segment_restart(hours):
    start = datetime(2030, 1, 1, tzinfo=UTC)
    first = [OriginalClose(start + timedelta(days=i), D(100 + i)) for i in range(24)]
    following_start = first[-1].opened_at + timedelta(hours=hours)
    second = [
        OriginalClose(following_start + timedelta(days=i), D(200 + i))
        for i in range(24)
    ]
    windows = list(segmented_windows(first + second))
    assert len(windows) == 6
    assert windows[3][0] == following_start + timedelta(days=21)
    assert windows[3][1][0].opened_at == following_start
    assert all(
        all(b.opened_at - a.opened_at == timedelta(days=1) for a, b in zip(w, w[1:]))
        for _, w in windows
    )
    assert len(list(segmented_windows(second[:21]))) == 0


def test_original_duplicate_rejected():
    row = OriginalClose(datetime(2030, 1, 1, tzinfo=UTC), D(100))
    with pytest.raises(ValueError):
        list(segmented_windows([row, row]))


@pytest.mark.parametrize(
    "previous,new_start,first_target",
    [
        ("2018-08-22T16:00:00+00:00", "2018-08-23T00:00:00+00:00", "2018-09-13"),
        ("2019-03-19T00:00:00+00:00", "2019-03-21T00:00:00+00:00", "2019-04-11"),
    ],
)
def test_reported_discontinuity_dates(previous, new_start, first_target):
    old, new = datetime.fromisoformat(previous), datetime.fromisoformat(new_start)
    rows = [OriginalClose(old - timedelta(days=21 - i), D(100)) for i in range(22)]
    rows += [OriginalClose(new + timedelta(days=i), D(100)) for i in range(22)]
    windows = list(segmented_windows(rows))
    assert windows[-1][0].date().isoformat() == first_target
    assert len(windows) == 2


@pytest.mark.parametrize("change", ["unknown", "capital", "activate_te", "partition"])
def test_arbitrary_protocol_change_rejected(tmp_path, monkeypatch, change):
    import app.replay.config as config_module

    value = load_config()
    if change == "unknown":
        value["unknown"] = 1
    elif change == "capital":
        value["scenarios"]["OFFICIAL"]["capital"] = "100000"
    elif change == "activate_te":
        value["execution_authorized"] = "TE"
    else:
        value["partitions"]["TE"]["first_target"] = "2025-07-10"
    (tmp_path / "config").mkdir()
    (tmp_path / "config/evaluation-v1.json").write_text(canonical(value))
    monkeypatch.setattr(config_module, "ROOT", tmp_path)
    with pytest.raises(ValueError):
        load_config()


def test_window_and_causal_metamorphism():
    rows = synthetic_candles()
    original = HistoricalData(rows).decision(21)
    changed = deepcopy(rows)
    for row in changed[21:]:
        row.open *= 2
        row.close *= 2
        row.high *= 2
        row.low *= 2
        row.volume_base *= 3
    later = HistoricalData(changed).decision(21)
    assert len(original.candles) == 21
    assert original.snapshot == later.snapshot
    assert len(original.snapshot.returns20) == 20
    assert original.snapshot.returns20[-1] == float(D(60000) / D(59900) - 1)
    assert original.snapshot.sma20 == sum(D(58000 + i * 100) for i in range(1, 21)) / 20
    assert fixture_decision(
        original.snapshot, D(0), fixture_prediction("LSTM_ENSEMBLE", 1), 1
    ) == fixture_decision(
        later.snapshot, D(0), fixture_prediction("LSTM_ENSEMBLE", 1), 1
    )
    for method in (HistoricalData(rows).opening, HistoricalData(rows).closing):
        with pytest.raises(ValueError):
            method(21, "DECISION_COMMITTED")


@pytest.mark.parametrize("kind", ["gap", "duplicate", "ohlc", "negative_volume"])
def test_invalid_history(kind):
    rows = synthetic_candles()
    if kind == "gap":
        del rows[4]
    elif kind == "duplicate":
        rows[4] = rows[3]
    elif kind == "ohlc":
        rows[4].high = D(1)
    else:
        rows[4].volume_base = D(-1)
    with pytest.raises(ValueError):
        HistoricalData(rows)


def seeded_state(store, scenario="OFFICIAL"):
    state = prepare_day(
        initial(store.identity("LSTM_REFERENCE", scenario)),
        HistoricalData(synthetic_candles()).decision(21),
        1,
    )
    state["context"] = dict(
        observed_date="2035-01-21", snapshot={}, identity=state["identity"]
    )
    state["decision"] = dict(action="BUY", provenance="SYNTHETIC_TEST")
    state["opening"] = dict(
        price="60000", decision_fingerprint=fingerprint(state["decision"])
    )
    return state


@pytest.mark.parametrize(
    "scenario,quantity,debit,cash",
    [
        ("OFFICIAL", "0.205760", "12351.7728000000", "37648.2272000000"),
        ("SENSITIVITY", "0.200897", "12065.87683345500000", "37934.12316654500000"),
    ],
)
def test_frozen_financial_examples(store, scenario, quantity, debit, cash):
    with localcontext(ARITHMETIC):
        state = seeded_state(store, scenario)
        ctx = NativePlanInput(state, D(60000), "BUY")
        from app.replay.contracts import ReplayPlan, ReplayProtection
        from app.risk.config import load_policy

        plan, error = diagnostic_plan(ctx, load_policy(), ReplayPlan, ReplayProtection)
        assert error is None and plan.diagnostic_only is True
        assert plan.quantity == D(quantity)
        assert plan.cash_flow == D(debit)
        assert plan.remaining_cash == D(cash)
        assert (
            execute(state, "BUY", D(60000), "STRATEGY_SIGNAL", "OPEN_REVEALED") is None
        )
        assert D(state["cash"]) == D(cash)
        assert reconcile(state)["ok"]


@pytest.mark.parametrize("crossing", ["SL", "TP", "BOTH", "GAP_SL", "GAP_TP", "NONE"])
def test_protection_and_same_day_evidence(store, crossing):
    with localcontext(ARITHMETIC):
        state = seeded_state(store)
        execute(state, "BUY", D(60000), "STRATEGY_SIGNAL", "OPEN_REVEALED")
        plan = state["protection"]
        stop, target = D(plan["stop_price"]), D(plan["target_price"])
        if crossing.startswith("GAP"):
            price = stop - 10 if crossing == "GAP_SL" else target + 10
            executed = protection(state, opening=price)
        else:
            candle = synthetic_candles()[21]
            candle.low = stop - 1 if crossing in ("SL", "BOTH") else D(60000)
            candle.high = target + 1 if crossing in ("TP", "BOTH") else D(61000)
            candle.open = candle.close = D(60500)
            executed = protection(state, candle=candle)
        assert executed is (crossing != "NONE")
        if executed:
            expected = (
                "STOP_LOSS" if crossing in ("SL", "BOTH", "GAP_SL") else "TAKE_PROFIT"
            )
            assert state["receipts"][-1]["origin"] == expected
            assert D(state["quantity"]) == 0
            assert state["protections"][-1]["exact_crossing_time"] is None
            assert state["protections"][-1]["ambiguous"] is (crossing == "BOTH")
        assert reconcile(state)["ok"]


def test_same_timestamp_does_not_authorize_interval(store):
    with localcontext(ARITHMETIC):
        state = seeded_state(store)
        execute(state, "BUY", D(60000), "STRATEGY_SIGNAL", "OPEN_REVEALED")
        state["entry_evidence"]["opening_hash"] = "0" * 64
        with pytest.raises(ValueError):
            protection(state, candle=synthetic_candles()[21])


def test_daily_lock_persists_and_blocks_exit(store):
    with localcontext(ARITHMETIC):
        state = seeded_state(store)
        execute(state, "BUY", D(60000), "STRATEGY_SIGNAL", "OPEN_REVEALED")
        assert observe(state, D(50000), "OPEN") == "DAILY_LOSS_LIMIT"
        assert observe(state, D(60000), "OPEN") == "DAILY_LOSS_LIMIT"
        assert protection(state, opening=D(50000)) is False
        assert len(state["receipts"]) == 1


def test_authorized_protective_observation_precedes_close(store):
    with localcontext(ARITHMETIC):
        state = seeded_state(store)
        execute(state, "BUY", D(60000), "STRATEGY_SIGNAL", "OPEN_REVEALED")
        counterfactual = deepcopy(state)
        assert observe(counterfactual, D(54000), "CLOSE") == "DAILY_LOSS_LIMIT"
        candle = synthetic_candles()[21]
        candle.open, candle.high, candle.low, candle.close = map(
            D, (60000, 61000, 53000, 54000)
        )
        assert protection(state, candle=candle) is True
        assert state["daily_locked"] is False
        assert observe(state, candle.close, "CLOSE") is None
        assert D(state["quantity"]) == 0


def test_historical_records_are_not_live_capabilities(store):
    from app.agent.live.broker import LiveAuthorization
    from app.trading.contracts import SimulationAuthorization

    state = seeded_state(store)
    identity = NativePlanInput(state, D(60000), "BUY").identity
    record = dict(
        request_id=str(uuid4()),
        request_hash="0" * 64,
        identity=identity.model_dump(mode="json"),
        context={},
        movement={},
        kind="HISTORICAL_INTERNAL",
    )
    for model in (SimulationAuthorization, LiveAuthorization):
        with pytest.raises(ValueError):
            model.model_validate(record)


def test_linear_identity_is_not_an_operational_enum_extension(store):
    from app.replay.contracts import ReplayIdentity, ReplayPlan, ReplayProtection
    from app.risk.config import load_policy
    from app.risk.types import Identity, OrderPlan
    from app.schemas.common import Strategy

    assert {s.value for s in Strategy} == {
        "LSTM_REFERENCE",
        "LLM_AGENT",
        "BUY_AND_HOLD",
    }
    state = seeded_state(store)
    state["identity"] = store.identity("LINEAR_REFERENCE", "OFFICIAL")
    with localcontext(ARITHMETIC):
        plan, error = diagnostic_plan(
            NativePlanInput(state, D(60000), "BUY"),
            load_policy(),
            ReplayPlan,
            ReplayProtection,
        )
    assert error is None and plan.identity.strategy == "LINEAR_REFERENCE"
    assert plan.protection.identity.strategy == "LINEAR_REFERENCE"
    assert ReplayPlan.model_validate(plan.model_dump()).diagnostic_only is True
    with pytest.raises(ValueError):
        OrderPlan.model_validate(plan.model_dump())
    with pytest.raises(ValueError):
        Identity.model_validate(plan.identity.model_dump())
    with pytest.raises(ValueError):
        ReplayIdentity.model_validate(
            plan.identity.model_dump() | {"mode": "LIVE_PAPER"}
        )


def test_manual_metrics():
    m = financial([50000, 55000, 44000, 52800], [100, -50, 0], 52800, 0, 1, 0, 0)
    assert D(m["observed_return"]) == D(".056")
    assert D(m["maximum_drawdown"]) == D(".2")
    with localcontext(ARITHMETIC):
        assert D(m["win_rate"]) == D(1) / 3
    assert (m["winning"], m["losing"], m["breakeven"]) == (1, 1, 1)
    p = predictive(
        [("a", 1, 0), ("b", -1, -1), ("c", 0, 0)],
        ["a", "b", "c"],
        "ZERO_RETURN",
        "SYNTHETIC_TEST",
    )
    with localcontext(ARITHMETIC):
        assert D(p["mae"]) == D(1) / 3
        assert D(p["directional_accuracy"]) == D(2) / 3
    partial = predictive([("a", 0, 0)], ["a", "b"], "x", "SYNTHETIC_TEST")
    assert partial["mae"] is None and partial["missing"] == ["b"]


@pytest.mark.parametrize(
    "curve,expected",
    [
        ([50000], "0"),
        ([50000, 51000], "0"),
        ([50000, 40000], ".2"),
        ([50000, 50000], "0"),
    ],
)
def test_drawdown_cases(curve, expected):
    m = financial(curve, [], curve[-1], 0, 1, 0, 0)
    assert D(m["maximum_drawdown"]) == D(expected)
    assert m["win_rate"] is None


@pytest.mark.parametrize(
    "rows", [[("a", "NaN", 0)], [("b", 0, 0), ("a", 0, 0)], [("a", 0, 0), ("a", 0, 0)]]
)
def test_invalid_predictive_metrics(rows):
    with pytest.raises(ValueError):
        predictive(rows, ["a", "b"], "x", "SYNTHETIC_TEST")


def test_zero_linear_and_read_only_tools():
    assert fixture_prediction("ZERO_RETURN", 5) == 0
    linear = SyntheticLinearAdapter.fit_synthetic()
    assert abs(linear.predict([0.01] * 20) - 0.01) < 1e-12
    context = dict(
        snapshot={"close": "10"}, cash="50000", quantity="0", entry_price=None
    )
    adapter = HistoricalContextAdapter(context, "BUY")
    first = adapter.call("get_market_snapshot")
    first["close"] = "1"
    assert adapter.call("get_market_snapshot")["close"] == "10"
    with pytest.raises(ValueError):
        adapter.call("execute_order")


def test_matrix_export_idempotence_and_no_final_sale(store):
    report = run(store)
    assert report["status"] == "COMPLETED_SYNTHETIC"
    assert report["checkpoint_count"] == 800
    _, metrics, comparisons = results(store)
    assert len(metrics) == 10 and len(comparisons) == 2
    portfolios = {s["identity"]["portfolio_id"] for s in report["states"].values()}
    assert len(portfolios) == 10
    for scenario in ("OFFICIAL", "SENSITIVITY"):
        cash = report["states"]["CASH:" + scenario]
        assert cash["equity_curve"] == ["50000"] * 9
        assert (
            cash["receipts"]
            == cash["decisions_history"]
            == cash["predictions_history"]
            == []
        )
        bh = report["states"]["BUY_AND_HOLD:" + scenario]
        assert len(bh["receipts"]) == 1 and D(bh["quantity"]) > 0 and D(bh["cash"]) >= 0
        assert metrics["BUY_AND_HOLD:" + scenario]["metrics"]["closed_positions"] == 0
        assert metrics["BUY_AND_HOLD:" + scenario]["metrics"]["win_rate"] is None
    path = export(store)
    before = {p.name: p.read_bytes() for p in path.iterdir()}
    for name, content in before.items():
        if name.endswith(".jsonl"):
            assert all(
                json.loads(line)["provenance"] == "SYNTHETIC_TEST"
                for line in content.decode().splitlines()
            )
        elif name != "comparison.json":
            assert json.loads(content)["provenance"] == "SYNTHETIC_TEST"
    assert all(
        c["additional_authentic_llm_latency_ms"] is None for c in comparisons.values()
    )
    assert export(store) == path
    assert before == {p.name: p.read_bytes() for p in path.iterdir()}
    assert run(store)["checkpoint_count"] == 800
    assert len(inspect(store)["states"]["BUY_AND_HOLD:OFFICIAL"]["receipts"]) == 1


@pytest.mark.parametrize("phase", PHASES[1:])
@pytest.mark.parametrize("when", ["before", "after"])
def test_phase_interruption_recovery(store, phase, when):
    fired = False

    def interrupt(point, combination, number, current):
        nonlocal fired
        if not fired and point == when and current == phase:
            fired = True
            raise RuntimeError("synthetic interruption")

    with pytest.raises(RuntimeError):
        run(store, interrupt=interrupt)
    assert inspect(store)["status"] == "FAILED"
    with pytest.raises(ValueError):
        run(store)
    completed = run(Store(store.id), resume=True, checkpoint_budget=10)
    assert completed["status"] == "PARTIAL"
    assert completed["checkpoint_count"] >= 11
    state = completed["states"]["LSTM_REFERENCE:OFFICIAL"]
    assert state["daily_history"][0]["outcome"] == "EXECUTED"
    buys = [r for r in state["receipts"] if r["movement"]["side"] == "BUY"]
    assert len(buys) == 1
    assert all(reconcile(s)["ok"] for s in completed["states"].values())


@pytest.mark.parametrize(
    "phase,day",
    [
        ("PREDICTION_STARTED", 1),
        ("OPEN_RESOLVED", 1),
        ("PROTECTION_RESOLVED", 3),
        ("OPEN_RESOLVED", 8),
    ],
)
def test_process_restart_and_concurrent_lease(store, phase, day):
    root = str(checkpoints.ROOT)
    prefix = (
        "import sys; from pathlib import Path; "
        "import app.replay.checkpoints as c; c.ROOT=Path(sys.argv[1]); "
    )
    crash = (
        prefix
        + "from app.replay.engine import run; import os; s=c.Store(sys.argv[2]); "
        "run(s,interrupt=lambda w,k,n,p: os._exit(73) "
        f"if w=='after' and p=={phase!r} and n=={day} else None)"
    )
    child = subprocess.run(
        [sys.executable, "-c", crash, root, str(store.id)],
        capture_output=True,
        text=True,
    )
    assert child.returncode == 73, child.stderr
    with pytest.raises(ValueError):
        run(store)
    recover = (
        prefix + "from app.replay.engine import run; "
        "print(run(c.Store(sys.argv[2]),resume=True)['status'])"
    )
    child = subprocess.run(
        [sys.executable, "-c", recover, root, str(store.id)],
        capture_output=True,
        text=True,
    )
    assert child.returncode == 0, child.stderr
    assert "COMPLETED_SYNTHETIC" in child.stdout
    state = inspect(Store(store.id))["states"]["LSTM_REFERENCE:OFFICIAL"]
    assert len({r["receipt_id"] for r in state["receipts"]}) == len(state["receipts"])
    assert sum(r["origin"] == "STOP_LOSS" for r in state["receipts"]) == 1
    assert sum(r["movement"]["side"] == "BUY" for r in state["receipts"]) == 2
    assert sum(r["movement"]["side"] == "SELL" for r in state["receipts"]) == 2
    lease = prefix + "s=c.Store(sys.argv[2]);\nwith s.lease(): print('acquired')"
    with store.lease():
        child = subprocess.run(
            [sys.executable, "-c", lease, root, str(store.id)],
            capture_output=True,
            text=True,
        )
        assert child.returncode != 0 and "already has a writer" in child.stderr


def test_manifest_and_foreign_database_rejected(store):
    original = store.manifest_path.read_text()
    manifest = json.loads(original)
    manifest["provenance"] = "REAL_MARKET"
    store.manifest_path.write_text(canonical(manifest))
    with pytest.raises(ValueError):
        inspect(store)
    store.manifest_path.write_text(original)
    with sqlite3.connect(store.path) as con:
        con.execute("PRAGMA application_id=0")
    with pytest.raises(ValueError):
        inspect(store)


def test_checkpoint_rollback_and_tamper(store):
    view = HistoricalData(synthetic_candles()).decision(21)
    state = prepare_day(initial(store.identity("LSTM_REFERENCE", "OFFICIAL")), view, 1)
    with store.connect(write=True) as con:
        with pytest.raises(ValueError):
            store.append(con, "LSTM_REFERENCE:OFFICIAL", 1, "OPEN_REVEALED", state)
        assert store.events(con) == []
        store.append(con, "LSTM_REFERENCE:OFFICIAL", 1, "DAY_READY", state)
        event = store.latest(con)
        proof = PhaseProof(store, "LSTM_REFERENCE:OFFICIAL", event["event_hash"])
        with pytest.raises(ValueError):
            HistoricalData(synthetic_candles()).opening(21, proof)
        changed = deepcopy(state)
        changed["cash"] = "99999"
        with pytest.raises(ValueError):
            transition(
                changed,
                "CONTEXT_PREPARED",
                view,
                HistoricalData(synthetic_candles()),
                21,
                proof,
            )
    with sqlite3.connect(store.path) as con:
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("UPDATE journal SET payload='{}'")
        con.execute("DROP TRIGGER journal_no_update")
        con.execute("UPDATE journal SET payload='{}'")
    with pytest.raises(ValueError):
        inspect(Store(store.id))


@pytest.mark.parametrize(
    "value",
    [
        "../runtime/agent.sqlite3",
        str(Path("data/runtime/agent.sqlite3")),
        str(uuid4()) + "/../x",
    ],
)
def test_operational_paths_rejected(value):
    with pytest.raises(ValueError):
        Store(value)


def test_cli_rejects_real_activation():
    child = subprocess.run(
        [sys.executable, "-m", "app.replay.cli", "run-real", "--te"],
        capture_output=True,
        text=True,
    )
    assert child.returncode == 2


def test_paired_identity_mismatch():
    a = dict(
        scenario="OFFICIAL",
        dates=["a"],
        provenance="SYNTHETIC_TEST",
        metrics={"observed_return": ".02"},
    )
    b = a | {"metrics": {"observed_return": ".01"}}
    assert D(paired(a, b)["delta_return_percentage_points"]) == 1
    with pytest.raises(ValueError):
        paired(a, b | {"scenario": "SENSITIVITY"})
