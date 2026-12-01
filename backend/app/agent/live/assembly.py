"""Backend-only factory; no environment flag/body constructs financial authority."""

from app.agent.errors import AgentError
from app.agent.live.database import _ASSEMBLY, LiveDatabase
from app.agent.live.runtime import LiveRuntime
from app.core.security_config import SecuritySettings
from app.main import create_app


def create_live_app():
    security = SecuritySettings()
    if not security.auth_enabled:
        raise AgentError("AUTHENTICATION_REQUIRED")
    database = LiveDatabase(_ASSEMBLY, security)
    try:
        runtime = LiveRuntime(database)
        return create_app(
            security=security,
            controlled_agent=runtime,
            controlled_background=True,
        )
    except Exception:
        database.close()
        raise
