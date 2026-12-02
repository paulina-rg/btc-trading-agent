"""Test-only loopback composition and file barriers; no production endpoints."""

import json
import os
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "backend/tests")]

import httpx
from app.core.security_config import SecuritySettings
from app.main import create_app
from pytest import MonkeyPatch
from tests.integration.test_validation_018a import persisted_tables
from tests.live_fixtures import assembly


def application():
    directory = Path(os.environ["VALIDATION_018A_WORK"]).resolve()
    if not directory.is_relative_to((ROOT / ".cache/validation-018a").resolve()):
        raise ValueError("Isolated test directory required")
    phase = os.environ["VALIDATION_018A_PHASE"]
    if phase not in ("market", "inference", "finance"):
        raise ValueError("Unknown test phase")
    patch = MonkeyPatch()
    env = assembly(patch, directory, action="BUY")
    agent = env.agent

    def wait_file(name):
        end = time.monotonic() + 45
        while not (directory / name).exists():
            if time.monotonic() >= end:
                raise TimeoutError("Controlled barrier timed out: " + name)
            time.sleep(0.02)

    def barrier():
        (directory / "entered").write_text(phase, "utf-8")
        wait_file("release")

    def worker():
        try:
            wait_file("trigger")
            if phase == "market":
                original = agent.client._http._transport

                def handler(request):
                    if request.url.path == "/api/v3/klines":
                        barrier()
                    return original.handle_request(request)

                agent.client._http._transport = httpx.MockTransport(handler)
            elif phase == "inference":
                env.before_proposal[0] = barrier
            else:
                dispatch = agent._dispatch_request

                def delayed(*args, **kwargs):
                    barrier()
                    return dispatch(*args, **kwargs)

                agent._dispatch_request = delayed
            result = agent.cycle()
            report = {
                "provenance": "CONTROLLED/SYNTHETIC_TEST",
                "phase": phase,
                "result": result,
                "portfolio": agent.broker.inspect(agent.identity),
                "controls": agent.controls.read(),
                "requests": env.requests,
                "tables": persisted_tables(agent),
            }
        except Exception as error:  # noqa: BLE001 - sanitized test-worker diagnostics
            report = {"error_type": type(error).__name__}
        (directory / "outcome.json").write_text(
            json.dumps(report, default=str, indent=2) + "\n", "utf-8"
        )

    threading.Thread(target=worker, daemon=True).start()
    return create_app(
        security=SecuritySettings(), controlled_agent=agent, controlled_background=False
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
