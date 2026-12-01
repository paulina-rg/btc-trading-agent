"""Fixed runtime path, exclusive OS lease and explicit durable database identity."""

import json
from datetime import UTC, datetime
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import select

from app.agent.boundary import acquire_lease
from app.agent.errors import AgentError
from app.agent.live.activation import load_activation, storage_guard
from app.db.agent import AgentEvidence, AgentProvenance
from app.db.financial import BrokerAccount
from app.db.models import ExecutionSession, PortfolioRow
from app.db.session import ROOT, DatabaseSettings, make_engine, transaction
from app.risk.types import Identity
from app.trading.boundary import _CONSTRUCTION
from app.trading.service import PaperBroker

_ASSEMBLY = object()
REVISION = "b015a0000001"
RUNTIME_PATH = ROOT / "data/runtime/agent.sqlite3"


class Initializer(PaperBroker):
    """Initialization/inspection only; financial dispatch remains unavailable."""

    initialization_label = "live-paper-v1; public market; virtual funds only"
    initial_reference = "initial capital; first UTC day of new Live Paper portfolio"

    def _dispatch(self, *args, **kwargs):
        raise AgentError("LIVE_EXECUTION_BOUNDARY_REQUIRED")


class LiveDatabase:
    def __init__(self, key, security):
        if key is not _ASSEMBLY or not security.auth_enabled:
            raise AgentError("LIVE_ASSEMBLY_REQUIRED")
        storage_guard()
        activation = load_activation()
        self._active = False
        self._lease = None
        self.engine = None
        self.path = RUNTIME_PATH
        self.runtime_id = uuid4()
        directory = self.path.parent
        # Reject junctions and symbolic aliases before touching a runtime file.
        for parent in (ROOT / "data", directory):
            if parent.is_symlink() or parent.is_junction():
                raise AgentError("RUNTIME_PATH_INVALID")
        directory.mkdir(parents=True, exist_ok=True)
        manifest = directory / "live-paper-v1.json"
        if any(
            p.is_symlink() or p.is_junction()
            for p in (self.path, manifest, directory / "process.lock")
        ):
            raise AgentError("RUNTIME_PATH_INVALID")
        try:
            try:
                self._lease = acquire_lease(directory)
            except OSError:
                raise AgentError("LIVE_DATABASE_IN_USE") from None
            except AgentError as error:
                raise AgentError("LIVE_DATABASE_IN_USE") from error
            exists = self.path.exists()
            if exists != manifest.exists():
                raise AgentError("LIVE_DATABASE_PROVENANCE_MISSING")
            if exists:
                self._reopen(manifest, activation)
            else:
                # Exclusive creation never truncates an existing database.
                with self.path.open("xb"):
                    pass
                self.engine = make_engine(DatabaseSettings(sqlite_path=self.path))
                with self.engine.connect() as connection:
                    config = Config(str(ROOT / "backend/alembic.ini"))
                    config.attributes["connection"] = connection
                    command.upgrade(config, "head")
                self._active = True
                self.identity = Identity(
                    session_id=uuid4(),
                    portfolio_id=uuid4(),
                    mode="LIVE_PAPER",
                    strategy="LLM_AGENT",
                    scenario="OFFICIAL",
                    policy_id="risk-v1",
                    policy_hash=activation.risk_fingerprint,
                )
                broker = Initializer(_CONSTRUCTION, self, self.engine)
                broker.initialize(self.identity, datetime.now(UTC))
                payload = {
                    "kind": "LIVE_PAPER_015B",
                    "identity": self.identity.model_dump(mode="json"),
                    "activation": activation.model_dump(mode="json"),
                }
                with transaction(self.engine) as session:
                    session.add(
                        AgentEvidence(
                            evidence_id=uuid4(),
                            portfolio_id=self.identity.portfolio_id,
                            run_id=None,
                            at=datetime.now(UTC),
                            code="LIVE_PAPER_INITIALIZED",
                            generation=0,
                            payload=payload,
                        )
                    )
                with manifest.open("x", encoding="utf-8") as output:
                    json.dump(payload, output, sort_keys=True)
                    output.write("\n")
            self._active = True
        except Exception:
            # Partial creation is deliberately left for review, never adopted or
            # deleted automatically on a later attempt.
            self.close()
            raise

    def _reopen(self, manifest, activation):
        import sqlite3

        try:
            payload = json.loads(manifest.read_text(encoding="utf-8"))
            self.identity = Identity.model_validate(payload["identity"])
            if payload != {
                "kind": "LIVE_PAPER_015B",
                "identity": self.identity.model_dump(mode="json"),
                "activation": activation.model_dump(mode="json"),
            }:
                raise ValueError
            if (self.identity.mode, self.identity.strategy, self.identity.scenario) != (
                "LIVE_PAPER",
                "LLM_AGENT",
                "OFFICIAL",
            ):
                raise ValueError
            # Read-only check precedes engine creation/migration/financial writes.
            with sqlite3.connect(
                self.path.as_uri() + "?mode=ro", uri=True
            ) as connection:
                if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise ValueError
                if connection.execute("PRAGMA foreign_key_check").fetchall():
                    raise ValueError
                if connection.execute(
                    "SELECT version_num FROM alembic_version"
                ).fetchall() != [(REVISION,)]:
                    raise ValueError
            self.engine = make_engine(DatabaseSettings(sqlite_path=self.path))
            with transaction(self.engine) as session:
                if session.scalars(select(AgentProvenance)).first() is not None:
                    raise ValueError
                accounts = list(session.scalars(select(BrokerAccount)))
                portfolios = list(session.scalars(select(PortfolioRow)))
                sessions = list(session.scalars(select(ExecutionSession)))
                evidence = list(
                    session.scalars(
                        select(AgentEvidence).where(
                            AgentEvidence.code == "LIVE_PAPER_INITIALIZED"
                        )
                    )
                )
                if (len(accounts), len(portfolios), len(sessions), len(evidence)) != (
                    1,
                    1,
                    1,
                    1,
                ):
                    raise ValueError
                if (
                    accounts[0].identity != self.identity.model_dump(mode="json")
                    or portfolios[0].portfolio_id != self.identity.portfolio_id
                    or sessions[0].session_id != self.identity.session_id
                    or sessions[0].label != Initializer.initialization_label
                    or evidence[0].payload != payload
                ):
                    raise ValueError
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error):
            raise AgentError("LIVE_DATABASE_INCOMPATIBLE") from None

    def close(self):
        self._active = False
        if self.engine is not None:
            self.engine.dispose()
        if self._lease is not None:
            self._lease.close()
            self._lease = None
