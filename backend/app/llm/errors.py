from enum import StrEnum

from app.schemas.events import EventCode


class Failure(StrEnum):
    CONFIG = "unsafe_configuration"
    CONTEXT = "inconsistent_context"
    UNAVAILABLE = "unavailable"
    TIMEOUT = "timeout"
    BUDGET = "budget_exhausted"
    BUSY = "busy"
    MISSING = "model_missing"
    MODEL = "model_mismatch"
    DIGEST = "digest_mismatch"
    HTTP = "http_failure"
    OUTER = "invalid_response"
    JSON = "invalid_proposal_json"
    PROPOSAL_CONTEXT = "proposal_context_mismatch"
    TOOL = "unknown_tool"
    ARGUMENTS = "invalid_tool_arguments"
    LIMIT = "tool_limit"
    SOURCES = "missing_sources"
    TRUNCATED = "truncated_generation"
    SIZE = "size_limit"
    RESOURCE = "insufficient_physical_memory"


class LLMError(Exception):
    """Solo categoría segura, nunca payloads ni errores Pydantic crudos."""

    def __init__(self, failure: Failure):
        self.failure = failure
        super().__init__(failure.value)

    @property
    def event_code(self):
        if self.failure == Failure.JSON:
            return EventCode.LLM_INVALID_JSON
        if self.failure in (Failure.UNAVAILABLE, Failure.TIMEOUT, Failure.MISSING):
            return EventCode.LLM_UNAVAILABLE
        return EventCode.INTERNAL_FAILURE
