"""Owned subprocess for 015.A tests; never opens a caller database path."""

import json
import os
import sys
from datetime import UTC, datetime
from uuid import uuid4

from agent_fixtures import Clock, assembly
from sqlalchemy import select, text

from app.agent.boundary import PersistentTestSimulation
from app.agent.controls import Controls
from app.agent.recovery import recover
from app.db.financial import _BROKER_WRITE, BrokerAccount, BrokerDaily
from app.db.repositories import RunRepository
from app.db.session import transaction
from app.risk.types import Identity
from app.schemas.agent import AgentRun


def main():
    operation, argument = sys.argv[1:]
    if operation == "create":
        fixture = assembly()
        if fixture.agent.cycle()["status"] != "EXECUTED":
            raise RuntimeError("Synthetic operation failed")
        if argument == "locked":
            from app.agent.monitor import Monitor

            fixture.market.price = "50000"
            Monitor(fixture.agent).tick()
        with transaction(fixture.agent.broker.engine) as session:
            RunRepository(session).reserve(
                AgentRun(
                    run_id=uuid4(),
                    session_id=fixture.identity.session_id,
                    portfolio_id=fixture.identity.portfolio_id,
                    symbol="BTCUSDT",
                    mode="LIVE_PAPER",
                    candle_date=fixture.clock.at.date(),
                    status="IN_PROGRESS",
                    started_at=datetime.now(UTC),
                )
            )
        if argument == "inconsistent":
            with transaction(fixture.agent.broker.engine) as session:
                session.execute(text("UPDATE portfolios SET cash='1'"))
        print(
            json.dumps({"simulation_id": str(fixture.boundary.simulation_id)}),
            flush=True,
        )
        if argument == "uncommitted":
            with transaction(fixture.agent.broker.engine) as session:
                session.info["broker_write"] = _BROKER_WRITE
                session.execute(text("UPDATE portfolios SET cash='1'"))
                os._exit(0)  # owned process only; SQLite must roll this back
        fixture.boundary.close()
    else:
        boundary = PersistentTestSimulation.reopen(argument)
        clock = Clock()
        clock.advance(3601)
        broker = boundary.integrated_broker(clock.now)
        with transaction(broker.engine) as session:
            identity = Identity.model_validate(
                session.scalar(select(BrokerAccount)).identity
            )
        controls = Controls(broker, identity, clock.now, lambda: True)
        report = recover(controls)
        with transaction(broker.engine) as session:
            pending = RunRepository(session).pending_reconciliation()
            daily = [row.evidence for row in session.scalars(select(BrokerDaily))]
        print(
            json.dumps(
                {
                    "recovery": report,
                    "control": controls.read(),
                    "pending": len(pending),
                    "daily": daily,
                    "portfolio": broker.inspect(identity)["portfolio"],
                }
            ),
            flush=True,
        )
        boundary.close()


if __name__ == "__main__":
    main()
