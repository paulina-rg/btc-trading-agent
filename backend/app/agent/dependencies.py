"""Internal controlled ports. No request/environment can construct these ports."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol


class ControlledMarket(Protocol):
    def acquire(self): ...
    def quote(self): ...
    def rules(self): ...


@dataclass(frozen=True)
class ControlledDependencies:
    market: ControlledMarket
    forecast: object
    llm: object
    clock: Callable
    monotonic: Callable
    available: Callable
    provenance: str = "SYNTHETIC_FIXTURES_ONLY"

    def verify(self):
        # Only an explicit backend-controlled assembly, never the normal app factory.
        if self.provenance != "SYNTHETIC_FIXTURES_ONLY":
            from app.agent.errors import AgentError

            raise AgentError("TEST_DEPENDENCIES_REQUIRED")
