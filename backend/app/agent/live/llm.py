"""Original frozen LLM service with resource guards and observed tool evidence."""

import time
from dataclasses import asdict
from threading import Lock
from types import SimpleNamespace

from app.agent.errors import AgentError
from app.agent.live.activation import storage_guard
from app.llm.client import OllamaClient
from app.llm.config import LLMConfig
from app.llm.resources import MemoryGuard, available_physical_bytes
from app.llm.service import LLMService


def resources():
    try:
        storage_guard()
    except AgentError:
        raise OSError("Storage guard failed") from None
    return available_physical_bytes()


class GuardedClient(OllamaClient):
    def __init__(self, config, **kwargs):
        super().__init__(config, **kwargs)
        self.guard = None
        self.first_chat = True
        self.runtime_models = []

    def _request(self, method, endpoint, body=None, deadline=None):
        if endpoint == "/api/chat":
            if self.guard is None:
                raise AgentError("INFERENCE_GUARD_REQUIRED")
            if self.first_chat:
                self.guard.before_load()
                self.first_chat = False
            self.guard.check("before_live_chat")
        result = super()._request(method, endpoint, body, deadline)
        if endpoint == "/api/chat":
            self.guard.check("after_live_chat")
            observed = self.ps(deadline).get("models", [])
            matches = [
                m
                for m in observed
                if isinstance(m, dict) and m.get("name") == self.config.model
            ]
            if len(matches) != 1 or (
                matches[0].get("digest") != self.config.digest
                or matches[0].get("context_length") != 2048
                or matches[0].get("size_vram") != 0
            ):
                raise AgentError("LLM_RUNTIME_IDENTITY_OR_CPU_UNVERIFIED")
            self.runtime_models.append(
                {
                    k: matches[0][k]
                    for k in ("name", "digest", "context_length", "size_vram")
                }
            )
        return result


class LiveLLM:
    def new_guard(self):
        return MemoryGuard(
            self.resource_reader, entry_bytes=self.config.memory_entry_bytes
        )

    def __init__(self, *, transport=None, resource_reader=resources):
        self.config = LLMConfig.load("qwen3-4b-2048-grounded-v1")
        self.client = GuardedClient(self.config, transport=transport)
        self.resource_reader = resource_reader
        self.lock = Lock()
        self.events = []
        self.service = LLMService(self.client, diagnostic_observer=self._observe)

    def _observe(self, stage, payload, timing):
        if stage == "tools":
            payload = {"tool_calls": payload.get("tool_calls", [])}
        elif stage == "proposal":
            payload = {
                "content": payload.get("content"),
                "tool_calls": payload.get("tool_calls", []),
            }
        # No thinking field is retained. prepared_final and selection originate
        # from the frozen service, not reconstructed tool calls.
        self.events.append({"stage": stage, "payload": payload, "timing": timing})

    def verify_identity(self):
        self.client.verify(time.monotonic() + 20)
        return self.client.ps(time.monotonic() + 10)

    def propose(self, context):
        if not self.lock.acquire(blocking=False):
            raise AgentError("PROPOSAL_BUSY")
        guard = self.new_guard()
        self.events = []
        self.client.runtime_models = []
        self.client.guard = guard
        self.client.first_chat = True
        try:
            guard.preflight()
            guard.start()
            result = self.service.propose(context)
            guard.check("after_live_proposal")
            prepared = [
                e["payload"] for e in self.events if e["stage"] == "prepared_final"
            ]
            if len(prepared) != 1 or "original_tool_results" not in prepared[0]:
                raise AgentError("LLM_TOOL_EVIDENCE_MISSING")
            return SimpleNamespace(
                proposal=result.proposal,
                obtained=prepared[0]["original_tool_results"],
                evidence={
                    "result": asdict(result)
                    | {
                        "proposal": result.proposal.model_dump(mode="json"),
                        "generated_at": result.generated_at.isoformat(),
                    },
                    "events": list(self.events),
                    "model": self.config.model,
                    "digest": self.config.digest,
                    "resources": guard.snapshot(),
                    "runtime_models": list(self.client.runtime_models),
                    "transport": "SIMULATED_HTTP"
                    if type(self.client._http._transport).__name__ == "MockTransport"
                    else "LOCAL_HTTP",
                },
            )
        finally:
            # A resource/deadline error does not cancel an already sent HTTP call.
            # Keep all guards until the original service actually relinquishes work.
            while self.service._lock.locked():
                time.sleep(0.05)
            guard.close()
            self.client.guard = None
            self.lock.release()

    def close(self):
        if self.lock.locked() or self.service._lock.locked():
            raise AgentError("LLM_STILL_ACTIVE")
        self.client.close()
