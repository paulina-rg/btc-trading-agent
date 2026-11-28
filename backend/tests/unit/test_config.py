import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_defaults() -> None:
    assert Settings().model_dump() == {
        "service_name": "btcusdt-ai-trading-agent",
        "version": "0.1.0",
        "env": "development",
        "api_prefix": "/api/v1",
    }


def test_environment_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    values = {
        "APP_SERVICE_NAME": "test-service",
        "APP_VERSION": "0.2.0",
        "APP_ENV": "test",
        "APP_API_PREFIX": "/api/v2",
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    config = Settings()
    assert config.model_dump() == {
        "service_name": "test-service",
        "version": "0.2.0",
        "env": "test",
        "api_prefix": "/api/v2",
    }


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("service_name", ""),
        ("version", ""),
        ("env", "invalid"),
        ("api_prefix", "api/v1"),
        ("api_prefix", "/api/"),
        ("api_prefix", "/api?secret=yes"),
    ],
)
def test_invalid_values(field: str, value: str) -> None:
    with pytest.raises(ValidationError):
        Settings(**{field: value})


def test_no_cached_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    before = Settings()
    monkeypatch.setenv("APP_ENV", "test")
    assert Settings().env == "test"
    assert before.env == "development"
    monkeypatch.delenv("APP_ENV")
    assert Settings().env == "development"


def test_personal_dotenv_is_not_loaded(tmp_path, monkeypatch) -> None:
    (tmp_path / ".env").write_text("APP_ENV=production\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert Settings().env == "development"
