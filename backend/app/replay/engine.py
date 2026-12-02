"""Persistent causal synthetic replay. External clients are never composed."""

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext
from time import perf_counter

from app.replay.broker import observe, protection, reconcile, resolve_open
from app.replay.checkpoints import PHASES, Store
from app.replay.config import SCENARIOS, STRATEGIES, fingerprint, load_config
from app.replay.data import HistoricalData, synthetic_candles
from app.replay.forecasting import HistoricalContextAdapter
from app.replay.phases import PhaseProof
from app.replay.strategies import fixture_decision, fixture_prediction, reference
from app.risk.config import ARITHMETIC
from app.schemas.market import MarketCandle, MarketSnapshot

D = Decimal


def initial(identity):
    return dict(
        identity=identity,
        control="RUNNING",
        cash="50000",
        quantity="0",
        entry_price=None,
        entry_cost="0",
        realized_pnl="0",
        position_id=None,
        entry_evidence=None,
        protection=None,
        entry_target=None,
        receipts=[],
        closed_pnls=[],
        equity_curve=["50000"],
        daily_history=[],
        predictions_history=[],
        decisions_history=[],
        risk_observations=[],
        protections=[],
        contexts=[],
        inferences=[],
        tools=[],
        attempts=[],
    )


def prepare_day(previous, view, number):
    state = deepcopy(previous)
    target = view.cutoff.date()
    snapshot = view.snapshot
    state.update(
        target_number=number,
        target_date=target.isoformat(),
        context=None,
        predictions=None,
        decision=None,
        opening=None,
        candle=None,
        inference_evidence=None,
        proposal_attempt=None,
        outcome=None,
        rejection=None,
        daily_locked=False,
        opening_protection=None,
        phase_processing_ms={},
        daily_reference=str(
            D(state["cash"])
            if D(state["quantity"]) == 0
            else D(state["cash"]) + D(state["quantity"]) * snapshot.close
        ),
        clock=dict(
            observed_date=snapshot.candle_date.isoformat(),
            target_date=target.isoformat(),
            data_cutoff=view.cutoff.isoformat(),
            decision_effective_time=view.cutoff.isoformat(),
            execution_effective_time=view.cutoff.isoformat(),
            close_available_at=(view.cutoff + timedelta(days=1)).isoformat(),
        ),
    )
    return state


def transition(state, phase, view, data, index, proof, composition=None):
    phase_started = perf_counter()
    processing_started_at = datetime.now(UTC).isoformat()
    predecessor = PHASES[PHASES.index(phase) - 1]
    persisted = proof.verify(
        predecessor,
        view.cutoff.date(),
        identity=state["identity"],
        dataset=data.fingerprint,
    )
    if fingerprint(persisted["state"]) != fingerprint(state):
        raise ValueError("Transition differs from persisted predecessor")
    state = deepcopy(state)
    number = state["target_number"]
    strategy = state["identity"]["strategy"]
    if composition is not None and phase in (
        "PREDICTION_PERSISTED",
        "DECISION_COMMITTED",
    ):
        composition.transition(state, phase, view)
    elif phase == "CONTEXT_PREPARED":
        state["context"] = dict(
            snapshot=view.snapshot.model_dump(mode="json"),
            observed_date=view.snapshot.candle_date.isoformat(),
            target_date=state["target_date"],
            cutoff=view.cutoff.isoformat(),
            cash=state["cash"],
            quantity=state["quantity"],
            entry_price=state["entry_price"],
            position_id=state["position_id"],
            reference_equity=state["daily_reference"],
            identity=state["identity"],
            provenance="SYNTHETIC_TEST",
        )
        state["contexts"].append(
            dict(context_id=fingerprint(state["context"]), context=state["context"])
        )
    elif phase == "PREDICTION_STARTED":
        state["attempt"] = dict(
            attempt=1,
            identity=fingerprint(
                dict(
                    context=state["context"],
                    protocol=load_config(),
                    clock=state["clock"],
                )
            ),
            started_at=datetime.now(UTC).isoformat(),
            status="STARTED_SYNTHETIC",
            inference_kind="FIXTURE_SYNTHETIC",
        )
        if strategy in ("CASH", "BUY_AND_HOLD"):
            state["attempt"].update(
                status="NOT_APPLICABLE_PASSIVE", inference_kind="NONE"
            )
        if strategy not in ("CASH", "BUY_AND_HOLD"):
            state["attempts"].append(
                state["attempt"]
                | {
                    "event": "START",
                    "context_id": fingerprint(state["context"]),
                    "target_date": state["target_date"],
                }
            )
    elif phase == "PREDICTION_PERSISTED":
        started = perf_counter()
        # Passive benchmarks never call predictive models.
        values = (
            {}
            if strategy in ("CASH", "BUY_AND_HOLD")
            else {
                model: str(fixture_prediction(model, number))
                for model in ("ZERO_RETURN", "LINEAR_REFERENCE", "LSTM_ENSEMBLE")
            }
        )
        state["predictions"] = dict(
            values=values,
            generated_at=datetime.now(UTC).isoformat(),
            latency_ms=str((perf_counter() - started) * 1000),
            identity=state["attempt"]["identity"],
            provenance="SYNTHETIC_TEST",
            target_date=state["target_date"],
            source="CONTROLLED_PREDICTIONS; not original model output",
        )
        state["attempt"]["status"] = "PERSISTED_SYNTHETIC"
        if strategy in ("CASH", "BUY_AND_HOLD"):
            state["attempt"]["status"] = "NOT_APPLICABLE_PASSIVE"
        if strategy not in ("CASH", "BUY_AND_HOLD"):
            state["attempts"].append(
                state["attempt"]
                | {
                    "event": "PREDICTION_PERSISTED",
                    "prediction_id": fingerprint(state["predictions"]),
                    "target_date": state["target_date"],
                }
            )
        if strategy == "LLM_AGENT":
            state["proposal_attempt"] = dict(
                attempt_id=fingerprint(
                    dict(
                        context=state["context"],
                        prediction=state["predictions"],
                        kind="LLM_FIXTURE",
                    )
                ),
                event="START",
                target_date=state["target_date"],
                context_id=fingerprint(state["context"]),
                recorded_at=datetime.now(UTC).isoformat(),
                provenance="SYNTHETIC_TEST",
            )
            state["attempts"].append(state["proposal_attempt"])
    elif phase == "DECISION_COMMITTED":
        decision_started = perf_counter()
        if strategy in ("CASH", "BUY_AND_HOLD"):
            state["decision"] = None
        else:
            model = (
                "LINEAR_REFERENCE"
                if strategy == "LINEAR_REFERENCE"
                else "LSTM_ENSEMBLE"
            )
            predicted = D(state["predictions"]["values"][model])
            snapshot = MarketSnapshot.model_validate(state["context"]["snapshot"])
            quantity = D(state["quantity"])
            action = reference(snapshot, quantity, predicted)
            state["decision"] = dict(
                action=action,
                source="NATIVE_REFERENCE",
                reference_action=action,
                provenance="SYNTHETIC_TEST",
            )
            if strategy == "LLM_AGENT":
                adapter = HistoricalContextAdapter(state["context"], action)
                tools = {
                    name: adapter.call(name)
                    for name in (
                        "get_market_snapshot",
                        "get_portfolio_state",
                        "get_reference_signal",
                    )
                }
                intended = load_config()["models"]["QWEN3"]
                state["inference_evidence"] = dict(
                    inference_kind="FIXTURE_SYNTHETIC",
                    model="controlled-llm-fixture-v1",
                    model_version="controlled-llm-fixture-v1",
                    options_used={},
                    profile_used=None,
                    intended_profile_identity={
                        "path": intended["profile"],
                        "sha256": intended["profile_sha256"],
                    },
                    intended_future_model=intended,
                    context=state["context"],
                    portfolio_fingerprint=fingerprint(
                        {
                            key: state[key]
                            for key in (
                                "cash",
                                "quantity",
                                "entry_price",
                                "position_id",
                            )
                        }
                    ),
                    tools_and_results=tools,
                    attempt=1,
                    generated_at=datetime.now(UTC).isoformat(),
                    no_authentic_qwen_response=True,
                )
                state["inference_evidence"]["identity"] = fingerprint(
                    state["inference_evidence"]
                )
                proposal = fixture_decision(snapshot, quantity, predicted, number)
                if (
                    set(proposal) != {"action", "provenance", "model"}
                    or proposal["action"]
                    not in ("BUY", "SELL", "HOLD_POSITION", "HOLD_CASH")
                    or proposal["provenance"] != "SYNTHETIC_TEST"
                    or proposal["model"] != "controlled-llm-fixture-v1"
                ):
                    raise ValueError("Invalid synthetic proposal; no fallback")
                state["inference_evidence"].update(
                    validated_proposal=proposal,
                    fixture_latency_ms=str((perf_counter() - decision_started) * 1000),
                )
                state["inference_evidence"].pop("identity")
                state["inference_evidence"]["identity"] = fingerprint(
                    state["inference_evidence"]
                )
                state["decision"].update(proposal)
                state["decision"]["source"] = "FIXTURE_SYNTHETIC"
                state["decision"]["fixture_inference_identity"] = state[
                    "inference_evidence"
                ]["identity"]
                inference = state["inference_evidence"]
                state["inferences"].append(
                    inference
                    | {
                        "target_date": state["target_date"],
                        "context_id": fingerprint(state["context"]),
                        "prediction_id": fingerprint(state["predictions"]),
                        "attempt_id": state["proposal_attempt"]["attempt_id"],
                        "validation": "VALID_SYNTHETIC_PROPOSAL",
                    }
                )
                for name, result in tools.items():
                    state["tools"].append(
                        dict(
                            inference_id=inference["identity"],
                            name=name,
                            arguments={},
                            result=result,
                            target_date=state["target_date"],
                            provenance="SYNTHETIC_TEST",
                        )
                    )
                state["attempts"].append(
                    state["proposal_attempt"]
                    | {
                        "event": "PROPOSAL_PERSISTED",
                        "inference_id": inference["identity"],
                    }
                )
            state["decision"].update(
                context_fingerprint=fingerprint(state["context"]),
                inference_identity=state["predictions"]["identity"],
                recorded_at=datetime.now(UTC).isoformat(),
                decision_fixture_latency_ms=str(
                    (perf_counter() - decision_started) * 1000
                ),
            )
    elif phase == "OPEN_REVEALED":
        state["opening"] = dict(
            price=str(data.opening(index, proof, identity=state["identity"])),
            decision_event_hash=proof.event_hash,
            context_fingerprint=fingerprint(state["context"]),
            decision_fingerprint=fingerprint(state["decision"]),
            target_date=state["target_date"],
            effective_at=state["clock"]["execution_effective_time"],
            provenance="SYNTHETIC_TEST",
        )
    elif phase == "OPEN_RESOLVED":
        if state["opening"]["decision_fingerprint"] != fingerprint(state["decision"]):
            raise ValueError("Decision changed after reveal")
        resolve_open(state)
    elif phase == "CLOSE_REVEALED":
        state["candle"] = data.closing(
            index, proof, identity=state["identity"]
        ).model_dump(mode="json")
    elif phase == "PROTECTION_RESOLVED":
        if strategy not in ("CASH", "BUY_AND_HOLD"):
            protection(state, candle=MarketCandle.model_validate(state["candle"]))
    elif phase == "DAY_FINALIZED":
        candle = MarketCandle.model_validate(state["candle"])
        # All modeled protective fills precede close valuation in causal event order.
        if strategy not in ("CASH", "BUY_AND_HOLD"):
            observe(state, candle.close, "CLOSE")
        equity = D(state["cash"]) + D(state["quantity"]) * candle.close
        state["equity_curve"].append(str(equity))
        state["daily_history"].append(
            dict(
                target_date=state["target_date"],
                cash=state["cash"],
                quantity=state["quantity"],
                position_id=state["position_id"],
                average_entry_price=state["entry_price"],
                entry_cost=state["entry_cost"],
                realized_pnl=state["realized_pnl"],
                last_close=str(candle.close),
                equity=str(equity),
                daily_reference=state["daily_reference"],
                daily_locked=state["daily_locked"],
                exposure=str(D(state["quantity"]) * candle.close / equity),
                outcome=state["outcome"],
                rejection=state["rejection"],
                availability_at=candle.close_time.isoformat(),
            )
        )
        if state["decision"] is not None:
            state["decisions_history"].append(
                dict(target_date=state["target_date"], **state["decision"])
            )
        if state["predictions"]["values"]:
            state["predictions_history"].append(
                state["predictions"]
                | {"actual_return": str(candle.close / view.snapshot.close - 1)}
            )
        state["reconciliation"] = reconcile(state)
    else:
        raise ValueError("Unknown phase")
    if composition is not None:
        composition.label(state, phase)
    state["phase_processing_ms"][phase] = str((perf_counter() - phase_started) * 1000)
    state["processing"] = dict(
        started_at=processing_started_at,
        finished_at=datetime.now(UTC).isoformat(),
        scope="monotonic phase processing, excluding commit and stopped time",
    )
    if phase == "DAY_FINALIZED":
        state["daily_history"][-1]["cycle_processing_ms"] = str(
            sum((D(value) for value in state["phase_processing_ms"].values()), D(0))
        )
    return state


def run(
    store: Store,
    *,
    resume=False,
    interrupt=None,
    checkpoint_budget=None,
    composition=None,
):
    """interrupt is an injected test callback; it cannot enable real data/providers."""
    load_config()
    total = store.manifest()["target_count"]
    if checkpoint_budget is not None and (
        type(checkpoint_budget) is not int or not 1 <= checkpoint_budget <= total * 100
    ):
        raise ValueError("Checkpoint budget must be an integer from 1 to 800")
    committed = 0
    if composition is None:
        if store.manifest()["provenance"] != "SYNTHETIC_TEST":
            raise ValueError("Authentic composition required")
        data = HistoricalData(synthetic_candles(store.manifest()["fixture"]))
    else:
        composition.authorize(store)
        data = composition.data
    with store.lease(), store.connect(write=True) as con, localcontext(ARITHMETIC):
        if composition is not None:
            from app.replay.pause import confirm as confirm_pause
            from app.replay.pause import resume as resume_pauses

            store.manual_recovery = resume
        heads = {}
        event_count = 0
        for entry in store.iter_events(con):
            heads[entry["combination"]] = entry
            event_count += 1
        events = [store.latest(con, key) for key in heads]
        heads = {e["combination"]: e for e in events}
        already_complete = len(heads) == 10 and all(
            e["target"] == total and e["phase"] == "DAY_FINALIZED"
            for e in heads.values()
        )
        if events and not already_complete and not resume:
            raise ValueError("Partial experiment requires explicit synthetic recovery")
        if composition is not None:
            if resume:
                resume_pauses(store)
        recovered_heads = {e["combination"]: e for e in events}
        uncertain = [
            e
            for e in recovered_heads.values()
            if (
                e["phase"] == "PREDICTION_STARTED"
                and e["state"]["identity"]["strategy"] not in ("CASH", "BUY_AND_HOLD")
            )
            or (
                e["phase"] == "PREDICTION_PERSISTED"
                and e["combination"].startswith("LLM_AGENT:")
            )
        ]
        if uncertain:
            if composition is not None:
                composition.recovery_check(store, con, uncertain)
            if not resume:
                raise ValueError(
                    "Uncertain synthetic attempt requires explicit recovery"
                )
            for head in uncertain if composition is None else []:
                store.fail(
                    con,
                    head["combination"],
                    head["target"],
                    head["phase"],
                    "EXPLICIT_AUTHENTIC_RECOVERY"
                    if composition is not None
                    else "INTERRUPTED_OR_UNCERTAIN_SYNTHETIC_ATTEMPT",
                )
        if any(f["recovery"] is None for f in store.failures(con)):
            if composition is not None:
                composition.recover(store, con)
            if not resume:
                raise ValueError("Explicit synthetic recovery required")
            if composition is None:
                store.recover(con)
        if composition is not None and confirm_pause(store, con):
            return inspect(store)
        latest = {e["combination"]: e for e in events}
        for strategy in STRATEGIES:
            for scenario in SCENARIOS:
                identity = store.identity(strategy, scenario)
                combination = identity["combination"]
                event = latest.get(combination)
                state = initial(identity) if event is None else event["state"]
                reconcile(state)
                for number in range(1, total + 1):
                    if composition is not None and confirm_pause(store, con):
                        return inspect(store)
                    if event and (
                        event["target"] > number
                        or (
                            event["target"] == number
                            and event["phase"] == "DAY_FINALIZED"
                        )
                    ):
                        continue
                    index = number + 20
                    view = data.decision(index)
                    if event is None or event["target"] < number:
                        state = prepare_day(state, view, number)
                        store.append(con, combination, number, "DAY_READY", state)
                        committed += 1
                        event = store.latest(con)
                        state = event["state"]
                        if committed == checkpoint_budget:
                            return inspect(store)
                    for phase in PHASES[PHASES.index(event["phase"]) + 1 :]:
                        try:
                            if interrupt:
                                interrupt("before", combination, number, phase)
                            if composition is not None and confirm_pause(store, con):
                                return inspect(store)
                            proof = PhaseProof(
                                store, combination, event["event_hash"], connection=con
                            )
                            state = transition(
                                state, phase, view, data, index, proof, composition
                            )
                            store.append(con, combination, number, phase, state)
                            committed += 1
                            event = store.latest(con)
                            state = event["state"]
                            if composition is not None:
                                composition.progress(store, con, event)
                            if interrupt:
                                interrupt("after", combination, number, phase)
                            if composition is not None and confirm_pause(store, con):
                                return inspect(store)
                            if committed == checkpoint_budget:
                                return inspect(store)
                        except BaseException as error:
                            store.fail(
                                con, combination, number, phase, type(error).__name__
                            )
                            raise
    return inspect(store)


def inspect(store):
    with store.connect() as con, localcontext(ARITHMETIC):
        latest = {}
        count = 0
        for event in store.iter_events(con):
            latest[event["combination"]] = event
            count += 1
        latest = {key: store.latest(con, key) for key in latest}
        states = {key: e["state"] for key, e in latest.items()}
        for state in states.values():
            reconcile(state)
        failures = store.failures(con)
        unresolved = any(f["recovery"] is None for f in failures)
        complete = len(latest) == 10 and all(
            e["phase"] == "DAY_FINALIZED"
            and e["target"] == store.manifest()["target_count"]
            for e in latest.values()
        )
        report = dict(
            provenance=store.manifest()["provenance"],
            experiment_id=str(store.id),
            status="FAILED"
            if unresolved
            else (
                (
                    "COMPLETED_SYNTHETIC"
                    if store.manifest()["provenance"] == "SYNTHETIC_TEST"
                    else "COMPLETED_AUTHENTIC"
                )
                if complete
                else "PARTIAL"
            ),
            checkpoint_count=count,
            states=states,
            failures=failures,
        )
        if store.manifest()["provenance"] != "SYNTHETIC_TEST":
            from app.replay.pause import status as pause_status

            report.update(pause_status(store))
            if not unresolved and report["operator_state"] != "RUNNABLE":
                report["status"] = report["operator_state"]
        return report
