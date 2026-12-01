"""Migraciones explícitas; comparte PRAGMA con aplicación sin importar FastAPI."""

from contextlib import nullcontext

from alembic import context

from app.db import (
    agent,  # noqa: F401
    financial,  # noqa: F401
    models,  # noqa: F401
)
from app.db.base import Base
from app.db.session import DatabaseSettings, make_engine

if context.is_offline_mode():
    raise RuntimeError("Use online migrations with an explicit SQLite path")
provided = context.config.attributes.get("connection")
engine = None if provided is not None else make_engine(DatabaseSettings())
try:
    with (
        nullcontext(provided) if provided is not None else engine.connect()
    ) as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
finally:
    if engine is not None:
        engine.dispose()
