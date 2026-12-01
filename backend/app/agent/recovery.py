"""Explicit startup recovery. Committed broker records remain authoritative."""

from datetime import UTC, datetime

from sqlalchemy import select

from app.agent.controls import event
from app.db.agent import AgentControl
from app.db.financial import _BROKER_WRITE
from app.db.models import RunRow
from app.db.repositories import RunRepository
from app.db.session import transaction


def recover(controls):
    controls.initialize()
    # Invalidation is committed first, including when reconciliation fails later.
    controls.change("STOPPED", "PROCESS_RECOVERY", recovery=True)
    broker, identity = controls.broker, controls.identity
    with transaction(broker.engine) as session:
        session.info["broker_write"] = _BROKER_WRITE
        control = session.get(AgentControl, identity.portfolio_id)
        report = broker._reconcile(session, identity)
        control.recovery_error = None if report["ok"] else "RECONCILIATION_FAILED"
        runs = list(
            session.scalars(
                select(RunRow).where(
                    RunRow.portfolio_id == identity.portfolio_id,
                    RunRow.status == "IN_PROGRESS",
                )
            )
        )
        repository = RunRepository(session)
        for row in runs:
            run = repository.get(row.run_id)
            terminal = type(run).model_validate(
                run.model_dump()
                | dict(
                    status="CANCELLED",
                    finished_at=max(datetime.now(UTC), run.started_at),
                )
            )
            repository.finish_attempt(terminal)
            event(
                session,
                identity,
                controls.clock(),
                "INTERRUPTED_CANCELLED",
                control.generation,
                run_id=run.run_id,
            )
        event(
            session,
            identity,
            controls.clock(),
            "RECOVERY_CHECKED",
            control.generation,
            {"ok": report["ok"], "errors": report["errors"], "cancelled": len(runs)},
        )
        return report
