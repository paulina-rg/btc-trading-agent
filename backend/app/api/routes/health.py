from fastapi import APIRouter, Request

from app.core.config import Settings
from app.schemas.health import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["health"])
def health(request: Request) -> HealthResponse:
    """Indica únicamente disponibilidad del backend, sin verificar dependencias."""
    settings: Settings = request.app.state.settings
    return HealthResponse(service=settings.service_name, version=settings.version)
