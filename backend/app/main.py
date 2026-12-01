import time
from datetime import UTC, datetime

from fastapi import FastAPI

from app.api.router import router
from app.core.config import Settings
from app.core.security import SecurityState, SensitiveBoundary
from app.core.security_config import SecuritySettings


def create_app(
    settings: Settings | None = None,
    *,
    security=None,
    clock=time.monotonic,
    wall_clock=lambda: datetime.now(UTC),
    diagnostic_executor=None,
) -> FastAPI:
    config = settings if settings is not None else Settings()
    security = security if security is not None else SecuritySettings()
    if security.auth_enabled and config.env == "production":
        raise ValueError("Public deployment requires a separate TLS security review")
    application = FastAPI(
        title=config.service_name,
        description=(
            "Proyecto académico BTCUSDT AI Trading Agent, exclusivamente Paper "
            "Trading. Esta API inicial solo informa disponibilidad del backend."
        ),
        version=config.version,
        docs_url=None if security.auth_enabled else "/docs",
        redoc_url=None if security.auth_enabled else "/redoc",
    )
    application.state.settings = config
    application.state.security = SecurityState(
        security, clock, wall_clock, diagnostic_executor
    )
    application.include_router(router, prefix=config.api_prefix)
    if security.auth_enabled:
        from app.api.routes.auth import router as auth_router
        from app.api.routes.diagnostic import router as diagnostic_router
        from app.api.security_docs import install_security_openapi

        application.include_router(auth_router, prefix=config.api_prefix)
        application.include_router(diagnostic_router, prefix=config.api_prefix)
        install_security_openapi(application)
    application.add_middleware(
        SensitiveBoundary, application=application, prefix=config.api_prefix
    )
    return application


app = create_app()
