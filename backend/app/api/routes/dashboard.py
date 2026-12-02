"""Authenticated passive reads; deliberately do not renew idle activity."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request

from app.agent.api_contracts import (
    DecisionsResponse,
    EquityResponse,
    EventsResponse,
    OrdersResponse,
)
from app.agent.errors import AgentError
from app.api.routes.agent import integration, no_query, pagination
from app.core.security import require_admin_session, session_cookie
from app.dashboard.contracts import Dashboard, DecisionDetail
from app.dashboard.history import read_history
from app.dashboard.projection import detail, project
from app.db.models import DecisionRow
from app.db.session import transaction

router = APIRouter(tags=["dashboard passive reads"])


def still_valid(request):
    expected = require_admin_session(request)
    current, _ = request.app.state.security.sessions.resolve(session_cookie(request))
    if current is not expected:
        raise HTTPException(401, "Session expired")


@router.get("/dashboard", response_model=Dashboard)
def dashboard(request: Request):
    require_admin_session(request)
    no_query(request)
    result = project(integration(request))
    still_valid(request)
    return result


@router.get("/dashboard/decisions/{decision_id}", response_model=DecisionDetail)
def decision_detail(request: Request, decision_id: UUID):
    require_admin_session(request)
    no_query(request)
    agent = integration(request)
    with transaction(agent.broker.engine) as session:
        result = detail(
            session, session.get(DecisionRow, decision_id), agent.identity.portfolio_id
        )
    still_valid(request)
    if result is None:
        raise HTTPException(404, "Decision unavailable")
    return result


@router.get(
    "/dashboard/history/{resource}",
    response_model=DecisionsResponse | EquityResponse | EventsResponse | OrdersResponse,
)
def passive_history(
    request: Request, resource: Literal["decisions", "orders", "equity", "events"]
):
    require_admin_session(request)
    page = pagination(request)
    try:
        result = read_history(integration(request), resource, page)
    except AgentError as error:
        raise HTTPException(503, {"code": error.code}) from None
    still_valid(request)
    return result
