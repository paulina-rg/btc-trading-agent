from fastapi import FastAPI

from app.api.router import router
from app.core.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings if settings is not None else Settings()
    application = FastAPI(
        title=config.service_name,
        description=(
            "Proyecto académico BTCUSDT AI Trading Agent, exclusivamente Paper "
            "Trading. Esta API inicial solo informa disponibilidad del backend."
        ),
        version=config.version,
    )
    application.state.settings = config
    application.include_router(router, prefix=config.api_prefix)
    return application


app = create_app()
