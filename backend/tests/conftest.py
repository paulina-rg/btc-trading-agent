import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings


@pytest.fixture(autouse=True)
def isolate_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "APP_SERVICE_NAME",
        "APP_VERSION",
        "APP_ENV",
        "APP_API_PREFIX",
        "AUTH_ENABLED",
        "ADMIN_AUTH_SECRET",
        "LLM_GATEWAY_API_KEY",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def client(isolate_environment):
    from app.main import create_app

    with TestClient(create_app(Settings())) as test_client:
        yield test_client
