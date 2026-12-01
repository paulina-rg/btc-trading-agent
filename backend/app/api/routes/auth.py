import hmac

from fastapi import APIRouter, Depends, Request, Response
from pydantic import ValidationError

from app.core.security import (
    COOKIE,
    reject,
    renew_admin_activity,
    require_admin_csrf,
    require_admin_session,
    session_cookie,
)
from app.core.sessions import ABSOLUTE
from app.schemas.auth import EmptyRequest, LoginRequest, SessionResponse

router = APIRouter(prefix="/auth", tags=["authentication"])


def parse(request, model):
    try:
        return model.model_validate(request.scope.get("security_json"))
    except (ValidationError, ValueError, TypeError):
        reject(request, 422, "contract_invalid")


@router.post("/login", response_model=SessionResponse)
def login(request: Request, response: Response):
    state = request.app.state.security
    payload = parse(request, LoginRequest)
    if not hmac.compare_digest(
        payload.secret.get_secret_value().encode("utf-8", "surrogatepass"),
        state.config.admin_auth_secret.get_secret_value().encode(),
    ):
        retry = state.login_limit.check(failed=True)
        reject(request, 429 if retry else 401, "login_rejected", retry)
    created = state.sessions.create(session_cookie(request))
    if created is None:
        reject(request, 429, "session_capacity", 60)
    token, session = created
    response.set_cookie(
        COOKIE,
        token,
        max_age=ABSOLUTE,
        httponly=True,
        samesite="strict",
        secure=False,
        path=request.app.state.settings.api_prefix,
    )
    state.event("login_success", accepted=True)
    return state.sessions.describe(session)


@router.get("/session", response_model=SessionResponse)
def session(request: Request, current=Depends(require_admin_session)):
    accepted = renew_admin_activity(request, current)
    return request.app.state.security.sessions.describe(accepted)


@router.post("/logout", status_code=204)
def logout(request: Request, current=Depends(require_admin_csrf)):
    parse(request, EmptyRequest)
    state = request.app.state.security
    revoked, reason = state.sessions.revoke_valid(session_cookie(request), current)
    if not revoked:
        reject(request, 401, reason)
    state.event("logout", accepted=True)
    response = Response(status_code=204)
    response.delete_cookie(
        COOKIE,
        path=request.app.state.settings.api_prefix,
        httponly=True,
        samesite="strict",
        secure=False,
    )
    return response
