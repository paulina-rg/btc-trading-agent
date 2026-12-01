"""Shared UTC preparation, with remote I/O outside financial transactions."""

from threading import Lock

from app.agent.controls import provider_block
from app.agent.errors import AgentError
from app.db.agent import AgentControl
from app.db.financial import _BROKER_WRITE
from app.db.session import transaction
from app.market.errors import Failure, MarketError


class DailyPreparation:
    def __init__(self, agent):
        self.agent = agent
        self.lock = Lock()

    def _prepare(self, generation, observation):
        agent = self.agent
        with transaction(agent.broker.engine) as session:
            session.info["broker_write"] = _BROKER_WRITE
            account, portfolio = agent.broker._load(session, agent.identity)
            state = agent.broker._state(session, account, agent.identity)
            control = session.get(AgentControl, agent.identity.portfolio_id)
            allowed = ("RUNNING", "PAUSED") if observation else ("RUNNING",)
            if control.generation != generation or state.status not in allowed:
                raise AgentError("CONTROL_INVALIDATED")
            blocked = provider_block(control.cooldown, agent.dependencies.clock())
            if blocked:
                raise AgentError(blocked)
            return agent.broker._daily(
                session, agent.identity, portfolio, agent.dependencies.clock()
            )

    def prepare(self, generation, *, observation=False):
        with self.lock:
            if not self.agent.broker.reconcile(self.agent.identity)["ok"]:
                raise AgentError("RECONCILIATION_FAILED")
            try:
                self._prepare(generation, observation)
                return None
            except AgentError as error:
                if str(error) != "DAILY_REFERENCE_UNVERIFIED":
                    raise
            # Ledger ambiguity and existing invalid references never reach here.
            try:
                self.agent.controls.market_call(
                    self.agent.dependencies.market.acquire,
                    generation=generation,
                    observation=observation,
                )
            except MarketError as error:
                now = self.agent.dependencies.clock()
                if error.category != Failure.STALE or (now.hour, now.minute) >= (0, 5):
                    raise
                # Check STOP and restrictions again before recording a wait.
                current = self.agent.controls.read()
                if (
                    current["generation"] != generation
                    or current["state"]["status"] == "STOPPED"
                ):
                    raise AgentError("CONTROL_INVALIDATED")
                result = {
                    "status": "WAITING_DAILY_REFERENCE",
                    "utc_day": now.date().isoformat(),
                }
                self.agent._event("WAITING_DAILY_REFERENCE", generation, result)
                return result
            self._prepare(generation, observation)
            return None
