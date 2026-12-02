"""Loopback-only browser fixture. Never opens the operational database."""

import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "backend/tests")]

from agent_fixtures import assembly
from app.agent.errors import AgentError
from app.core.config import Settings
from app.core.security_config import SecuritySettings
from app.main import create_app


def application():
    fixture = assembly()
    fixture.llm.action = "HOLD_CASH"
    fixture.agent.cycle()  # Existing synthetic services and actual risk/broker.
    agent = fixture.agent
    agent.preparation = threading.Lock()
    agent.ready = agent.model_ready = False
    agent.market_ready_at = None
    agent.preparation_failure = None
    original_change = agent.controls.change

    def change(status, *args, **kwargs):
        if status in ("STOPPED", "PAUSED") and agent.preparation.locked():
            kwargs["recovery"] = True
        return original_change(status, *args, **kwargs)

    agent.controls.change = change

    def start(*, validate_session):
        if not agent.preparation.acquire(blocking=False):
            raise AgentError("PREPARATION_ACTIVE")
        try:
            generation = agent.controls.read()["generation"]
            time.sleep(3)  # Deliberate controlled delay, no dependency calls.
            if not validate_session():
                raise AgentError("ADMIN_SESSION_INVALIDATED")
            agent.ready = agent.model_ready = True
            agent.market_ready_at = fixture.clock.now()
            return agent.controls.change("RUNNING", expected_generation=generation)
        finally:
            agent.preparation.release()

    agent.start = start
    return create_app(
        Settings(),
        security=SecuritySettings(),
        controlled_agent=agent,
        controlled_background=False,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        application(),
        host="127.0.0.1",
        port=8000,
        workers=1,
        proxy_headers=False,
        access_log=False,
        log_level="warning",
    )
