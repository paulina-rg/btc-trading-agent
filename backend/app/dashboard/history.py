"""Bounded passive history, preserving legacy ordering without activity renewal."""

from decimal import Decimal

from fastapi.encoders import jsonable_encoder
from sqlalchemy import inspect, select

from app.agent.executions import execution_history
from app.db.agent import AgentEvidence
from app.db.models import DecisionRow, SnapshotRow
from app.db.repositories import EvidenceRepository
from app.db.session import transaction


def read_history(agent, resource, page):
    if resource == "orders":
        items = execution_history(
            agent.broker, agent.identity, limit=page.limit, offset=page.offset
        )
    else:
        model, order = {
            "decisions": (
                DecisionRow,
                (DecisionRow.decided_at, DecisionRow.decision_id),
            ),
            "equity": (
                SnapshotRow,
                (
                    SnapshotRow.valued_at,
                    SnapshotRow.recorded_at,
                    SnapshotRow.equity_snapshot_id,
                ),
            ),
            "events": (AgentEvidence, (AgentEvidence.at, AgentEvidence.evidence_id)),
        }[resource]
        with transaction(agent.broker.engine) as session:
            rows = session.scalars(
                select(model)
                .where(model.portfolio_id == agent.identity.portfolio_id)
                .order_by(*order)
                .offset(page.offset)
                .limit(page.limit)
            ).all()
            if model is DecisionRow:
                items = [
                    EvidenceRepository(session)
                    .get_decision(row.decision_id)
                    .model_dump(mode="json")
                    for row in rows
                ]
            else:
                items = [
                    {
                        column.key: getattr(row, column.key)
                        for column in inspect(model).columns
                        if column.key != "payload"
                    }
                    for row in rows
                ]
                if model is AgentEvidence:
                    for item in items:
                        item[
                            "payload"
                        ] = {}  # No arbitrary internal evidence in UI history.
            items = jsonable_encoder(items, custom_encoder={Decimal: str})
    return dict(
        items=items, limit=page.limit, offset=page.offset, provenance=agent.provenance
    )
