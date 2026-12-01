"""Short persistent controls; never wait for model work."""

import math
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.agent.broker import position_signature
from app.agent.errors import AgentError
from app.db.agent import AgentControl, AgentEvidence
from app.db.financial import _BROKER_WRITE
from app.db.repositories import ContextRepository
from app.db.session import transaction
from app.schemas.agent import AgentState


def utc_instant(value):
    instant = datetime.fromisoformat(value) if isinstance(value, str) else value
    if instant.utcoffset() is None:
        raise AgentError("INVALID_COOLDOWN_TIME")
    return instant.astimezone(UTC)


def provider_block(cooldown, now):
    if cooldown.get("review_required"):
        return "MARKET_REVIEW_REQUIRED"
    until = cooldown.get("until")
    if until and utc_instant(now) < utc_instant(until):
        return "MARKET_COOLDOWN"
    return None


def event(session, identity, at, code, generation, payload=None, run_id=None):
    session.add(
        AgentEvidence(
            evidence_id=uuid4(),
            portfolio_id=identity.portfolio_id,
            run_id=run_id,
            at=at,
            code=code,
            generation=generation,
            payload=payload or {},
        )
    )


class Controls:
    def __init__(self, broker, identity, clock, available=lambda: False):
        self.broker, self.identity, self.clock = broker, identity, clock
        self.available = available

    def initialize(self):
        with transaction(self.broker.engine) as session:
            self.broker._load(session, self.identity)
            if session.get(AgentControl, self.identity.portfolio_id) is None:
                session.add(
                    AgentControl(
                        portfolio_id=self.identity.portfolio_id,
                        generation=0,
                        policy_hash=self.broker.operational.fingerprint,
                        recovery_error=None,
                        cooldown={},
                    )
                )

    def read(self):
        with transaction(self.broker.engine) as session:
            account, _ = self.broker._load(session, self.identity)
            state = self.broker._state(session, account, self.identity)
            control = session.get(AgentControl, self.identity.portfolio_id)
            if control is None:
                raise AgentError("CONTROL_UNINITIALIZED")
            return dict(
                state=state.model_dump(mode="json"),
                generation=control.generation,
                recovery_error=control.recovery_error,
                cooldown=control.cooldown,
                signature=position_signature(self.broker, session, self.identity),
                provenance="CONTROLLED_015A",
                policy_hash=control.policy_hash,
            )

    def change(
        self,
        status,
        reason="ADMIN_CONTROL",
        *,
        recovery=False,
        expected_generation=None,
    ):
        if status not in ("RUNNING", "PAUSED", "STOPPED"):
            raise AgentError("INVALID_CONTROL")
        # Availability checks occur outside any financial transaction.
        if status == "RUNNING" and not self.available():
            raise AgentError("DEPENDENCY_UNAVAILABLE")
        with transaction(self.broker.engine) as session:
            session.info["broker_write"] = _BROKER_WRITE
            account, p = self.broker._load(session, self.identity)
            current = self.broker._state(session, account, self.identity)
            control = session.get(AgentControl, self.identity.portfolio_id)
            if control is None:
                raise AgentError("CONTROL_UNINITIALIZED")
            if (
                expected_generation is not None
                and control.generation != expected_generation
            ):
                raise AgentError("CONTROL_INVALIDATED")
            if status == "RUNNING":
                if (
                    control.recovery_error
                    or account.blocked_reason
                    or control.policy_hash != self.broker.operational.fingerprint
                    or control.cooldown.get("review_required")
                    or not self.broker._reconcile(session, self.identity)["ok"]
                ):
                    raise AgentError("START_BLOCKED")
                if blocked := provider_block(control.cooldown, self.clock()):
                    raise AgentError(blocked)
            if current.status == status and not recovery:
                return dict(status=status, generation=control.generation)
            return self._transition(session, account, p, control, status, reason)

    def _transition(self, session, account, portfolio, control, status, reason):
        """Caller owns BEGIN IMMEDIATE, including generation comparison."""
        session.info["broker_write"] = _BROKER_WRITE
        at = max(utc_instant(self.clock()), portfolio.updated_at, account.changed_at)
        if self.identity.mode != "LIVE_PAPER":
            raise AgentError("TEST_LIVE_PAPER_REQUIRED")
        control.generation += 1
        state = AgentState(
            status=status,
            mode=self.identity.mode,
            session_id=self.identity.session_id,
            portfolio_id=self.identity.portfolio_id,
            changed_at=at,
            reason=reason,
        )
        ContextRepository(session).save_state(state)
        account.changed_at = at
        event(
            session, self.identity, at, reason, control.generation, {"status": status}
        )
        return dict(status=status, generation=control.generation)

    def check(self, generation):
        state = self.read()
        if state["state"]["status"] != "RUNNING" or state["generation"] != generation:
            raise AgentError("CONTROL_INVALIDATED")
        return state

    def market_ready(self):
        cooldown = self.read()["cooldown"]
        if reason := provider_block(cooldown, self.clock()):
            raise AgentError(reason)

    def market_call(self, method, *, generation, observation=False):
        current = self.read()
        allowed = ("RUNNING", "PAUSED") if observation else ("RUNNING",)
        if (
            current["generation"] != generation
            or current["state"]["status"] not in allowed
        ):
            raise AgentError("CONTROL_INVALIDATED")
        if blocked := provider_block(current["cooldown"], self.clock()):
            raise AgentError(blocked)
        return method()

    def market_failure(self, error):
        with transaction(self.broker.engine) as session:
            control = session.get(AgentControl, self.identity.portfolio_id)
            self._market_failure(control, error)

    def _market_failure(self, control, error):
        from app.market.errors import Failure

        if error.category not in (Failure.BANNED, Failure.RATE_LIMIT):
            return
        previous = control.cooldown
        duration = error.retry_after
        try:
            verified = (
                type(duration) in (int, float)
                and math.isfinite(duration)
                and duration >= 0
            )
        except OverflowError:
            verified = False
        review = (
            previous.get("review_required", False)
            or error.category == Failure.BANNED
            or not verified
        )
        now = utc_instant(self.clock())
        until = utc_instant(previous["until"]) if previous.get("until") else now
        if verified:
            try:
                until = max(until, now + timedelta(seconds=duration))
            except OverflowError:
                review = True
        control.cooldown = {"review_required": review, "until": until.isoformat()}
