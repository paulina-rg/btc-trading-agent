"""Independent protection observer. Never invokes forecasting or LLM."""

from threading import Event, Lock, Thread
from uuid import uuid4

from app.agent.failures import handle_failure
from app.trading.contracts import ObservationRequest


class Monitor:
    def __init__(self, agent):
        self.agent = agent
        self.guard = Lock()
        self.cancel = Event()
        self.thread = None

    def tick(self):
        if self.cancel.is_set() or self.agent.closed:
            return {"status": "STOPPED"}
        control = self.agent.controls.read()
        status = control["state"]["status"]
        if status == "STOPPED":
            return {"status": "STOPPED"}
        if not self.guard.acquire(blocking=False):
            return {"status": "BUSY"}
        result = None
        try:
            broker, identity = self.agent.broker, self.agent.identity
            self.agent.controls.market_ready()
            waiting = self.agent._prepare_daily(control["generation"], observation=True)
            if waiting is not None:
                return waiting
            portfolio = broker.inspect(identity)
            if portfolio["position_id"] is None:
                if self.agent.evidence_scope == "REAL_MARKET":
                    self.agent._event(
                        "MONITOR_NO_POSITION",
                        control["generation"],
                        {"status": "NO_POSITION"},
                    )
                return {"status": "NO_POSITION"}
            started = self.agent.dependencies.monotonic()
            quote = self.agent.controls.market_call(
                self.agent.dependencies.market.quote,
                generation=control["generation"],
                observation=True,
            )
            duration = self.agent.dependencies.monotonic() - started
            rules = self.agent.controls.market_call(
                self.agent.dependencies.market.rules,
                generation=control["generation"],
                observation=True,
            )
            now = self.agent.dependencies.clock()
            request = ObservationRequest(
                request_id=uuid4(),
                identity=identity,
                quote=quote,
                effective_at=now,
                observed_at=quote.acquired_at,
                scope=self.agent.evidence_scope,
                constraints=rules,
                position_id=portfolio["position_id"],
            )
            result = self.agent._dispatch_observation(
                request,
                control["generation"],
                control["signature"],
                duration=duration,
                operation="VALUE" if status == "PAUSED" else "PROTECT",
            )
            detection = result.get("paused_detection")
            if (
                status == "PAUSED"
                and result["status"] == "VALUED"
                and self.agent.evidence_scope != "REAL_MARKET"
            ):
                from app.risk.protection import detect_protection
                from app.risk.types import (
                    DailyRiskState,
                    FinancialObservationContext,
                    PositionProtection,
                )
                from app.schemas.portfolio import Portfolio

                current = Portfolio.model_validate(
                    broker.inspect(identity)["portfolio"]
                )
                daily = DailyRiskState.model_validate(result["daily"])
                detection = detect_protection(
                    identity=identity,
                    plan=PositionProtection.model_validate(portfolio["protection"]),
                    quantity=current.quantity_btc,
                    entry_price=current.average_entry_price,
                    observed_price=quote.reference_price,
                    acquired_at=quote.acquired_at,
                    effective_at=now,
                    agent_status="PAUSED",
                    daily_locked=daily.locked,
                    policy=broker.policy,
                    financial_context=FinancialObservationContext(
                        identity=identity,
                        portfolio=current,
                        effective_at=now,
                        daily=daily,
                        quote=quote,
                        evidence_scope=self.agent.evidence_scope,
                    ),
                ).model_dump(mode="json")
            self.agent._event(
                "MONITOR_OBSERVED",
                control["generation"],
                {
                    "result": result,
                    "observed_price": str(quote.reference_price),
                    "protection": portfolio["protection"],
                    "orders_allowed": status == "RUNNING",
                    "paused_detection": detection,
                },
            )
            return result
        except Exception as error:
            if result is not None:
                return {**result, "evidence_finalization": "FAILED"}
            return handle_failure(
                self.agent.controls, error, control["generation"], source="MONITOR"
            )
        finally:
            self.guard.release()

    def _run(self):
        while not self.cancel.is_set():
            self.tick()
            self.cancel.wait(60)

    def start(self):
        if self.thread is not None and self.thread.is_alive():
            return
        self.cancel.clear()
        self.thread = Thread(target=self._run, name="agent-015a-monitor", daemon=True)
        self.thread.start()

    def stop(self, timeout=1):
        self.cancel.set()
        if self.thread is not None:
            self.thread.join(timeout)
        return self.thread is None or not self.thread.is_alive()
