from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class MarketSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MEXC_", env_file=None, extra="forbid", frozen=True
    )
    base_url: Literal["https://api.mexc.com"] = "https://api.mexc.com"
    timeout_seconds: float = Field(default=10, gt=0, le=60, allow_inf_nan=False)
    # Tres intentos TOTALES: inicial + como máximo dos reintentos.
    max_attempts: int = Field(default=3, ge=1, le=3)
    backoff_seconds: float = Field(default=1, gt=0, le=10, allow_inf_nan=False)

    @field_validator(
        "timeout_seconds", "max_attempts", "backoff_seconds", mode="before"
    )
    @classmethod
    def reject_booleans(cls, value):
        if isinstance(value, bool):
            raise ValueError("Boolean is not a numeric setting")
        return value
