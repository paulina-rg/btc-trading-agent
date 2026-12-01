"""Single proposal gate shared by orchestrator and private controlled gateway."""

from dataclasses import dataclass
from threading import Lock
from uuid import uuid4

from app.agent.errors import AgentError
from app.db.repositories import RunRepository
from app.db.session import transaction
from app.llm.grounded_reasons import validate
from app.schemas.decision import LLMProposal


@dataclass
class Pending:
    context: object
    run_id: object
    generation: int
    expires: float
    signature: str
    consumed: bool = False


class ProposalGate:
    def __init__(self, controls, service, monotonic):
        self.controls, self.service, self.monotonic = controls, service, monotonic
        self.lock = Lock()
        self.pending = {}

    def prepare(self, context, run_id, generation):
        current = self.controls.check(generation)
        if not self.lock.acquire(blocking=False):
            raise AgentError("PROPOSAL_BUSY")
        try:
            token = uuid4()
            # One active daily reservation enforces a bounded pending set.
            self.pending = {
                token: Pending(
                    context,
                    run_id,
                    generation,
                    self.monotonic() + 180,
                    current["signature"],
                )
            }
            return token
        finally:
            self.lock.release()

    def propose(self, token):
        if not self.lock.acquire(blocking=False):
            raise AgentError("PROPOSAL_BUSY")
        try:
            pending = self.pending.get(token)
            if (
                pending is None
                or pending.consumed
                or self.monotonic() > pending.expires
            ):
                raise AgentError("CONTEXT_UNAVAILABLE")
            current = self.controls.check(pending.generation)
            if current["signature"] != pending.signature:
                raise AgentError("POSITION_CHANGED")
            with transaction(self.controls.broker.engine) as session:
                run = RunRepository(session).get(pending.run_id)
                identity = self.controls.identity
                if (
                    run is None
                    or run.status != "IN_PROGRESS"
                    or run.candle_date != pending.context.candle_date
                    or run.mode != pending.context.mode
                    or (run.session_id, run.portfolio_id)
                    != (identity.session_id, identity.portfolio_id)
                ):
                    raise AgentError("CONTEXT_UNAVAILABLE")
            pending.consumed = True
            # A blocked service retains this lock until it actually returns.
            result = self.service.propose(pending.context)
            proposal = LLMProposal.model_validate(result.proposal.model_dump())
            # Only observed controlled-service tool events; never fabricate a trace.
            obtained = result.obtained
            validate(proposal.model_dump_json(), pending.context, obtained)
            if self.monotonic() > pending.expires:
                raise AgentError("PROPOSAL_EXPIRED")
            current = self.controls.check(pending.generation)
            if current["signature"] != pending.signature:
                raise AgentError("POSITION_CHANGED")
            return result
        finally:
            self.lock.release()
