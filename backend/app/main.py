import time
from contextlib import asynccontextmanager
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
    controlled_agent=None,
    controlled_background=False,
) -> FastAPI:
    config = settings if settings is not None else Settings()
    security = security if security is not None else SecuritySettings()
    if security.auth_enabled and config.env == "production":
        raise ValueError("Public deployment requires a separate TLS security review")

    @asynccontextmanager
    async def lifespan(application):
        scheduler = monitor = None
        if security.auth_enabled and controlled_agent is not None:
            from app.agent.monitor import Monitor
            from app.agent.scheduler import Scheduler

            controlled_agent.closed = False
            controlled_agent.startup()
            scheduler, monitor = Scheduler(controlled_agent), Monitor(controlled_agent)
            application.state.agent_scheduler = scheduler
            if controlled_background:
                scheduler.start()
                monitor.start()
        try:
            yield
        finally:
            if security.auth_enabled and controlled_agent is not None:
                controlled_agent.shutdown()
                scheduler_clean = scheduler.stop()
                monitor_clean = monitor.stop()
                clean = scheduler_clean and monitor_clean
                application.state.agent_shutdown_complete = clean
                if (
                    not clean
                    or controlled_agent.guard.locked()
                    or (
                        hasattr(controlled_agent, "preparation")
                        and controlled_agent.preparation.locked()
                    )
                ):
                    # No claim that a running inference was terminated.
                    raise RuntimeError("Controlled worker still active after shutdown")
                controlled_agent.broker.close()
                if hasattr(controlled_agent, "close"):
                    controlled_agent.close()

    application = FastAPI(
        title=config.service_name,
        description=(
            "Proyecto académico BTCUSDT AI Trading Agent, exclusivamente Paper "
            "Trading. Esta API inicial solo informa disponibilidad del backend."
        ),
        version=config.version,
        lifespan=lifespan,
        docs_url=None if security.auth_enabled else "/docs",
        redoc_url=None if security.auth_enabled else "/redoc",
    )
    application.state.settings = config
    application.state.agent = controlled_agent if security.auth_enabled else None
    application.state.agent_scheduler = None
    application.state.security = SecurityState(
        security, clock, wall_clock, diagnostic_executor
    )
    application.include_router(router, prefix=config.api_prefix)
    if security.auth_enabled:
        from app.api.routes.agent import router as agent_router
        from app.api.routes.auth import router as auth_router
        from app.api.routes.dashboard import router as dashboard_router
        from app.api.routes.diagnostic import router as diagnostic_router
        from app.api.security_docs import install_security_openapi

        application.include_router(auth_router, prefix=config.api_prefix)
        application.include_router(diagnostic_router, prefix=config.api_prefix)
        application.include_router(agent_router, prefix=config.api_prefix)
        application.include_router(dashboard_router, prefix=config.api_prefix)
        install_security_openapi(application)
    application.add_middleware(
        SensitiveBoundary, application=application, prefix=config.api_prefix
    )
    return application


app = create_app()
