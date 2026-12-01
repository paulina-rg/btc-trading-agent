"""Authenticated, internally injected controlled integration. Default: 503."""

from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from pydantic import Field
from sqlalchemy import inspect, select

from app.agent.api_contracts import (
    ControlResponse,
    DecisionsResponse,
    EquityResponse,
    EventsResponse,
    OrdersResponse,
    PortfolioResponse,
    ProposalResponse,
    SnapshotResponse,
    StatusResponse,
)
from app.agent.errors import AgentError
from app.agent.executions import execution_history
from app.api.routes.auth import parse
from app.core.security import renew_admin_activity, require_admin_session
from app.db.agent import AgentEvidence
from app.db.models import DecisionRow, SnapshotRow
from app.db.session import transaction
from app.schemas.auth import EmptyRequest
from app.schemas.common import Contract

router = APIRouter(tags=["controlled 015.A (real dependencies unavailable)"])


class ContextRequest(Contract):
    context_id: UUID


class Page(Contract):
    limit: int = Field(default=50, strict=True, ge=1, le=100)
    offset: int = Field(default=0, strict=True, ge=0, le=10000)


def integration(request):
    agent = request.app.state.agent
    if agent is None or agent.closed:
        raise HTTPException(503, {"code": "CONTROLLED_INTEGRATION_UNAVAILABLE"})
    return agent


def accepted(request, result):
    renew_admin_activity(request, require_admin_session(request))
    return result


def no_query(request):
    if request.query_params:
        raise HTTPException(422, {"code": "QUERY_INVALID"})


@router.get("/agent/status", response_model=StatusResponse)
def status(request: Request):
    no_query(request)
    result = integration(request).controls.read()
    result.pop("signature", None)
    return accepted(request, result)


def control(request, target):
    no_query(request)
    parse(request, EmptyRequest)
    agent = integration(request)
    try:
        result = agent.controls.change(target)
    except AgentError as error:
        raise HTTPException(503, {"code": error.code}) from None
    if target == "RUNNING" and request.app.state.agent_scheduler is not None:
        request.app.state.agent_scheduler.notify_start()
    return accepted(request, result)


@router.post("/agent/start", response_model=ControlResponse)
def start(request: Request):
    return control(request, "RUNNING")


@router.post("/agent/pause", response_model=ControlResponse)
def pause(request: Request):
    return control(request, "PAUSED")


@router.post("/agent/stop", response_model=ControlResponse)
def stop(request: Request):
    return control(request, "STOPPED")


@router.get("/market/snapshot", response_model=SnapshotResponse)
def snapshot(request: Request):
    no_query(request)
    result = integration(request).last_snapshot
    if result is None:
        raise HTTPException(404, {"code": "NO_SNAPSHOT"})
    return accepted(request, {"provenance": "SYNTHETIC_FIXTURE", "snapshot": result})


@router.get("/portfolio", response_model=PortfolioResponse)
def portfolio(request: Request):
    no_query(request)
    agent = integration(request)
    return accepted(
        request,
        {"provenance": "CONTROLLED_015A", **agent.broker.inspect(agent.identity)},
    )


def pagination(request):
    params = request.query_params
    if any(len(params.getlist(key)) != 1 for key in params) or set(params) - {
        "limit",
        "offset",
    }:
        raise HTTPException(422, {"code": "PAGINATION_INVALID"})
    try:
        if any(
            not v.isascii() or not v.isdigit() or len(v) > 5 for v in params.values()
        ):
            raise ValueError
        page = Page.model_validate({key: int(value) for key, value in params.items()})
    except ValueError:
        raise HTTPException(422, {"code": "PAGINATION_INVALID"}) from None
    return page


def history(request, model, order):
    page = pagination(request)
    agent = integration(request)
    with transaction(agent.broker.engine) as session:
        rows = session.scalars(
            select(model)
            .where(model.portfolio_id == agent.identity.portfolio_id)
            .order_by(*order)
            .offset(page.offset)
            .limit(page.limit)
        ).all()
        data = [
            {column.key: getattr(row, column.key) for column in inspect(model).columns}
            for row in rows
        ]
        if model is DecisionRow:
            from app.db.repositories import EvidenceRepository

            data = [
                EvidenceRepository(session)
                .get_decision(row.decision_id)
                .model_dump(mode="json")
                for row in rows
            ]
        data = jsonable_encoder(data, custom_encoder={Decimal: str})
    return accepted(
        request,
        {
            "items": data,
            "limit": page.limit,
            "offset": page.offset,
            "provenance": "CONTROLLED_015A",
        },
    )


@router.get("/decisions", response_model=DecisionsResponse)
def decisions(request: Request):
    return history(
        request, DecisionRow, (DecisionRow.decided_at, DecisionRow.decision_id)
    )


@router.get("/orders", response_model=OrdersResponse)
def orders(request: Request):
    page = pagination(request)
    agent = integration(request)
    try:
        items = execution_history(
            agent.broker, agent.identity, limit=page.limit, offset=page.offset
        )
    except AgentError as error:
        raise HTTPException(503, {"code": error.code}) from None
    return accepted(
        request,
        {
            "items": items,
            "limit": page.limit,
            "offset": page.offset,
            "provenance": "CONTROLLED_015A",
        },
    )


@router.get("/equity", response_model=EquityResponse)
def equity(request: Request):
    return history(
        request,
        SnapshotRow,
        (
            SnapshotRow.valued_at,
            SnapshotRow.recorded_at,
            SnapshotRow.equity_snapshot_id,
        ),
    )


@router.get("/events", response_model=EventsResponse)
def events(request: Request):
    return history(
        request, AgentEvidence, (AgentEvidence.at, AgentEvidence.evidence_id)
    )


@router.post("/llm/propose", response_model=ProposalResponse)
def propose(request: Request):
    agent = integration(request)
    payload = parse(request, ContextRequest)
    try:
        result = agent.gate.propose(payload.context_id)
    except AgentError as error:
        request.app.state.security.event(error.code)
        raise HTTPException(409, {"code": error.code}) from None
    except Exception:
        raise HTTPException(502, {"code": "PROPOSAL_FAILED"}) from None
    return {
        "provenance": "CONTROLLED_EXECUTOR",
        "diagnostic_only": True,
        "proposal": result.proposal.model_dump(mode="json"),
    }
