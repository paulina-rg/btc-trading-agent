"""Owned 015.A.1 subprocess: persistent restrictions and authenticated history."""

import json
import sys

from agent_fixtures import LLM, Clock, Forecast, Market, assembly
from sqlalchemy import select

from app.agent.boundary import PersistentTestSimulation
from app.agent.dependencies import ControlledDependencies
from app.agent.errors import AgentError
from app.agent.executions import execution_history
from app.agent.failures import handle_failure
from app.agent.monitor import Monitor
from app.agent.orchestrator import Orchestrator
from app.db.financial import BrokerAccount
from app.db.session import transaction
from app.market.errors import Failure, MarketError
from app.risk.types import Identity


def main():
    operation, value = sys.argv[1:]
    if operation == "create":
        f = assembly()
        try:
            if f.agent.cycle()["status"] != "EXECUTED":
                raise RuntimeError("Synthetic setup failed")
            if value == "history":
                f.market.price = "65000"
                if Monitor(f.agent).tick()["status"] != "EXECUTED":
                    raise RuntimeError("Synthetic close failed")
            else:
                error = (
                    MarketError(Failure.BANNED)
                    if value == "banned"
                    else MarketError(Failure.RATE_LIMIT, retry_after=120)
                )
                handle_failure(
                    f.agent.controls,
                    error,
                    f.agent.controls.read()["generation"],
                    source="MONITOR",
                )
            print(
                json.dumps(
                    {
                        "simulation_id": str(f.boundary.simulation_id),
                        "python_optimization": sys.flags.optimize,
                        "cooldown": f.agent.controls.read()["cooldown"],
                        "items": execution_history(
                            f.agent.broker, f.identity, limit=100, offset=0
                        ),
                    }
                )
            )
        finally:
            f.boundary.close()
        return
    from fastapi.testclient import TestClient

    from app.core.config import Settings
    from app.core.security_config import SecuritySettings
    from app.main import create_app

    boundary = PersistentTestSimulation.reopen(value)
    clock = Clock()
    clock.advance(3601)
    with transaction(boundary.engine) as session:
        identity = Identity.model_validate(
            session.scalar(select(BrokerAccount)).identity
        )
    deps = ControlledDependencies(
        Market(clock), Forecast(clock), LLM(), clock.now, clock.monotonic, lambda: True
    )
    agent = Orchestrator(boundary, identity, deps)
    admin = "Synthetic_Admin_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
    key = "Synthetic_Gateway_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
    app = create_app(
        Settings(),
        security=SecuritySettings(
            auth_enabled=True, admin_auth_secret=admin, llm_gateway_api_key=key
        ),
        controlled_agent=agent,
    )
    try:
        with TestClient(app, base_url="http://localhost:8000") as client:
            client.post(
                "/api/v1/auth/login",
                json={"secret": admin},
                headers={"origin": "http://localhost:8000"},
            )
            history = client.get("/api/v1/orders")
            state = agent.controls.read()
            try:
                start = agent.controls.change("RUNNING")["status"]
            except AgentError as error:
                start = error.code
            print(
                json.dumps(
                    {
                        "http_status": history.status_code,
                        "python_optimization": sys.flags.optimize,
                        "items": history.json()["items"],
                        "control": state,
                        "start": start,
                        "reconciliation": agent.broker.reconcile(identity),
                    }
                )
            )
    finally:
        boundary.close()


if __name__ == "__main__":
    main()
