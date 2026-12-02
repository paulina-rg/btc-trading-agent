"""Authentication dependencies and bounded sensitive-request ASGI boundary."""

import hmac
import json
import logging
import re
import threading
from collections import deque
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import HTTPException, Request
from starlette.responses import JSONResponse

from app.core.sessions import FailureLimiter, Sessions
from app.schemas.events import EventCode

COOKIE = "btc_agent_session"
ORIGINS = frozenset(
    f"http://{host}:{port}"
    for host in ("127.0.0.1", "localhost")
    for port in (8000, 5173, 4173)
)
HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}
logger = logging.getLogger("app.security")


class SecurityState:
    def __init__(self, config, clock, wall_clock, executor):
        self.config = config
        self.sessions = Sessions(clock, wall_clock)
        self.login_limit = FailureLimiter(clock)
        self.gateway_limit = FailureLimiter(clock)
        self.control_limit = FailureLimiter(clock)
        self.events = deque(maxlen=256)
        self.lock = threading.Lock()
        self.diagnostic_lock = threading.Lock()
        self.executor = executor

    def event(self, category, accepted=False):
        record = dict(
            timestamp=datetime.now(UTC).isoformat(),
            component="security",
            code="AUTH_ACCEPTED" if accepted else EventCode.AUTH_REJECTED.value,
            category=category,
            correlation_id=str(uuid4()),
            result="accepted" if accepted else "rejected",
        )
        with self.lock:
            self.events.append(record)
        logger.info("security_event %s", json.dumps(record))


def reject(request, status, category, retry=0):
    request.app.state.security.event(category)
    headers = {"Retry-After": str(retry)} if retry else None
    raise HTTPException(status, "Request rejected", headers=headers)


def single_header(request, name):
    values = request.headers.getlist(name)
    if len(values) > 1:
        reject(request, 400, "ambiguous_header")
    return values[0] if values else ""


def require_origin(request: Request):
    if single_header(request, "origin") not in ORIGINS:
        reject(request, 403, "origin_invalid")


def session_cookie(request):
    # Starlette's ordinary cookie parser silently accepts duplicate cookie names.
    values = []
    for header in request.headers.getlist("cookie"):
        for part in header.split(";"):
            name, sep, value = part.strip().partition("=")
            if sep and name == COOKIE:
                values.append(value)
    if len(values) > 1:
        reject(request, 400, "ambiguous_cookie")
    value = values[0] if values else ""
    return value if re.fullmatch(r"[A-Za-z0-9_-]{43}", value) else ""


def require_admin_session(request: Request):
    state = request.app.state.security
    if not state.config.auth_enabled:
        reject(request, 503, "auth_disabled")
    if "admin_session" in request.scope:
        return request.scope["admin_session"]
    session, reason = state.sessions.resolve(session_cookie(request))
    if session is None:
        reject(request, 401, reason)
    request.scope["admin_session"] = session
    return session


def require_admin_csrf(request: Request):
    session = require_admin_session(request)
    if request.scope.get("admin_csrf_valid"):
        return session
    require_origin(request)
    token = single_header(request, "x-csrf-token")
    if not hmac.compare_digest(token.encode(), session.csrf.encode()):
        reject(request, 403, "csrf_invalid")
    request.scope["admin_csrf_valid"] = True
    return session


def renew_admin_activity(request: Request, current):
    session, reason = request.app.state.security.sessions.touch(
        session_cookie(request), current
    )
    if session is None:
        reject(request, 401, reason)
    return session


def require_gateway_api_key(request: Request):
    state = request.app.state.security
    if not state.config.auth_enabled:
        reject(request, 503, "auth_disabled")
    retry = state.gateway_limit.check()
    if retry:
        reject(request, 429, "gateway_rate_limit", retry)
    values = request.headers.getlist("x-api-key")
    key = values[0] if len(values) == 1 else ""
    expected = state.config.llm_gateway_api_key.get_secret_value()
    if not hmac.compare_digest(key.encode(), expected.encode()):
        retry = state.gateway_limit.check(failed=True)
        reject(request, 429 if retry else 401, "gateway_rejected", retry)


def duplicate_free(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


class SensitiveBoundary:
    """Authenticate gateway before receiving even one body byte."""

    def __init__(self, app, application, prefix):
        self.app = app
        self.application = application
        self.prefix = prefix

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope["path"]
        financial = path.startswith(
            tuple(
                self.prefix + p
                for p in (
                    "/agent",
                    "/market",
                    "/portfolio",
                    "/decisions",
                    "/orders",
                    "/equity",
                    "/events",
                    "/dashboard",
                )
            )
        )
        sensitive = financial or path.startswith(
            (self.prefix + "/auth", self.prefix + "/llm")
        )
        request = Request(scope, receive)
        scope["app"] = self.application

        async def secure_send(message):
            if sensitive and message["type"] == "http.response.start":
                message["headers"] += [
                    (k.lower().encode(), v.encode()) for k, v in HEADERS.items()
                ]
            await send(message)

        try:
            # Host includes exact optional local port; never trust proxy headers.
            hosts = request.headers.getlist("host")
            if (sensitive or self.application.state.security.config.auth_enabled) and (
                len(hosts) != 1
                or not re.fullmatch(
                    r"(?:127\.0\.0\.1|localhost)(?::(?:8000|5173|4173|80))?", hosts[0]
                )
            ):
                reject(request, 400, "host_invalid")
            if sensitive:
                if not self.application.state.security.config.auth_enabled:
                    reject(request, 503, "auth_disabled")
                if path.startswith(self.prefix + "/llm"):
                    require_gateway_api_key(request)
                elif financial:
                    if request.method == "POST":
                        require_admin_csrf(request)
                        retry = self.application.state.security.control_limit.check(
                            failed=True
                        )
                        if retry:
                            reject(request, 429, "control_rate_limit", retry)
                    else:
                        require_admin_session(request)
                elif request.method == "POST":
                    if path == self.prefix + "/auth/login":
                        require_origin(request)
                        retry = self.application.state.security.login_limit.check()
                        if retry:
                            reject(request, 429, "login_rate_limit", retry)
                    else:
                        require_admin_csrf(request)
                if request.query_params and not (financial and request.method == "GET"):
                    reject(request, 400, "query_not_allowed")
                if request.method == "POST":
                    if (
                        single_header(request, "content-type").lower()
                        != "application/json"
                    ):
                        reject(request, 415, "content_type_invalid")
                    length = single_header(request, "content-length")
                    if length and (
                        len(length) > 10 or not length.isascii() or not length.isdigit()
                    ):
                        reject(request, 400, "length_invalid")
                    if request.headers.getlist("transfer-encoding") and length:
                        reject(request, 400, "framing_ambiguous")
                    body = bytearray()
                    while True:
                        message = await receive()
                        if message["type"] != "http.request":
                            reject(request, 400, "body_invalid")
                        chunk = message.get("body", b"")
                        if len(body) + len(chunk) > 4096:
                            reject(request, 413, "body_too_large")
                        body.extend(chunk)
                        if not message.get("more_body", False):
                            break
                    if length and int(length) != len(body):
                        reject(request, 400, "length_mismatch")
                    try:
                        data = json.loads(
                            body.decode("utf-8"),
                            object_pairs_hook=duplicate_free,
                            parse_constant=lambda _: (_ for _ in ()).throw(
                                ValueError()
                            ),
                        )
                    except (ValueError, UnicodeError, RecursionError):
                        reject(request, 400, "json_invalid")
                    scope["security_json"] = data

                    async def replay():
                        return {"type": "http.request", "body": bytes(body)}

                    return await self.app(scope, replay, secure_send)
        except HTTPException as error:
            response = JSONResponse(
                {"detail": error.detail}, error.status_code, headers=error.headers
            )
            return await response(scope, receive, secure_send)
        await self.app(scope, receive, secure_send)
