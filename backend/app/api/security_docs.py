"""Documentation only: no request parsing, credential checks or limiter calls."""

from fastapi.openapi.utils import get_openapi

from app.schemas.auth import EmptyRequest, LoginRequest

COOKIE_SCHEME = "AdminSession"
CSRF_SCHEME = "AdminCSRF"
GATEWAY_SCHEME = "GatewayAPIKey"


def install_security_openapi(application):
    def openapi():
        if application.openapi_schema is not None:
            return application.openapi_schema
        schema = get_openapi(
            title=application.title,
            version=application.version,
            description=application.description,
            routes=application.routes,
        )
        components = schema.setdefault("components", {})
        models = components.setdefault("schemas", {})
        for model in (LoginRequest, EmptyRequest):
            models[model.__name__] = model.model_json_schema()
        components["securitySchemes"] = {
            COOKIE_SCHEME: {
                "type": "apiKey",
                "in": "cookie",
                "name": "btc_agent_session",
                "description": (
                    "Opaque admin session. Does not authorize the LLM gateway "
                    "or financial operations."
                ),
            },
            CSRF_SCHEME: {
                "type": "apiKey",
                "in": "header",
                "name": "X-CSRF-Token",
                "description": (
                    "Session-bound CSRF token, required together with the admin "
                    "cookie on mutations."
                ),
            },
            GATEWAY_SCHEME: {
                "type": "apiKey",
                "in": "header",
                "name": "X-API-Key",
                "description": (
                    "Independent private gateway key. Does not authorize "
                    "administrative or financial operations."
                ),
            },
        }
        prefix = application.state.settings.api_prefix
        common = {
            400: "Malformed or ambiguous request",
            401: "Missing or invalid credential/session",
            403: "Invalid Origin or CSRF",
            413: "Request exceeds 4096 bytes",
            415: "application/json required",
            422: "Invalid request contract (sanitized)",
            429: "Rate or session capacity limit; Retry-After provided",
            503: "Authentication disabled or diagnostic unavailable",
        }
        operations = (
            (
                "/auth/login",
                "post",
                LoginRequest,
                [],
                "Admin login. Exact local Origin required. Returns HttpOnly "
                "cookie and SessionResponse; never a reusable session token in JSON.",
            ),
            (
                "/auth/session",
                "get",
                None,
                [{COOKIE_SCHEME: []}],
                "Validate and renew a live admin session. Returns SessionResponse "
                "including session-bound CSRF.",
            ),
            (
                "/auth/logout",
                "post",
                EmptyRequest,
                [{COOKIE_SCHEME: [], CSRF_SCHEME: []}],
                "Revoke current session and clear cookie. Cookie AND CSRF plus "
                "exact local Origin required.",
            ),
            (
                "/llm/diagnostic/propose",
                "post",
                EmptyRequest,
                [{GATEWAY_SCHEME: []}],
                "Private synthetic diagnostic only; disabled by default "
                "(503 after authentication). API key checked before body reads; "
                "no financial authorization or real HTTP executor installed.",
            ),
        )
        for path, method, model, security, description in operations:
            operation = schema["paths"][prefix + path][method]
            operation["security"] = security
            operation["description"] = description
            if model is not None:
                operation["requestBody"] = {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": f"#/components/schemas/{model.__name__}"}
                        }
                    },
                }
            statuses = (400, 401, 503) if method == "get" else tuple(common)
            for status in statuses:
                operation["responses"][str(status)] = {"description": common[status]}
            if path == "/llm/diagnostic/propose":
                operation["responses"].update(
                    {
                        "502": {"description": "Invalid diagnostic proposal/response"},
                        "504": {"description": "Diagnostic time budget exceeded"},
                    }
                )
            if method == "post":
                operation["responses"]["429"]["headers"] = {
                    "Retry-After": {
                        "schema": {"type": "integer"},
                        "description": "Seconds before retry",
                    }
                }
            if path.startswith("/auth/") and method == "post":
                operation.setdefault("parameters", []).append(
                    {
                        "name": "Origin",
                        "in": "header",
                        "required": True,
                        "schema": {"type": "string"},
                        "description": (
                            "Exact allowed local browser origin; Referer is not "
                            "a substitute."
                        ),
                    }
                )
        from app.api.routes.agent import ContextRequest

        models["ContextRequest"] = ContextRequest.model_json_schema()
        financial = {
            "/agent/status",
            "/agent/start",
            "/agent/pause",
            "/agent/stop",
            "/market/snapshot",
            "/portfolio",
            "/decisions",
            "/orders",
            "/equity",
            "/events",
            "/llm/propose",
        }
        for path in financial:
            for method, operation in schema["paths"][prefix + path].items():
                gateway = path == "/llm/propose"
                operation["security"] = (
                    [{GATEWAY_SCHEME: []}]
                    if gateway
                    else [{COOKIE_SCHEME: [], CSRF_SCHEME: []}]
                    if method == "post"
                    else [{COOKIE_SCHEME: []}]
                )
                operation["description"] = (
                    "015.A controlled fixtures only; "
                    "real integration unavailable (503). "
                    "No HTTP parameter enables real dependencies. "
                    "Exact money is serialized as strings."
                )
                if path == "/orders":
                    operation["description"] += (
                        " 015.A.1: unified confirmed ledger executions, including "
                        "signal BUY/SELL and STOP_LOSS/TAKE_PROFIT. execution_id is "
                        "the canonical broker receipt ID; "
                        "order_id is null for protection. "
                        "net_cash_amount is positive and exact, "
                        "with DEBIT/CREDIT direction; "
                        "realized_pnl is null for BUY. One ordered, portfolio-filtered "
                        "query is paginated after excluding non-movement receipts. "
                        "Historical PaperOrder remains unchanged."
                    )
                for code, description in common.items():
                    operation["responses"][str(code)] = {"description": description}
                if method == "post":
                    model = ContextRequest if gateway else EmptyRequest
                    operation["requestBody"] = {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "$ref": f"#/components/schemas/{model.__name__}"
                                }
                            }
                        },
                    }
                    if not gateway:
                        operation.setdefault("parameters", []).append(
                            {
                                "name": "Origin",
                                "in": "header",
                                "required": True,
                                "schema": {"type": "string"},
                                "description": "Exact allowed local Origin.",
                            }
                        )
                elif path in {"/decisions", "/orders", "/equity", "/events"}:
                    operation["parameters"] = [
                        {
                            "name": name,
                            "in": "query",
                            "schema": {
                                "type": "integer",
                                "minimum": low,
                                "maximum": high,
                                "default": default,
                            },
                        }
                        for name, low, high, default in (
                            ("limit", 1, 100, 50),
                            ("offset", 0, 10000, 0),
                        )
                    ]
        for path in (
            "/dashboard",
            "/dashboard/decisions/{decision_id}",
            "/dashboard/history/{resource}",
        ):
            operation = schema["paths"][prefix + path]["get"]
            operation["security"] = [{COOKIE_SCHEME: []}]
            operation["description"] = (
                "Passive persisted evidence only. Does not renew idle activity; "
                "no network, inference or financial mutations. "
                "Exact financial decimals are strings."
            )
            for status in (401, 403, 422, 503):
                operation["responses"][str(status)] = {"description": common[status]}
            if path.endswith("{resource}"):
                operation.setdefault("parameters", []).extend(
                    [
                        {
                            "name": name,
                            "in": "query",
                            "schema": {
                                "type": "integer",
                                "minimum": low,
                                "maximum": high,
                                "default": default,
                            },
                        }
                        for name, low, high, default in (
                            ("limit", 1, 100, 50),
                            ("offset", 0, 10000, 0),
                        )
                    ]
                )
        application.openapi_schema = schema
        return schema

    application.openapi = openapi
