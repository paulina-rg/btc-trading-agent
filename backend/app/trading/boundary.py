"""Backend-owned temporary databases; never adopts a caller path or runtime DB."""

from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from alembic import command
from alembic.config import Config

from app.db.session import ROOT, DatabaseSettings, make_engine
from app.trading.errors import SimulationError

_CONSTRUCTION = object()


class ControlledSimulation:
    def __init__(self, key, directory):
        if key is not _CONSTRUCTION:
            raise SimulationError("UNAUTHORIZED_DATABASE")
        self._directory = Path(directory)
        self._path = self._directory / "controlled.sqlite3"
        self._active = True
        self.engine = self._engine()
        self._engines = [self.engine]
        # Factory always creates a fresh, empty database, not an adopted file.
        with self.engine.connect() as connection:
            cfg = Config(str(ROOT / "backend/alembic.ini"))
            cfg.attributes["connection"] = connection
            command.upgrade(cfg, "head")

    def _engine(self):
        if not self._active or not self._directory.is_dir():
            raise SimulationError("CLOSED_SIMULATION")
        return make_engine(DatabaseSettings(sqlite_path=self._path))

    def broker(self):
        from app.trading.service import PaperBroker

        engine = self._engine()
        self._engines.append(engine)
        return PaperBroker(_CONSTRUCTION, self, engine)


@contextmanager
def controlled_simulation():
    cache = ROOT / ".cache" / "paper-014"
    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="controlled-", dir=cache) as directory:
        boundary = ControlledSimulation(_CONSTRUCTION, directory)
        try:
            yield boundary
        finally:
            boundary._active = False
            for engine in boundary._engines:
                engine.dispose()
