import json
import logging
import queue
import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime

from app.llm.context import DecisionContext
from app.llm.errors import Failure, LLMError
from app.llm.generation import (
    VERSION as CONTEXTUAL_SCHEMA_VERSION,
)
from app.llm.generation import (
    contextual_schema,
    facts_from_tools,
    final_messages,
)
from app.llm.prompts import SYSTEM, TOOLS_REQUEST, VERSION
from app.llm.tools import NAMES, definitions, execute, validate_call
from app.llm.validation import validate_contextual_proposal
from app.schemas.decision import LLMProposal

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ProposalResult:
    proposal: LLMProposal
    generated_at: datetime
    total_seconds: float
    tool_names: tuple[str, ...]
    metrics: tuple[dict, ...]
    rounds: int
    tool_events: tuple[dict, ...]
    prompt_version: str = VERSION
    contextual_schema_version: str = CONTEXTUAL_SCHEMA_VERSION
    diagnostic_only: bool = True


class LLMService:
    def __init__(
        self,
        client,
        *,
        clock=time.monotonic,
        wall_clock=lambda: datetime.now(UTC),
        diagnostic_observer=None,
    ):
        self.client = client
        self.config = client.config
        self.clock = clock
        self.wall_clock = wall_clock
        self._lock = threading.Lock()
        self._diagnostic_observer = diagnostic_observer

    def propose(self, context):
        if type(context) is not DecisionContext:
            raise LLMError(Failure.CONTEXT)
        if not self._lock.acquire(blocking=False):
            raise LLMError(Failure.BUSY)
        start = self.clock()
        deadline = start + self.config.budget_seconds
        output = queue.Queue(maxsize=1)

        def run():
            try:
                output.put((True, self._propose(context, start, deadline)))
            except Exception as error:
                output.put((False, error))
            finally:
                # Una petición bloqueada conserva exclusión incluso tras deadline.
                self._lock.release()

        threading.Thread(target=run, daemon=True, name="ollama-proposal").start()
        try:
            success, result = output.get(timeout=self.config.budget_seconds)
        except queue.Empty:
            logger.warning("llm_failure category=%s", Failure.BUDGET.value)
            raise LLMError(Failure.BUDGET) from None
        if not success:
            if isinstance(result, LLMError):
                logger.warning("llm_failure category=%s", result.failure.value)
            raise result
        return result

    def _propose(self, context, start, deadline):
        def check():
            if self.clock() >= deadline:
                raise LLMError(Failure.BUDGET)

        check()
        self.client.verify(deadline)
        messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": TOOLS_REQUEST},
        ]
        calls = []
        metrics = []
        events = []
        obtained = {}
        for _ in range(self.config.max_rounds):
            check()
            message, timing = self.client.chat(
                messages, tools=definitions(), deadline=deadline
            )
            check()
            metrics.append(timing)
            if self._diagnostic_observer is not None:
                self._diagnostic_observer("tools", message, timing)
            batch = message.get("tool_calls", [])
            if not batch:
                raise LLMError(Failure.SOURCES)
            if len(calls) + len(batch) > self.config.max_calls:
                raise LLMError(Failure.LIMIT)
            names = [validate_call(call) for call in batch]
            # Contexto fijo: una segunda consulta no aporta información y es un bucle.
            if len(set(names)) != len(names) or set(names) & set(calls):
                raise LLMError(Failure.LIMIT)
            messages.append(message)
            for name in names:
                check()
                result = execute(name, context)
                obtained[name] = result
                calls.append(name)
                events.append({"name": name, "status": "success"})
                messages.append(
                    {
                        "role": "tool",
                        "tool_name": name,
                        "content": json.dumps(result, ensure_ascii=False),
                    }
                )
            if set(calls) == set(NAMES):
                break
        if set(calls) != set(NAMES):
            raise LLMError(Failure.SOURCES)
        check()
        options = None
        if self.config.is_grounded:
            from app.llm import grounded_reasons

            facts, options = grounded_reasons.build_options(obtained, context)
            schema = grounded_reasons.contextual_schema(context, options)
            messages = grounded_reasons.final_messages(facts, options)
        elif self.config.is_v5:
            from app.llm import generation_v5

            facts = generation_v5.facts_from_tools(obtained)
            schema = generation_v5.contextual_schema(context)
            messages = generation_v5.final_messages(facts)
        else:
            facts = facts_from_tools(obtained)
            schema = contextual_schema(context)
            messages = final_messages(facts)
        if self._diagnostic_observer is not None:
            prepared = {"facts": facts, "schema": schema}
            if self.config.is_v5 or self.config.is_grounded:
                prepared["original_tool_results"] = obtained
            if self.config.is_grounded:
                prepared["grounded_reasons_version"] = grounded_reasons.VERSION
                prepared["grounded_options"] = [o.audit() for o in options]
            self._diagnostic_observer("prepared_final", prepared, {})
        check()
        message, timing = self.client.chat(messages, schema=schema, deadline=deadline)
        check()
        if self._diagnostic_observer is not None:
            self._diagnostic_observer("proposal", message, timing)
        if message.get("tool_calls"):
            raise LLMError(Failure.TOOL)
        metrics.append(timing)
        validator = validate_contextual_proposal
        if self.config.is_v5:
            from app.llm.validation import validate_contextual_v5

            validator = validate_contextual_v5
        if self.config.is_grounded:
            proposal = grounded_reasons.validate(
                message["content"], context, obtained, self.config.max_proposal_bytes
            )
            if self._diagnostic_observer is not None:
                selected = next(
                    o
                    for o in options
                    if o.action == proposal.action and o.text == proposal.reason
                )
                self._diagnostic_observer(
                    "grounded_selection",
                    {
                        "selected_option": selected.audit(),
                        "validation": "passed",
                        "selection_by": "LLM",
                        "text_authored_by": "backend",
                    },
                    {},
                )
        else:
            proposal = validator(
                message["content"], context, self.config.max_proposal_bytes
            )
        check()
        return ProposalResult(
            proposal,
            self.wall_clock(),
            self.clock() - start,
            tuple(calls),
            tuple(metrics),
            len(metrics) - 1,
            tuple(events),
            prompt_version=self.config.prompt_version,
            contextual_schema_version=self.config.contextual_schema_version,
        )
