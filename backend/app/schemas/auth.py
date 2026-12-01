from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    secret: SecretStr = Field(min_length=1, max_length=128)


class EmptyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class SessionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    authenticated: Literal[True] = True
    role: Literal["admin"] = "admin"
    csrf_token: str
    created_at: datetime
    last_activity: datetime
    absolute_expires_at: datetime
    idle_timeout_seconds: int
    expires_in_seconds: float
