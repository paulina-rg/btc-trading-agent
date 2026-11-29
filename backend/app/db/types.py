"""Representaciones exactas y estables para SQLite."""

import math
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Float, Text
from sqlalchemy.types import TypeDecorator


class ExactDecimal(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (Decimal, str, int)):
            raise ValueError("Expected exact decimal input")
        number = Decimal(value)
        if not number.is_finite():
            raise ValueError("Finite decimal required")
        if number == 0:
            return "0"
        result = format(number, "f")
        return result.rstrip("0").rstrip(".") if "." in result else result

    def process_result_value(self, value, dialect):
        return None if value is None else Decimal(value)


class UUIDText(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        return None if value is None else str(UUID(str(value)))

    def process_result_value(self, value, dialect):
        return None if value is None else UUID(value)


class UTCInstant(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if not isinstance(value, datetime) or value.utcoffset() is None:
            raise ValueError("Aware datetime required")
        return value.astimezone(UTC).isoformat(timespec="microseconds")

    def process_result_value(self, value, dialect):
        return None if value is None else datetime.fromisoformat(value)


class FiniteFloat(TypeDecorator):
    impl = Float
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None and (isinstance(value, bool) or not math.isfinite(value)):
            raise ValueError("Finite float required")
        return value
