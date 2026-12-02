"""Small deterministic synthetic exports, with exact decimal strings."""

from decimal import Decimal, localcontext
from hashlib import sha256

from app.replay.config import SCENARIOS, canonical, strict_json
from app.replay.engine import inspect
from app.replay.metrics import financial, paired, predictive
from app.risk.config import ARITHMETIC, load_policy


def results(store):
    provenance = store.manifest()["provenance"]
    latency_key = (
        "decision_fixture_latency_ms"
        if provenance == "SYNTHETIC_TEST"
        else "decision_latency_ms"
    )
    report = inspect(store)
    policy = load_policy()
    summaries = {}
    expected_dates = [
        strict_json(c)["candle_date"] for c in store.authorized_rows()[21:]
    ]
    target_count = len(expected_dates)
    with localcontext(ARITHMETIC):
        for combination, state in sorted(report["states"].items()):
            history = state["daily_history"]
            finalized_dates = [h["target_date"] for h in history]
            valid_dates = {p["target_date"] for p in state["predictions_history"]}
            if state.get("predictions") and state["predictions"]["values"]:
                valid_dates.add(state["predictions"]["target_date"])
            coverage = dict(
                expected_dates=expected_dates,
                finalized_dates=finalized_dates,
                valid_prediction_dates=sorted(valid_dates),
                missing_prediction_dates=sorted(set(expected_dates) - valid_dates),
                predictions_valid=len(valid_dates),
                predictions_evaluated=len(state["predictions_history"]),
            )
            complete = (
                len(history) == target_count and state["target_number"] == target_count
            )
            if not complete:
                expected = expected_dates
                forecasts = {
                    model: predictive(
                        [
                            (p["target_date"], p["actual_return"], p["values"][model])
                            for p in state["predictions_history"]
                        ],
                        expected,
                        model,
                        provenance,
                    )
                    for model in ("ZERO_RETURN", "LINEAR_REFERENCE", "LSTM_ENSEMBLE")
                }
                summaries[combination] = dict(
                    provenance=provenance,
                    scenario=state["identity"]["scenario"],
                    strategy=state["identity"]["strategy"],
                    dates=[h["target_date"] for h in history],
                    expected_dates=expected,
                    expected_days=target_count,
                    finalized_days=len(history),
                    complete=False,
                    metrics=None,
                    predictive=forecasts,
                    last_finalized_equity=None
                    if not history
                    else history[-1]["equity"],
                    current_financial_state_is_provisional=True,
                    coverage=coverage,
                )
                continue
            fee = (
                policy.official_fee
                if state["identity"]["scenario"] == "OFFICIAL"
                else policy.sensitivity_fee
            )
            metrics = financial(
                state["equity_curve"],
                state["closed_pnls"],
                state["cash"],
                state["quantity"],
                history[-1]["last_close"],
                fee,
                policy.slippage,
            )
            receipts = state["receipts"]
            metrics.update(
                buys=sum(r["movement"]["side"] == "BUY" for r in receipts),
                sells=sum(r["movement"]["side"] == "SELL" for r in receipts),
                commissions=str(
                    sum(
                        (Decimal(r["movement"]["commission"]) for r in receipts),
                        Decimal(0),
                    )
                ),
                slippage_informational=str(
                    sum(
                        (Decimal(r["movement"]["slippage"]) for r in receipts),
                        Decimal(0),
                    )
                ),
                mean_daily_exposure=str(
                    sum(Decimal(h["exposure"]) for h in history) / len(history)
                ),
                fraction_daily_closes_in_market=str(
                    sum(Decimal(Decimal(h["quantity"]) > 0) for h in history)
                    / len(history)
                ),
                rejected=sum(h["outcome"] == "REJECTED" for h in history),
                valid_cycles=sum(
                    h["outcome"] in ("EXECUTED", "NO_ORDER") for h in history
                ),
                failed_attempts=sum(
                    f["combination"] == combination for f in report["failures"]
                ),
                cancelled_cycles=0,
                failed_cycles=sum(h["outcome"] == "FAILED" for h in history),
                recovered_attempts=sum(
                    f["combination"] == combination and f["recovery"] is not None
                    for f in report["failures"]
                ),
                duplicate_cycles=0,
                protective_executions=sum(
                    r["origin"] in ("STOP_LOSS", "TAKE_PROFIT") for r in receipts
                ),
                unrealized_pnl=str(
                    Decimal(state["quantity"]) * Decimal(history[-1]["last_close"])
                    - Decimal(state["entry_cost"])
                ),
                prediction_latency_ms=[
                    p["latency_ms"] for p in state["predictions_history"]
                ],
                decision_fixture_latency_ms=[
                    d[latency_key] for d in state["decisions_history"]
                ],
                cycle_processing_ms=[h["cycle_processing_ms"] for h in history],
                latency_scope="Fixtures; phase sums exclude commits and stopped time",
            )
            if provenance != "SYNTHETIC_TEST":
                metrics["decision_latency_ms"] = metrics.pop(
                    "decision_fixture_latency_ms"
                )
                metrics["latency_scope"] = (
                    "Local processing; phase sums exclude commits and stopped time"
                )
            expected = expected_dates
            forecasts = {}
            for model in ("ZERO_RETURN", "LINEAR_REFERENCE", "LSTM_ENSEMBLE"):
                rows = [
                    (p["target_date"], p["actual_return"], p["values"][model])
                    for p in state["predictions_history"]
                ]
                forecasts[model] = predictive(rows, expected, model, provenance)
            summaries[combination] = dict(
                provenance=provenance,
                scenario=state["identity"]["scenario"],
                dates=expected,
                metrics=metrics,
                predictive=forecasts,
                expected_dates=expected_dates,
                expected_days=target_count,
                finalized_days=len(history),
                complete=complete,
                strategy=state["identity"]["strategy"],
                coverage=coverage,
            )
        comparisons = {}
        for scenario in SCENARIOS:
            left, right = (
                summaries.get(f"{s}:{scenario}")
                for s in ("LLM_AGENT", "LSTM_REFERENCE")
            )
            if left and right and left["complete"] and right["complete"]:
                comparison = paired(left, right)
                a, b = (
                    report["states"][f"{s}:{scenario}"]
                    for s in ("LLM_AGENT", "LSTM_REFERENCE")
                )
                comparison.update(
                    actions_agree=sum(
                        x["action"] == y["action"]
                        for x, y in zip(
                            a["decisions_history"], b["decisions_history"], strict=True
                        )
                    ),
                    actions_disagree=sum(
                        x["action"] != y["action"]
                        for x, y in zip(
                            a["decisions_history"], b["decisions_history"], strict=True
                        )
                    ),
                    financial_states_may_differ=True,
                    identical_context_action_comparison=False,
                    additional_authentic_llm_latency_ms=None,
                    additional_fixture_decision_latency_ms=str(
                        sum(Decimal(d[latency_key]) for d in a["decisions_history"])
                        - sum(Decimal(d[latency_key]) for d in b["decisions_history"])
                    ),
                )
                if provenance != "SYNTHETIC_TEST":
                    comparison["additional_decision_processing_ms"] = comparison.pop(
                        "additional_fixture_decision_latency_ms"
                    )
                    comparison["additional_authentic_llm_latency_ms"] = str(
                        sum(
                            (
                                Decimal(str(r["evidence"]["result"]["total_seconds"]))
                                * 1000
                                for r in a["inferences"]
                            ),
                            Decimal(0),
                        )
                    )
                for key in (
                    "maximum_drawdown",
                    "total_pnl",
                    "commissions",
                    "slippage_informational",
                    "mean_daily_exposure",
                    "buys",
                    "sells",
                    "rejected",
                ):
                    comparison["delta_" + key] = str(
                        Decimal(left["metrics"][key]) - Decimal(right["metrics"][key])
                    )
                comparisons[scenario] = comparison
    return report, summaries, comparisons


def export(store):
    with store.lease():
        return _export_locked(store)


def _export_locked(store):
    """Stream immutable records; no journal payload list or file-sized strings."""
    import os
    from uuid import uuid4

    provenance = store.manifest()["provenance"]
    report, metrics, comparison = results(store)
    if report["status"] not in ("COMPLETED_SYNTHETIC", "COMPLETED_AUTHENTIC"):
        raise ValueError("Export requires a complete reconciled synthetic experiment")
    directory = store.directory / "export"
    if directory.is_symlink():
        raise ValueError("Linked export directory forbidden")
    directory.mkdir(exist_ok=True)
    inventory = {}

    def write(name, lines):
        target = directory / name
        if target.is_symlink():
            raise ValueError("Linked export file forbidden")
        temp = directory / (".export-" + uuid4().hex + ".tmp")
        digest = sha256()
        size = 0
        try:
            with temp.open("xb") as handle:
                for line in lines:
                    raw = (canonical(line) + "\n").encode()
                    handle.write(raw)
                    digest.update(raw)
                    size += len(raw)
                handle.flush()
                os.fsync(handle.fileno())
            if target.exists():
                check = sha256()
                with target.open("rb") as source:
                    for block in iter(lambda: source.read(65536), b""):
                        check.update(block)
                if check.hexdigest() != digest.hexdigest():
                    raise ValueError("Export conflict; no overwrite")
            else:
                temp.rename(target)
            inventory[name] = dict(bytes=size, sha256=digest.hexdigest())
        finally:
            if temp.exists():
                temp.unlink()

    write("manifest.json", [store.manifest()])
    write(
        "metrics.json",
        [
            dict(
                provenance=provenance,
                status=report["status"],
                combinations=metrics,
            )
        ],
    )
    write("comparison.json", [comparison])
    streams = (
        ("predictions", "predictions_history"),
        ("decisions", "decisions_history"),
        ("financial-executions", "receipts"),
        ("daily-equity", "daily_history"),
        ("risk-observations", "risk_observations"),
        ("protections", "protections"),
        ("contexts", "contexts"),
        ("inferences", "inferences"),
        ("tools", "tools"),
        ("attempts", "attempts"),
        ("snapshots", "daily_history"),
    )
    for name, key in streams:
        write(
            name + ".jsonl",
            (
                dict(identity=state["identity"], provenance=provenance, record=row)
                for _, state in sorted(report["states"].items())
                for row in state[key]
            ),
        )
    with store.connect() as con:
        if provenance == "AUTHENTIC_HISTORICAL_REPLAY":
            for table in (
                "inference_attempts",
                "inference_results",
                "inference_errors",
                "inference_resolutions",
                "inference_submissions",
                "inference_retries",
            ):
                write(
                    table.replace("_", "-") + ".jsonl",
                    (
                        dict(provenance=provenance, record=dict(row))
                        for row in con.execute(
                            f"SELECT * FROM {table} ORDER BY identity"
                            + (
                                ",error_id"
                                if table == "inference_errors"
                                else ",retry_id"
                                if table == "inference_retries"
                                else ""
                            )
                        )
                    ),
                )
        write(
            "failures.jsonl",
            (
                dict(provenance=provenance, **dict(row))
                for row in con.execute("SELECT * FROM failures ORDER BY attempt")
            ),
        )
        write(
            "recoveries.jsonl",
            (
                dict(provenance=provenance, **dict(row))
                for row in con.execute("SELECT * FROM recoveries ORDER BY recovery_id")
            ),
        )
        write(
            "events.jsonl",
            (
                {k: v for k, v in event.items() if k not in ("state", "payload")}
                | {"provenance": provenance}
                for event in store.iter_events(con)
            ),
        )
    write("inventory.json", [dict(provenance=provenance, files=dict(inventory))])
    return directory
