"""Explicit runtime composition; default FastAPI and diagnostic paths stay inert."""

import time
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import replace
from datetime import UTC, datetime
from threading import Lock
from types import SimpleNamespace

from app.agent.context import ProposalGate
from app.agent.controls import Controls, provider_block
from app.agent.errors import AgentError
from app.agent.live.acquisition import AcquisitionBoundary
from app.agent.live.activation import storage_guard
from app.agent.live.broker import LiveBroker
from app.agent.live.clock import measure
from app.agent.live.daily import DailyPreparation
from app.agent.live.evidence import EvidenceStore
from app.agent.live.llm import LiveLLM
from app.agent.orchestrator import Orchestrator
from app.db.session import ROOT
from app.forecasting.service import ForecastService
from app.market.client import MexcClient
from app.market.receipt import RequestResult
from app.market.service import MarketService
from app.trading.boundary import _CONSTRUCTION

_USE = ContextVar("live_market_request_use", default=None)


class CoordinatedClient(MexcClient):
    admission = None

    @contextmanager
    def use(self, generation, observation=False):
        token = _USE.set((generation, observation))
        try:
            yield
        finally:
            _USE.reset(token)

    def _get(self, path, params):
        use = _USE.get()
        if use is None or self.admission is None:
            raise AgentError("MARKET_REQUEST_CONTEXT_REQUIRED")

        waiting_at = self.monotonic()

        def method():
            wait = self.monotonic() - waiting_at
            result = super(CoordinatedClient, self)._get(path, params)
            return RequestResult(
                *result, replace(result.receipt, admission_wait_seconds=wait)
            )

        if use[0] == "PREFLIGHT":
            return self.admission.preflight(method)
        if isinstance(use[0], tuple) and use[0][0] == "PREPARE":
            return self.admission.prepare(method, generation=use[0][1])
        return self.admission.call(method, generation=use[0], observation=use[1])


class LiveControls(Controls):
    def change(
        self,
        status,
        reason="ADMIN_CONTROL",
        *,
        recovery=False,
        expected_generation=None,
    ):
        if status in ("STOPPED", "PAUSED") and (
            reason == "ADMIN_CONTROL" or self.runtime.preparation.locked()
        ):
            # Linearize cancellation in the transaction, including a START
            # arriving between this method's entry and the control commit.
            recovery = True
        return super().change(
            status, reason, recovery=recovery, expected_generation=expected_generation
        )

    def read(self):
        current = super().read() | {"provenance": "LIVE_PAPER_015B"}
        current["dependency_status"] = {
            "ready": self.runtime.available(current),
            "preparing": self.runtime.preparation.locked(),
            "market_ready_at": None
            if self.runtime.market_ready_at is None
            else self.runtime.market_ready_at.isoformat(),
            "models_verified": self.runtime.model_ready,
            "last_failure": self.runtime.preparation_failure,
        }
        return current

    def market_call(self, method, *, generation, observation=False):
        # First check also covers adapter cache hits; request admission checks
        # again under its shared lock for every actual logical HTTP request.
        with self.client.use(generation, observation):
            return super().market_call(
                method, generation=generation, observation=observation
            )


class LiveMarket:
    def __init__(self, client, evidence, engine, clock):
        self.client, self.evidence, self.clock = client, evidence, clock
        self.service = MarketService(
            client, engine, clock=clock, cutoff_selector=self.verify_clock
        )

    def verify_clock(self, server):
        try:
            if server.receipt.attempts[-1].start_reading.provenance != "PAIRED_V1":
                raise AgentError("CURRENT_CLOCK_CAPTURE_REQUIRED")
            cutoff, audit = measure(server, self.clock())
        except AgentError as error:
            self.evidence._persist(
                "LIVE_CLOCK_MEASURED",
                getattr(
                    error, "clock_audit", {"reason": error.code, "verdict": "REJECTED"}
                ),
            )
            raise
        self.evidence._persist("LIVE_CLOCK_MEASURED", audit)
        return cutoff

    def clock_sample(self):
        return self.verify_clock(self.client.server_time())

    def acquire(self):
        result = self.service.acquire()
        self.evidence._persist(
            "LIVE_DAILY_ACQUIRED",
            {
                "cutoff": result.cutoff.isoformat(),
                "acquired_at": result.acquired_at.isoformat(),
                "server_offset_seconds": result.server_offset_seconds,
                "snapshot": result.snapshot.model_dump(mode="json"),
                "closed_count": result.closed_count,
                "close_conventions": list(result.close_conventions),
                "transport": self.evidence.transport_label(),
                "server_receipt": result.server.receipt.audit(),
                "klines_receipt": result.receipt.audit(),
            },
        )
        return result

    def quote(self):
        self.clock_sample()
        return self.evidence.quote()

    def rules(self):
        return self.evidence.rules()


class LiveRuntime(Orchestrator):
    provenance = "LIVE_PAPER_015B"
    snapshot_provenance = "MEXC_PUBLIC"
    proposal_provenance = "OLLAMA_LOCAL_GROUNDED"
    evidence_scope = "REAL_MARKET"
    inference_label = "LSTM_CPU_AND_OLLAMA_LOCAL"
    duration_field = "elapsed_seconds"

    def __init__(
        self,
        boundary,
        *,
        market_transport=None,
        llm_transport=None,
        resource_reader=None,
    ):
        from app.agent.live.database import LiveDatabase

        if type(boundary) is not LiveDatabase or not boundary._active:
            raise AgentError("LIVE_DATABASE_REQUIRED")
        if any(
            value is not None
            for value in (market_transport, llm_transport, resource_reader)
        ):
            if not boundary.path.resolve().is_relative_to((ROOT / ".cache").resolve()):
                raise AgentError("TEST_ADAPTERS_REQUIRE_ISOLATED_DATABASE")
        self.boundary = boundary
        self.identity = boundary.identity
        self.ready = False
        self.market_ready_at = None
        self.model_ready = False
        self.prepared_generation = None
        self.closed = False
        self.preparation = Lock()
        self.preparation_failure = None
        self.guard = Lock()
        self.last_snapshot = None

        def clock():
            return datetime.now(UTC)

        self.client = CoordinatedClient(transport=market_transport, clock=clock)
        self.evidence = EvidenceStore(boundary, self.client, clock)
        self.broker = LiveBroker(
            _CONSTRUCTION, boundary, boundary.engine, clock, self.evidence
        )
        self.controls = LiveControls(self.broker, self.identity, clock, self.available)
        self.controls.client = self.client
        self.controls.runtime = self
        self.client.admission = AcquisitionBoundary(self.controls)
        llm_args = (
            {} if resource_reader is None else {"resource_reader": resource_reader}
        )
        llm = LiveLLM(transport=llm_transport, **llm_args)
        self.dependencies = SimpleNamespace(
            market=LiveMarket(self.client, self.evidence, boundary.engine, clock),
            forecast=ForecastService(),
            llm=llm,
            clock=clock,
            monotonic=time.monotonic,
            available=self.available,
        )
        self.gate = ProposalGate(self.controls, llm, time.monotonic)
        self.daily_preparation = DailyPreparation(self)

    def _prepare_daily(self, generation, *, observation=False):
        return self.daily_preparation.prepare(generation, observation=observation)

    def start(self, *, validate_session=None):
        if not self.preparation.acquire(blocking=False):
            raise AgentError("PREPARATION_ACTIVE")
        generation = None
        try:
            current = self.controls.read()
            generation = current["generation"]
            self.preparation_failure = None
            if current["state"]["status"] == "RUNNING":
                if validate_session is not None and not validate_session():
                    raise AgentError("ADMIN_SESSION_INVALIDATED")
                return self.controls.change("RUNNING", expected_generation=generation)
            self._event("PREPARATION_STARTED", generation)
            if not self.available():
                self.market_preflight(generation=generation)
                self.model_preflight()
            if validate_session is not None and not validate_session():
                raise AgentError("ADMIN_SESSION_INVALIDATED")
            self._event("PREPARATION_VERIFIED", generation)
            return self.controls.change("RUNNING", expected_generation=generation)
        except Exception as error:
            self.preparation_failure = {
                "generation": generation,
                "reason": getattr(error, "code", type(error).__name__),
                "category": getattr(
                    getattr(error, "failure", getattr(error, "category", None)),
                    "value",
                    None,
                ),
            }
            self.ready = self.model_ready = False
            self.market_ready_at = None
            self._event(
                "PREPARATION_UNAVAILABLE",
                generation,
                self.preparation_failure,
            )
            if isinstance(error, AgentError):
                raise
            raise AgentError("DEPENDENCY_UNAVAILABLE") from error
        finally:
            self.preparation.release()

    def available(self, current=None):
        if (
            not self.ready
            or self.closed
            or not self.model_ready
            or self.market_ready_at is None
        ):
            return False
        current = Controls.read(self.controls) if current is None else current
        if provider_block(current["cooldown"], self.dependencies.clock()):
            return False
        if current["state"]["status"] != "RUNNING":
            if (
                self.prepared_generation != current["generation"]
                or not 0
                <= (self.dependencies.clock() - self.market_ready_at).total_seconds()
                <= 30
            ):
                return False
        try:
            storage_guard()
            if (
                self.dependencies.llm.resource_reader()
                < self.dependencies.llm.config.memory_entry_bytes
            ):
                return False
        except (AgentError, OSError):
            return False
        return True

    def preflight(self):
        market = self.market_preflight()
        return market | self.model_preflight()

    def market_preflight(self, *, generation=None):
        self.market_ready_at = None
        self.ready = False
        storage_guard()
        current = self.controls.read()
        if generation is None and current["state"]["status"] != "STOPPED":
            raise AgentError("PREFLIGHT_REQUIRES_STOPPED")
        if generation is not None and (
            current["generation"] != generation
            or current["state"]["status"] not in ("STOPPED", "PAUSED")
        ):
            raise AgentError("CONTROL_INVALIDATED")
        with self.client.use(
            "PREFLIGHT" if generation is None else ("PREPARE", generation)
        ):
            for _ in range(3):
                self.dependencies.market.clock_sample()
            rules = self.dependencies.market.rules()
            quote = self.dependencies.market.quote()
            acquisition = self.dependencies.market.acquire()
        self.market_ready_at = self.dependencies.clock()
        self.ready = self.model_ready
        return {
            "rules": rules.model_dump(mode="json"),
            "quote": quote.model_dump(mode="json"),
            "market_cutoff": acquisition.cutoff.isoformat(),
            "server_offset_seconds": acquisition.server_offset_seconds,
            "snapshot": acquisition.snapshot.model_dump(mode="json"),
        }

    def model_preflight(self):
        self.model_ready = False
        self.ready = False
        storage_guard()
        self.dependencies.forecast.initialize()
        identity = self.dependencies.llm.verify_identity()
        from app.llm.resources import MemoryGuard

        guard = MemoryGuard(
            self.dependencies.llm.resource_reader,
            entry_bytes=self.dependencies.llm.config.memory_entry_bytes,
        )
        try:
            guard.preflight()
        finally:
            guard.close()
        self.model_ready = True
        self.prepared_generation = self.controls.read()["generation"]
        self.ready = self.market_ready_at is not None
        return {"llm_ps": identity, "resources": guard.snapshot()}

    def startup(self):
        self.ready = self.model_ready = False
        self.prepared_generation = None
        self.market_ready_at = None
        return super().startup()

    def _proposal_ready(
        self, run_id, generation, result, snapshot, prediction, portfolio
    ):
        self.evidence.decision(
            run_id, generation, result, snapshot, prediction, portfolio
        )

    def _dispatch_request(self, request, generation, signature, *, duration=None):
        return self.broker.dispatch_verified(request, generation, signature)

    def _dispatch_observation(
        self, request, generation, signature, *, duration=None, operation="PROTECT"
    ):
        return self.broker.dispatch_verified(
            request, generation, signature, operation=operation
        )

    def close(self):
        if self.guard.locked() or self.preparation.locked():
            raise AgentError("LIVE_WORKER_STILL_ACTIVE")
        self.dependencies.llm.close()
        self.client.close()
        self.boundary.close()
