"""Categorías técnicas; el orquestador futuro decidirá eventos y pausas."""

from enum import StrEnum


class Failure(StrEnum):
    TIMEOUT = "timeout"
    CONNECTIVITY = "connectivity"
    TLS = "tls"
    SERVER = "server"
    RATE_LIMIT = "rate_limit"
    BANNED = "banned"
    ACCESS = "access"
    CLIENT = "client"
    REDIRECT = "redirect"
    JSON = "json"
    STRUCTURE = "structure"
    SYMBOL = "symbol"
    INSUFFICIENT = "insufficient"
    STALE = "stale"
    TEMPORAL = "temporal"


class MarketError(ValueError):
    def __init__(self, category: Failure, *, retry_after: float | None = None):
        super().__init__(f"Market failure: {category.value}")
        self.category = category
        self.retry_after = retry_after

    @property
    def event_code(self):
        if self.category in (Failure.RATE_LIMIT, Failure.BANNED):
            return "MARKET_RATE_LIMITED"
        if self.category == Failure.STALE:
            return "MARKET_STALE"
        return "MARKET_UNAVAILABLE"
