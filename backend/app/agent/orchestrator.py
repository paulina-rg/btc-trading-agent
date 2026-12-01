"""One controlled daily decision through existing validators, risk and broker."""

from datetime import UTC, datetime
from threading import Lock
from uuid import uuid4

from app.agent.context import ProposalGate
from app.agent.controls import Controls, event
from app.agent.errors import AgentError
from app.agent.failures import handle_failure
from app.agent.recovery import recover
from app.db.agent import AgentControl
from app.db.financial import BrokerDaily
from app.db.repositories import MarketRepository, RunRepository
from app.db.session import transaction
from app.forecasting.config import MODEL_VERSION
from app.llm.context import DecisionContext
from app.market.indicators import build_snapshot
from app.market.normalization import recent_window
from app.risk.types import RiskContext
from app.schemas.agent import AgentRun
from app.schemas.market import MarketSnapshot
from app.schemas.portfolio import Portfolio
from app.schemas.prediction import Prediction
from app.trading.contracts import SignalRequest


class Orchestrator:
    provenance = "CONTROLLED_015A"
    snapshot_provenance = "SYNTHETIC_FIXTURE"
    proposal_provenance = "CONTROLLED_EXECUTOR"
    evidence_scope = "SYNTHETIC_DIAGNOSTIC"
    inference_label = "SYNTHETIC_NOT_EXECUTED"
    duration_field = "synthetic_elapsed_seconds"

    def __init__(self, boundary, identity, dependencies):
        from app.agent.boundary import PersistentTestSimulation

        if type(boundary) is not PersistentTestSimulation:
            raise AgentError("TEST_BOUNDARY_REQUIRED")
        dependencies.verify()
        self.dependencies, self.identity = dependencies, identity
        self.broker = boundary.integrated_broker(dependencies.clock)
        self.controls = Controls(
            self.broker, identity, dependencies.clock, dependencies.available
        )
        self.gate = ProposalGate(
            self.controls, dependencies.llm, dependencies.monotonic
        )
        self.guard = Lock()
        self.closed = False
        self.last_snapshot = None

    def startup(self):
        return recover(self.controls)

    def _prepare_daily(self, generation, *, observation=False):
        return None

    def shutdown(self):
        self.closed = True
        self.controls.change("STOPPED", "APPLICATION_SHUTDOWN", recovery=True)

    def _event(self, code, generation, payload=None, run_id=None):
        with transaction(self.broker.engine) as session:
            event(
                session,
                self.identity,
                self.dependencies.clock(),
                code,
                generation,
                payload,
                run_id,
            )

    def cycle(self):
        if self.closed:
            raise AgentError("APPLICATION_CLOSED")
        if not self.guard.acquire(blocking=False):
            return {"status": "SKIPPED", "reason": "CYCLE_ACTIVE"}
        run_id, generation, outcome = None, None, None
        start = self.dependencies.monotonic()
        try:
            initial = self.controls.read()
            generation = initial["generation"]
            self.controls.check(generation)
            if not self.dependencies.available():
                raise AgentError("DEPENDENCY_UNAVAILABLE")
            self.controls.market_ready()
            waiting = self._prepare_daily(generation)
            if waiting is not None:
                return waiting
            if not self.broker.reconcile(self.identity)["ok"]:
                raise AgentError("RECONCILIATION_FAILED")
            financial = self.broker.inspect(self.identity)["portfolio"]
            from decimal import Decimal

            if financial["valuation_price"] is not None and (
                Decimal(financial["quantity_btc"])
                * Decimal(financial["valuation_price"])
                > Decimal(financial["equity"]) * self.broker.policy.exposure_limit
            ):
                raise AgentError("EXPOSURE_EXCEEDED")
            acquisition = self.controls.market_call(
                self.dependencies.market.acquire, generation=generation
            )
            self.controls.check(generation)
            now = self.dependencies.clock()
            if acquisition.cutoff > now or acquisition.acquired_at > now:
                raise AgentError("FUTURE_MARKET_TIME")
            window = recent_window(acquisition.candles, cutoff=now)
            snapshot = build_snapshot(window)
            supplied = MarketSnapshot.model_validate(acquisition.snapshot.model_dump())
            if snapshot != supplied:
                raise AgentError("SNAPSHOT_MISMATCH")
            self.last_snapshot = snapshot.model_dump(mode="json")
            run = AgentRun(
                run_id=uuid4(),
                session_id=self.identity.session_id,
                portfolio_id=self.identity.portfolio_id,
                symbol="BTCUSDT",
                mode=self.identity.mode,
                candle_date=snapshot.candle_date,
                status="IN_PROGRESS",
                started_at=datetime.now(UTC),
            )
            with transaction(self.broker.engine) as session:
                control = session.get(AgentControl, self.identity.portfolio_id)
                if control.generation != generation:
                    raise AgentError("CONTROL_INVALIDATED")
                daily = session.get(
                    BrokerDaily, (self.identity.portfolio_id, now.date())
                )
                if daily is not None and daily.evidence["locked"]:
                    raise AgentError("DAILY_LOCKED")
                RunRepository(session).reserve(run)
                for candle in window:
                    MarketRepository(session).put_candle(candle)
                event(
                    session,
                    self.identity,
                    now,
                    "CYCLE_RESERVED",
                    generation,
                    {"provenance": self.snapshot_provenance},
                    run.run_id,
                )
            run_id = run.run_id
            prediction = Prediction.model_validate(
                self.dependencies.forecast.predict(snapshot).model_dump()
            )
            self.controls.check(generation)
            if prediction.model_version != MODEL_VERSION:
                raise AgentError("PREDICTION_MODEL_MISMATCH")
            with transaction(self.broker.engine) as session:
                MarketRepository(session).save_prediction(prediction)
            current = self.controls.read()
            if current["signature"] != initial["signature"]:
                raise AgentError("POSITION_CHANGED")
            portfolio = Portfolio.model_validate(
                self.broker.inspect(self.identity)["portfolio"]
            )
            context = DecisionContext(
                snapshot, prediction, portfolio, self.dependencies.clock()
            )
            context_id = self.gate.prepare(context, run_id, generation)
            self._event(
                "CONTEXT_PREPARED",
                generation,
                {
                    "context_id": str(context_id),
                    "market": context.market(),
                    "portfolio": context.portfolio(),
                    "reference": context.reference(),
                    "prediction": prediction.model_dump(mode="json"),
                    "inference": self.inference_label,
                    "context_immutable": True,
                },
                run_id,
            )
            result = self.gate.propose(context_id)
            self._proposal_ready(
                run_id, generation, result, snapshot, prediction, portfolio
            )
            decision_at = self.dependencies.clock()
            self._event(
                "PROPOSAL_VALIDATED",
                generation,
                {
                    "proposal": result.proposal.model_dump(mode="json"),
                    "tools": result.obtained,
                    "provenance": self.proposal_provenance,
                },
                run_id,
            )
            current = self.controls.check(generation)
            if current["signature"] != initial["signature"]:
                raise AgentError("POSITION_CHANGED")
            quote, duration = None, None
            if result.proposal.action != "HOLD_CASH":
                tick_start = self.dependencies.monotonic()
                quote = self.controls.market_call(
                    self.dependencies.market.quote, generation=generation
                )
                duration = self.dependencies.monotonic() - tick_start
                if quote.acquired_at <= decision_at:
                    # Equality requires a persisted backend phase; this adapter
                    # conservatively requires strictly subsequent reception.
                    raise AgentError("QUOTE_NOT_AFTER_DECISION")
            rules = self.controls.market_call(
                self.dependencies.market.rules, generation=generation
            )
            now = self.dependencies.clock()
            with transaction(self.broker.engine) as session:
                daily = session.get(
                    BrokerDaily, (self.identity.portfolio_id, now.date())
                )
                daily_evidence = None if daily is None else daily.evidence
            request = SignalRequest(
                request_id=uuid4(),
                run_id=run_id,
                origin="LLM_PROPOSAL",
                context=RiskContext(
                    identity=self.identity,
                    state=current["state"],
                    portfolio=portfolio,
                    effective_at=now,
                    decision_at=decision_at,
                    candle=window[-1],
                    snapshot=snapshot,
                    prediction=prediction,
                    proposal=result.proposal,
                    daily=daily_evidence,
                    quote=quote,
                    constraints=rules,
                    evidence_scope=self.evidence_scope,
                ),
            )
            outcome = self._dispatch_request(
                request, generation, initial["signature"], duration=duration
            )
            self._event(
                "CYCLE_FINISHED",
                generation,
                {
                    "result": outcome,
                    self.duration_field: self.dependencies.monotonic() - start,
                    "prediction_id": str(prediction.prediction_id),
                },
                run_id,
            )
            return outcome
        except Exception as error:
            if outcome is not None:
                # The broker already committed its receipt/run/order atomically.
                # A later evidence failure must never disguise that movement.
                import logging

                logging.getLogger(__name__).error("agent_evidence_finalization_failed")
                return {**outcome, "evidence_finalization": "FAILED"}
            from app.db.repositories import DuplicateCycle

            if isinstance(error, DuplicateCycle):
                self._event("DUPLICATE_CYCLE", generation)
                return {"status": "SKIPPED", "reason": "CYCLE_RESERVED_OR_COMPLETED"}
            return handle_failure(
                self.controls, error, generation, source="CYCLE", run_id=run_id
            )
        finally:
            # Only actual completion releases concurrency, including late LLM calls.
            self.guard.release()

    def _proposal_ready(
        self, run_id, generation, result, snapshot, prediction, portfolio
    ):
        """Extension point for mandatory persisted operational inference evidence."""

    def _dispatch_request(self, request, generation, signature, *, duration=None):
        return self.broker.dispatch_controlled(
            request, generation, signature, duration=duration
        )

    def _dispatch_observation(self, request, generation, signature, **kwargs):
        return self.broker.dispatch_controlled(request, generation, signature, **kwargs)
