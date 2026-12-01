"""Persistent backend-owned TEST databases. No path adoption or live factory."""

import json
import os
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import text

from app.agent.errors import AgentError
from app.db.agent import AgentProvenance
from app.db.session import ROOT, DatabaseSettings, make_engine, transaction
from app.trading.boundary import _CONSTRUCTION, ControlledSimulation

TEST_ROOT = ROOT / ".cache/agent-015a"
REVISION = "b015a0000001"


def acquire_lease(directory):
    handle = (directory / "process.lock").open("a+b")
    handle.seek(0)
    if handle.read(1) == b"":
        handle.write(b"0")
        handle.flush()
    handle.seek(0)
    try:
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        raise AgentError("TEST_DATABASE_IN_USE") from None
    return handle


class PersistentTestSimulation(ControlledSimulation):
    """Application provenance, not protection against privileged local Python/SQL."""

    @classmethod
    def create(cls):
        TEST_ROOT.mkdir(parents=True, exist_ok=True)
        identity = uuid4()
        directory = TEST_ROOT / f"simulation-{identity}"
        directory.mkdir()  # exclusive; never adopt an existing directory
        result = cls(_CONSTRUCTION, directory)
        result._lease = acquire_lease(directory)
        result.simulation_id = identity
        with transaction(result.engine) as session:
            session.add(
                AgentProvenance(
                    simulation_id=identity,
                    kind="CONTROLLED_015A",
                    created_at=datetime.now(UTC),
                )
            )
        (directory / "provenance.json").write_text(
            json.dumps({"simulation_id": str(identity), "kind": "CONTROLLED_015A"}),
            encoding="utf-8",
        )
        return result

    @classmethod
    def reopen(cls, simulation_id):
        identity = UUID(str(simulation_id))
        directory = TEST_ROOT / f"simulation-{identity}"
        path = directory / "controlled.sqlite3"
        manifest = directory / "provenance.json"
        if (
            directory.is_symlink()
            or directory.is_junction()
            or path.is_symlink()
            or manifest.is_symlink()
            or not path.is_file()
            or not manifest.is_file()
            or directory.resolve().parent != TEST_ROOT.resolve()
        ):
            raise AgentError("UNAUTHORIZED_TEST_DATABASE")
        try:
            if json.loads(manifest.read_text(encoding="utf-8")) != {
                "simulation_id": str(identity),
                "kind": "CONTROLLED_015A",
            }:
                raise ValueError
            result = object.__new__(cls)
            result._lease = acquire_lease(directory)
            result._directory, result._path = directory, path
            result._active = True
            result.simulation_id = identity
            result.engine = make_engine(DatabaseSettings(sqlite_path=path))
            result._engines = [result.engine]
            with transaction(result.engine) as session:
                revision = session.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
                rows = list(session.query(AgentProvenance).all())
                if (
                    revision != REVISION
                    or len(rows) != 1
                    or rows[0].simulation_id != identity
                ):
                    raise ValueError
                if session.execute(text("PRAGMA integrity_check")).scalars().all() != [
                    "ok"
                ]:
                    raise ValueError
                if session.execute(text("PRAGMA foreign_key_check")).first():
                    raise ValueError
            return result
        except Exception:
            if "result" in locals():
                result.close()
            raise AgentError("UNAUTHORIZED_TEST_DATABASE") from None

    def integrated_broker(self, clock):
        from app.agent.broker import IntegratedTestBroker

        engine = self._engine()
        self._engines.append(engine)
        return IntegratedTestBroker(_CONSTRUCTION, self, engine, clock)

    def broker(self):
        raise AgentError("INTEGRATED_TEST_BROKER_REQUIRED")

    def close(self):
        self._active = False
        for engine in getattr(self, "_engines", []):
            engine.dispose()
        if getattr(self, "_lease", None) is not None:
            self._lease.close()
