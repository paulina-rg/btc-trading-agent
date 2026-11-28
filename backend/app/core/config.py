from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Lee solo el entorno del proceso; no carga archivos .env implícitos."""

    model_config = SettingsConfigDict(env_prefix="APP_", env_file=None)

    service_name: str = Field(default="btcusdt-ai-trading-agent", min_length=1)
    version: str = Field(default="0.1.0", min_length=1)
    env: Literal["development", "test", "production"] = "development"
    api_prefix: str = Field(default="/api/v1", pattern=r"^(/[A-Za-z0-9_-]+)+$")
