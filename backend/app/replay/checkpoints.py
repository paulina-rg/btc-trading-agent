"""Schema 2: bounded current state and immutable, indexed history streams."""

import os
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from functools import lru_cache
from uuid import UUID, uuid4, uuid5

from app.replay.config import (
    PROVENANCE,
    ROOT,
    canonical,
    fingerprint,
    load_config,
    load_revision,
    source_identity,
    strict_json,
)
from app.replay.data import synthetic_candles
from app.replay.history import BLOB_KEYS, HISTORY_KEYS, History, record_hash

APPLICATION_ID = 170101
PHASES = (
    "DAY_READY",
    "CONTEXT_PREPARED",
    "PREDICTION_STARTED",
    "PREDICTION_PERSISTED",
    "DECISION_COMMITTED",
    "OPEN_REVEALED",
    "OPEN_RESOLVED",
    "CLOSE_REVEALED",
    "PROTECTION_RESOLVED",
    "DAY_FINALIZED",
)


@lru_cache(maxsize=6)
def fixture_identity(fixture="short"):
    return fingerprint([c.model_dump(mode="json") for c in synthetic_candles(fixture)])


class Store:
    def __init__(self, experiment_id):
        self.id = UUID(str(experiment_id))
        self.directory = ROOT / "data/experiments" / str(self.id)
        if self.directory.resolve() != self.directory.absolute():
            raise ValueError("Linked experiment directory forbidden")
        self.path = self.directory / "replay.sqlite3"
        self.manifest_path = self.directory / "manifest.json"
        self._identity_cache = {}
        self._manifest_cache = None
        self._manifest_stamp = None

    @classmethod
    def create(cls, fixture="short"):
        revision = load_revision()
        if fixture not in revision["fixtures"]:
            raise ValueError("Only authorized synthetic fixtures")
        store = cls(uuid4())
        store.directory.mkdir(parents=True, exist_ok=False)
        manifest = dict(
            schema=2,
            experiment_id=str(store.id),
            provenance=PROVENANCE,
            protocol=load_config(),
            protocol_fingerprint=fingerprint(load_config()),
            revision=revision,
            revision_fingerprint=fingerprint(revision),
            fixture=fixture,
            dataset_fingerprint=fixture_identity(fixture),
            target_count=revision["fixtures"][fixture],
            created_at=datetime.now(UTC).isoformat(),
            mode="HISTORICAL_REPLAY",
            composition="BUILTIN_SYNTHETIC_ONLY",
            source_identity=source_identity(),
        )
        manifest["manifest_fingerprint"] = fingerprint(manifest)
        return store.initialize(manifest)

    def initialize(self, manifest):
        store = self
        store.manifest_path.write_text(canonical(manifest) + "\n", encoding="utf-8")
        with sqlite3.connect(store.path) as con:
            con.executescript(f"""
                PRAGMA application_id={APPLICATION_ID}; PRAGMA foreign_keys=ON;
                PRAGMA synchronous=FULL;
                CREATE TABLE identity(singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                manifest TEXT NOT NULL);
                CREATE TABLE journal(sequence INTEGER PRIMARY KEY,
                combination TEXT NOT NULL,
                    target INTEGER NOT NULL,phase TEXT NOT NULL,payload TEXT NOT NULL,
                previous_hash TEXT NOT NULL,event_hash TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                    UNIQUE(combination,target,phase));
                CREATE INDEX journal_heads ON journal(combination,sequence DESC);
                CREATE TABLE blobs(blob_id TEXT PRIMARY KEY,data TEXT NOT NULL);
                CREATE TABLE records(combination TEXT NOT NULL,kind TEXT NOT NULL,
                ordinal INTEGER NOT NULL,
                checkpoint INTEGER NOT NULL REFERENCES journal(sequence),
                target INTEGER NOT NULL,
                external_id TEXT,data TEXT NOT NULL,previous_hash TEXT NOT NULL,
                record_hash TEXT NOT NULL,
                    PRIMARY KEY(combination,kind,ordinal));
                CREATE UNIQUE INDEX records_external
                    ON records(combination,kind,external_id);
                CREATE INDEX records_checkpoint ON records(checkpoint);
                CREATE TABLE failures(attempt INTEGER PRIMARY KEY,
                combination TEXT NOT NULL,
                target INTEGER NOT NULL,phase TEXT NOT NULL,code TEXT NOT NULL,
                recorded_at TEXT NOT NULL);
                CREATE TABLE recoveries(recovery_id INTEGER PRIMARY KEY,
                failure_id INTEGER NOT NULL UNIQUE
                REFERENCES failures(attempt),code TEXT NOT NULL,
                recorded_at TEXT NOT NULL);
            """)
            for table in (
                "journal",
                "records",
                "blobs",
                "failures",
                "recoveries",
                "identity",
            ):
                for op in ("UPDATE", "DELETE"):
                    con.execute(
                        f"CREATE TRIGGER {table}_no_{op.lower()} BEFORE {op} "
                        f"ON {table} BEGIN "
                        "SELECT RAISE(ABORT,'immutable checkpoint'); END"
                    )
            con.execute("INSERT INTO identity VALUES(1,?)", (canonical(manifest),))
        return store

    def source_identity(self):
        return source_identity()

    def authorized_rows(self):
        from app.replay.commit import authorized_rows

        return authorized_rows(self.manifest()["fixture"])

    def manifest(self, force=False):
        if self.path.is_symlink() or self.manifest_path.is_symlink():
            raise ValueError("Linked experiment files forbidden")
        stat = self.manifest_path.stat()
        stamp = (stat.st_mtime_ns, stat.st_size)
        if (
            not force
            and self._manifest_cache is not None
            and stamp == self._manifest_stamp
        ):
            return self._manifest_cache
        value = strict_json(self.manifest_path.read_text("utf-8"))
        if value.get("schema") != 2:
            raise ValueError(
                "Incompatible replay schema; 017.A database preserved, not adopted"
            )
        check = dict(value)
        recorded = check.pop("manifest_fingerprint")
        if (
            recorded != fingerprint(check)
            or value["experiment_id"] != str(self.id)
            or value["protocol"] != load_config()
            or value["revision"] != load_revision()
            or value["protocol_fingerprint"] != fingerprint(load_config())
            or value["revision_fingerprint"] != fingerprint(load_revision())
            or value["dataset_fingerprint"] != fixture_identity(value["fixture"])
            or value["target_count"] != load_revision()["fixtures"][value["fixture"]]
            or value["provenance"] != PROVENANCE
            or value["mode"] != "HISTORICAL_REPLAY"
            or value["composition"] != "BUILTIN_SYNTHETIC_ONLY"
        ):
            raise ValueError("Incompatible experimental manifest")
        self._manifest_cache, self._manifest_stamp = value, stamp
        return value

    @contextmanager
    def raw_read(self):
        if self.path.is_symlink():
            raise ValueError("Linked database forbidden")
        con = sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True, timeout=0)
        try:
            con.execute("PRAGMA query_only=ON")
            yield con
        finally:
            con.close()

    @contextmanager
    def connect(self, write=False):
        manifest = self.manifest()
        con = sqlite3.connect(
            self.path.as_uri() + ("?mode=rw" if write else "?mode=ro"),
            uri=True,
            timeout=0,
        )
        con.row_factory = sqlite3.Row
        try:
            con.execute("PRAGMA foreign_keys=ON")
            con.execute("PRAGMA synchronous=FULL")
            if not write:
                con.execute("PRAGMA query_only=ON")
            row = con.execute(
                "SELECT manifest FROM identity WHERE singleton=1"
            ).fetchone()
            if (
                con.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID
                or row is None
                or row[0] != canonical(manifest)
            ):
                raise ValueError("Foreign or damaged experimental database")
            yield con
        finally:
            con.close()

    @contextmanager
    def lease(self):
        self.manifest(force=True)
        path = self.directory / "writer.lock"
        if path.is_symlink():
            raise ValueError("Linked lease forbidden")
        with path.open("a+b") as handle:
            handle.seek(0, 2)
            if not handle.tell():
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            try:
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                raise ValueError("Experiment already has a writer") from None
            try:
                yield
            finally:
                handle.seek(0)
                if os.name == "nt":
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(handle, fcntl.LOCK_UN)

    def identity(self, strategy, scenario):
        cached = self._identity_cache.get((strategy, scenario))
        if cached is not None:
            return dict(cached)
        if strategy not in load_config()["strategies"] or scenario not in (
            "OFFICIAL",
            "SENSITIVITY",
        ):
            raise ValueError("Unauthorized combination")
        combination = f"{strategy}:{scenario}"
        value = dict(
            experiment_id=str(self.id),
            combination=combination,
            portfolio_id=str(uuid5(self.id, "portfolio:" + combination)),
            session_id=str(uuid5(self.id, "session:" + combination)),
            strategy=strategy,
            scenario=scenario,
            provenance=PROVENANCE,
        )

        self._identity_cache[(strategy, scenario)] = value
        return dict(value)

    def hydrate(self, con, compact):
        state = dict(compact)
        combination = state["identity"]["combination"]
        for key in HISTORY_KEYS:
            ref = state.get(key, {"count": 0, "head": ""})
            state[key] = History(self, combination, key, ref["count"], ref["head"])
        for key in BLOB_KEYS:
            ref = state.get(key)
            if isinstance(ref, dict) and "$blob" in ref:
                row = con.execute(
                    "SELECT data FROM blobs WHERE blob_id=?", (ref["$blob"],)
                ).fetchone()
                if row is None or fingerprint(strict_json(row[0])) != ref["$blob"]:
                    raise ValueError("Missing or damaged evidence blob")
                state[key] = strict_json(row[0])
        return state

    def latest(self, con, combination=None):
        row = con.execute(
            "SELECT * FROM journal"
            + (" WHERE combination=?" if combination else "")
            + " ORDER BY sequence DESC LIMIT 1",
            (combination,) if combination else (),
        ).fetchone()
        if row is None:
            return None
        event = dict(row)
        recorded = event.pop("event_hash")
        if fingerprint(event) != recorded:
            raise ValueError("Checkpoint hash mismatch")
        return dict(row) | {"state": self.hydrate(con, strict_json(row["payload"]))}

    def iter_events(self, con, hydrate=False):
        if self.manifest(force=True)["source_identity"] != self.source_identity():
            raise ValueError("Experiment sources or dependency versions changed")
        if (
            con.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
            or con.execute("PRAGMA foreign_key_check").fetchone()
        ):
            raise ValueError("Experimental SQLite integrity failure")
        for blob in con.execute("SELECT blob_id,data FROM blobs"):
            if fingerprint(strict_json(blob[1])) != blob[0]:
                raise ValueError("Evidence blob corrupted")
        previous = self.manifest()["manifest_fingerprint"]
        progression = {}
        expected_refs = {}
        for seq, row in enumerate(
            con.execute("SELECT * FROM journal ORDER BY sequence"), 1
        ):
            event = dict(row)
            recorded = event.pop("event_hash")
            if (
                event["sequence"] != seq
                or event["previous_hash"] != previous
                or fingerprint(event) != recorded
            ):
                raise ValueError("Checkpoint chain corrupted")
            key = event["combination"]
            old_target, old_phase = progression.get(key, (0, len(PHASES) - 1))
            phase = PHASES.index(event["phase"])
            target = event["target"]
            if not (
                (target == old_target and phase == old_phase + 1)
                or (
                    target == old_target + 1
                    and phase == 0
                    and old_phase == len(PHASES) - 1
                )
            ):
                raise ValueError("Invalid causal checkpoint succession")
            state = strict_json(event["payload"])
            if state["identity"] != self.identity(*key.split(":")):
                raise ValueError("Portfolio identity changed")
            progression[key] = (target, phase)
            for kind in HISTORY_KEYS:
                expected_refs[(key, kind)] = (state[kind]["count"], state[kind]["head"])
            previous = recorded
            yield dict(row) | {"state": self.hydrate(con, state) if hydrate else state}
        stream = None
        ordinal = 0
        head = ""
        actual_refs = {}
        for row in con.execute(
            "SELECT r.*,j.combination AS cp_combo,j.target AS cp_target "
            "FROM records r JOIN journal j ON j.sequence=r.checkpoint "
            "ORDER BY r.combination,r.kind,r.ordinal"
        ):
            key = (row["combination"], row["kind"])
            if stream != key:
                stream = key
                ordinal = 0
                head = ""
            ordinal += 1
            value = strict_json(row["data"])
            if (
                row["ordinal"] != ordinal
                or row["previous_hash"] != head
                or row["record_hash"]
                != record_hash(
                    *key,
                    ordinal,
                    head,
                    value,
                    checkpoint=row["checkpoint"],
                    target=row["target"],
                )
                or row["cp_combo"] != row["combination"]
                or row["cp_target"] != row["target"]
            ):
                raise ValueError("Historical record chain corrupted")
            head = row["record_hash"]
            actual_refs[key] = (ordinal, head)
        if any(
            actual_refs.get(key, (0, "")) != value
            for key, value in expected_refs.items()
        ):
            raise ValueError("Historical stream reference/cursor corrupted")

    def events(self, con):
        if con.execute("SELECT COUNT(*) FROM journal").fetchone()[0] > 1000:
            raise ValueError("Use iter_events for large experiment")
        return list(self.iter_events(con, hydrate=True))

    def append(self, con, combination, target, phase, state):
        con.execute("BEGIN IMMEDIATE")
        try:
            head = self.latest(con)
            old = self.latest(con, combination)
            old_target = old["target"] if old else 0
            old_phase = PHASES.index(old["phase"]) if old else len(PHASES) - 1
            new_phase = PHASES.index(phase)
            if not (
                (target == old_target and new_phase == old_phase + 1)
                or (
                    target == old_target + 1
                    and new_phase == 0
                    and old_phase == len(PHASES) - 1
                )
            ):
                raise ValueError("Invalid causal checkpoint succession")
            if state["identity"] != self.identity(*combination.split(":")):
                raise ValueError("Portfolio identity changed")
            if old:
                from app.replay.commit import validate_commit

                validate_commit(old, state, phase)
            else:
                if (
                    state["cash"] != "50000"
                    or state["quantity"] != "0"
                    or state["entry_cost"] != "0"
                    or state["daily_reference"] != "50000"
                    or state["control"] != "RUNNING"
                    or any(state.get(k) for k in HISTORY_KEYS if k != "equity_curve")
                    or list(state["equity_curve"]) != ["50000"]
                ):
                    raise ValueError(
                        "Initial portfolio cannot adopt balances or history"
                    )
            seq = head["sequence"] + 1 if head else 1
            compact = dict(state)
            pending = []
            for key in HISTORY_KEYS:
                series = state.get(key, [])
                if not isinstance(series, History):
                    series = History(self, combination, key, pending=list(series))
                ordinal, prior = series.count, series.head
                for value in series.pending:
                    ordinal += 1
                    external = (
                        value.get("receipt_id") if isinstance(value, dict) else None
                    )
                    if key == "receipts":
                        value = dict(value) | {
                            "committed_phase": phase,
                            "predecessor_checkpoint": old["event_hash"]
                            if old
                            else None,
                        }
                    digest = record_hash(
                        combination,
                        key,
                        ordinal,
                        prior,
                        value,
                        checkpoint=seq,
                        target=target,
                    )
                    pending.append(
                        (
                            combination,
                            key,
                            ordinal,
                            seq,
                            target,
                            external,
                            canonical(value),
                            prior,
                            digest,
                        )
                    )
                    prior = digest
                compact[key] = {"$history": key, "count": ordinal, "head": prior}
            for key in BLOB_KEYS:
                value = state.get(key)
                if value is not None:
                    digest = fingerprint(value)
                    con.execute(
                        "INSERT OR IGNORE INTO blobs VALUES(?,?)",
                        (digest, canonical(value)),
                    )
                    compact[key] = {"$blob": digest}
            prior = (
                head["event_hash"] if head else self.manifest()["manifest_fingerprint"]
            )
            event = dict(
                sequence=seq,
                combination=combination,
                target=target,
                phase=phase,
                payload=canonical(compact),
                previous_hash=prior,
                recorded_at=datetime.now(UTC).isoformat(),
            )
            con.execute(
                "INSERT INTO journal VALUES(?,?,?,?,?,?,?,?)",
                (
                    seq,
                    combination,
                    target,
                    phase,
                    event["payload"],
                    prior,
                    fingerprint(event),
                    event["recorded_at"],
                ),
            )
            con.executemany("INSERT INTO records VALUES(?,?,?,?,?,?,?,?,?)", pending)
            con.commit()
        except BaseException:
            con.rollback()
            raise

    def fail(self, con, combination, target, phase, code):
        with con:
            con.execute(
                "INSERT INTO failures(combination,target,phase,code,recorded_at) "
                "VALUES(?,?,?,?,?)",
                (combination, target, phase, code, datetime.now(UTC).isoformat()),
            )

    def failures(self, con):
        return [
            dict(row)
            for row in con.execute(
                "SELECT f.*,r.code AS recovery FROM failures f LEFT JOIN recoveries r "
                "ON r.failure_id=f.attempt ORDER BY f.attempt"
            )
        ]

    def recover(self, con):
        with con:
            con.execute(
                "INSERT INTO recoveries(failure_id,code,recorded_at) "
                "SELECT attempt,?,? FROM failures WHERE attempt NOT IN "
                "(SELECT failure_id FROM recoveries)",
                ("EXPLICIT_SYNTHETIC_RESUME", datetime.now(UTC).isoformat()),
            )
