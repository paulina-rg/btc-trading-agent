"""Additive isolated schema-2 store; inference receipts survive financial commits."""

from datetime import UTC, datetime
from uuid import UUID

from app.replay.checkpoints import Store
from app.replay.config import ROOT, canonical, fingerprint, strict_json


class AuthenticStore(Store):
    @classmethod
    def create(cls, manifest):
        store = cls(manifest["experiment_id"])
        store.directory.mkdir(parents=True, exist_ok=False)
        store.initialize(manifest)
        with store.connect(write=True) as con:
            con.executescript("""
                CREATE TABLE inference_attempts(
                    identity TEXT PRIMARY KEY, binding TEXT NOT NULL,
                    kind TEXT NOT NULL, reserved_at TEXT NOT NULL);
                CREATE INDEX inference_kind ON inference_attempts(kind);
                CREATE TABLE inference_results(
                    identity TEXT PRIMARY KEY
                    REFERENCES inference_attempts(identity),
                    data TEXT NOT NULL, hash TEXT NOT NULL, latency REAL);
                CREATE TABLE inference_resolutions(
                    identity TEXT PRIMARY KEY
                    REFERENCES inference_attempts(identity),
                    document TEXT NOT NULL, recorded_at TEXT NOT NULL);
                CREATE TABLE inference_errors(
                    error_id INTEGER PRIMARY KEY, identity TEXT NOT NULL
                    REFERENCES inference_attempts(identity),
                    code TEXT NOT NULL, detail TEXT NOT NULL,
                    recorded_at TEXT NOT NULL);
                CREATE INDEX inference_error_identity
                    ON inference_errors(identity,error_id);
                CREATE TABLE inference_submissions(
                    identity TEXT PRIMARY KEY REFERENCES inference_attempts(identity),
                    recorded_at TEXT NOT NULL);
                CREATE TABLE inference_retries(
                    retry_id INTEGER PRIMARY KEY, identity TEXT NOT NULL
                    REFERENCES inference_attempts(identity),
                    proof TEXT NOT NULL, recorded_at TEXT NOT NULL);
            """)
            for table in (
                "inference_attempts",
                "inference_results",
                "inference_resolutions",
                "inference_errors",
                "inference_submissions",
                "inference_retries",
            ):
                for op in ("UPDATE", "DELETE"):
                    con.execute(
                        f"CREATE TRIGGER {table}_no_{op.lower()} BEFORE {op} "
                        f"ON {table} BEGIN "
                        "SELECT RAISE(ABORT,'immutable inference'); END"
                    )
        return store

    def manifest(self, force=False):
        if self.path.is_symlink() or self.manifest_path.is_symlink():
            raise ValueError("Linked experiment forbidden")
        value = strict_json(self.manifest_path.read_text("utf-8"))
        check = dict(value)
        recorded = check.pop("manifest_fingerprint")
        if (
            recorded != fingerprint(check)
            or value["experiment_id"] != str(self.id)
            or value["composition"] != "AUTHENTIC_REPLAY_017B1"
            or value["schema"] != 2
        ):
            raise ValueError("Authentic manifest mismatch")
        return value

    def source_identity(self):
        from app.replay.authentic import source_identity

        return source_identity()

    def authorized_rows(self):
        # Set only after fresh verified datasets and exact authorization are bound.
        if not hasattr(self, "_rows"):
            raise ValueError("Verified authentic dataset required")
        return self._rows

    def identity(self, strategy, scenario):
        return super().identity(strategy, scenario) | {
            "provenance": "AUTHENTIC_HISTORICAL_REPLAY"
        }

    def inference(self, binding, operation, failure_evidence=lambda: {}):
        key = fingerprint(binding)
        with self.connect(write=True) as con:
            row = con.execute(
                "SELECT data,hash FROM inference_results WHERE identity=?", (key,)
            ).fetchone()
            if row:
                value = strict_json(row[0])
                if fingerprint(value) != row[1] or value["binding"] != binding:
                    raise ValueError("Persisted inference identity mismatch")
                return value
            existing = con.execute(
                "SELECT 1 FROM inference_attempts WHERE identity=?", (key,)
            ).fetchone()
            if existing:
                if not getattr(
                    self, "manual_recovery", False
                ) or not self.proven_not_sent(con, key):
                    raise ValueError(
                        "UNCERTAIN_OR_INVALID_INFERENCE_REQUIRES_DOCUMENTED_RESOLUTION"
                    )
                with con:
                    con.execute(
                        "INSERT INTO inference_retries(identity,proof,recorded_at) "
                        "VALUES(?,?,?)",
                        (
                            key,
                            "EXPLICIT_RESUME_PROVEN_NO_CHAT_SUBMISSION",
                            datetime.now(UTC).isoformat(),
                        ),
                    )
            else:
                with con:
                    con.execute(
                        "INSERT INTO inference_attempts VALUES(?,?,?,?)",
                        (
                            key,
                            canonical(binding),
                            binding.get("kind", "UNKNOWN"),
                            datetime.now(UTC).isoformat(),
                        ),
                    )
        # No database transaction held during local inference.
        try:
            result = operation()
        except BaseException as error:
            from app.llm.errors import LLMError

            code = (
                error.failure.value
                if isinstance(error, LLMError)
                else type(error).__name__
            )
            with self.connect(write=True) as con, con:
                con.execute(
                    "INSERT INTO inference_errors(identity,code,detail,recorded_at) "
                    "VALUES(?,?,?,?)",
                    (
                        key,
                        code,
                        canonical(failure_evidence()),
                        datetime.now(UTC).isoformat(),
                    ),
                )
            raise
        value = dict(binding=binding, result=result)
        with self.connect(write=True) as con, con:
            con.execute(
                "INSERT INTO inference_results VALUES(?,?,?,?)",
                (
                    key,
                    canonical(value),
                    fingerprint(value),
                    result.get("evidence", {}).get("result", {}).get("total_seconds"),
                ),
            )
        return value

    def mark_submission(self, key):
        with self.connect(write=True) as con, con:
            con.execute(
                "INSERT OR IGNORE INTO inference_submissions VALUES(?,?)",
                (key, datetime.now(UTC).isoformat()),
            )

    def proven_not_sent(self, con, key):
        kind = con.execute(
            "SELECT kind FROM inference_attempts WHERE identity=?", (key,)
        ).fetchone()
        if (
            kind is None
            or kind[0] != "QWEN3"
            or con.execute(
                "SELECT 1 FROM inference_resolutions WHERE identity=?", (key,)
            ).fetchone()
        ):
            return False
        if con.execute(
            "SELECT 1 FROM inference_submissions WHERE identity=?", (key,)
        ).fetchone():
            return False
        row = con.execute(
            "SELECT detail FROM inference_errors WHERE identity=? "
            "ORDER BY error_id DESC LIMIT 1",
            (key,),
        ).fetchone()
        if row is None:
            return False
        tracking = strict_json(row[0]).get("chat_submission_tracking", {})
        return tracking.get("complete") is True and tracking.get("sent") is False

    def audit_inferences(self, con):
        for row in con.execute(
            "SELECT a.identity,a.binding,r.data,r.hash FROM inference_attem"
            "pts a LEFT JOIN inference_results r ON a.identity=r.identity"
        ):
            binding = strict_json(row[1])
            if fingerprint(binding) != row[0]:
                raise ValueError("Attempt binding mismatch")
            if row[2] is not None:
                data = strict_json(row[2])
                if fingerprint(data) != row[3] or data["binding"] != binding:
                    raise ValueError("Inference evidence damaged")

    def resolve_uncertain(self, document):
        if (
            set(document)
            != {
                "experiment_id",
                "attempt_identity",
                "disposition",
                "review_reference",
                "reviewer",
            }
            or document["experiment_id"] != str(self.id)
            or document["disposition"] != "STOP_EXPERIMENT_RETAIN_EVIDENCE"
            or not document["review_reference"]
            or not document["reviewer"]
        ):
            raise ValueError("Documented terminal resolution required")
        with self.lease(), self.connect(write=True) as con, con:
            key = document["attempt_identity"]
            sent = con.execute(
                "SELECT 1 FROM inference_attempts WHERE identity=?", (key,)
            ).fetchone()
            result = con.execute(
                "SELECT 1 FROM inference_results WHERE identity=?", (key,)
            ).fetchone()
            if not sent or result:
                raise ValueError("Only an unresolved inference can be resolved")
            con.execute(
                "INSERT INTO inference_resolutions VALUES(?,?,?)",
                (key, canonical(document), datetime.now(UTC).isoformat()),
            )

    def iter_events(self, con, hydrate=False):
        self.audit_inferences(con)
        yield from super().iter_events(con, hydrate)


def readonly_store(experiment_id):
    # Strict UUID boundary never accepts operational database paths.
    identifier = str(UUID(str(experiment_id)))
    return AuthenticStore(identifier)


def prepared_path():
    return ROOT / "data/replay/authentic-017b.1.3/preparation.json"
