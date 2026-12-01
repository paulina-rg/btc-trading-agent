"""Process-only security settings; public construction sanitizes all failures."""

import hmac
import re

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class SecuritySettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, hide_input_in_errors=True)

    auth_enabled: bool = False
    admin_auth_secret: SecretStr = SecretStr("")
    llm_gateway_api_key: SecretStr = SecretStr("")

    def __init__(self, **values):
        try:
            super().__init__(**values)
            if self.auth_enabled:
                keys = (
                    self.admin_auth_secret.get_secret_value(),
                    self.llm_gateway_api_key.get_secret_value(),
                )
                for key in keys:
                    # Exact encoding produced by token_urlsafe(32); entropy is an
                    # operator obligation, not something a regex can establish.
                    if (
                        not re.fullmatch(r"[A-Za-z0-9_-]{42}[AEIMQUYcgkosw048]", key)
                        or len(set(key)) < 12
                        or any(s in key.lower() for s in ("placeholder", "changeme"))
                    ):
                        raise ValueError
                if hmac.compare_digest(*keys):
                    raise ValueError
        except Exception:
            raise ValueError("Invalid security configuration") from None
