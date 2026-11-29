"""Migraciones explícitas; comparte PRAGMA con aplicación sin importar FastAPI."""

from alembic import context

from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.session import DatabaseSettings, make_engine

if context.is_offline_mode():
    raise RuntimeError("Use online migrations with an explicit SQLite path")
engine = make_engine(DatabaseSettings())
try:
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
finally:
    engine.dispose()
