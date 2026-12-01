"""One acquisition boundary shared by the cycle and protective monitor.

The lock protects request admission and persistence of provider restrictions,
not human controls. A request already sent is never claimed to be cancelled.
"""

from threading import Lock

from app.agent.controls import provider_block
from app.agent.errors import AgentError
from app.market.errors import MarketError


class AcquisitionBoundary:
    def __init__(self, controls):
        self.controls = controls
        self._lock = Lock()

    def call(self, method, *, generation, observation=False):
        with self._lock:
            current = self.controls.read()
            allowed = ("RUNNING", "PAUSED") if observation else ("RUNNING",)
            if (
                current["generation"] != generation
                or current["state"]["status"] not in allowed
            ):
                raise AgentError("CONTROL_INVALIDATED")
            if blocked := provider_block(current["cooldown"], self.controls.clock()):
                raise AgentError(blocked)
            try:
                return method()
            except MarketError as error:
                # Persist while still holding admission: another waiting request
                # cannot pass between receipt of 418/429 and its restriction.
                self.controls.market_failure(error)
                raise

    def preflight(self, method):
        """Backend-only read-only admission before START, never a financial permit."""
        with self._lock:
            current = self.controls.read()
            if current["state"]["status"] != "STOPPED":
                raise AgentError("PREFLIGHT_REQUIRES_STOPPED")
            if blocked := provider_block(current["cooldown"], self.controls.clock()):
                raise AgentError(blocked)
            try:
                return method()
            except MarketError as error:
                self.controls.market_failure(error)
                raise

    def prepare(self, method, *, generation):
        with self._lock:
            current = self.controls.read()
            if current["generation"] != generation or current["state"][
                "status"
            ] not in ("STOPPED", "PAUSED"):
                raise AgentError("CONTROL_INVALIDATED")
            if blocked := provider_block(current["cooldown"], self.controls.clock()):
                raise AgentError(blocked)
            try:
                return method()
            except MarketError as error:
                self.controls.market_failure(error)
                raise
