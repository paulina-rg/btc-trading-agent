"""A phase label is not authority: verify the owning committed journal head."""

from app.replay.checkpoints import Store


class PhaseProof:
    def __init__(self, store, combination, event_hash, *, connection=None):
        from app.replay.authentic_store import AuthenticStore

        if type(store) not in (Store, AuthenticStore):
            raise ValueError("Owned experiment required")
        self.store, self.combination, self.event_hash = store, combination, event_hash
        self.connection = connection

    def verify(self, expected, target_date, *, identity=None, dataset=None):
        if self.connection is not None:
            latest = self.store.latest(self.connection, self.combination)
        else:
            with self.store.connect() as con:
                latest = self.store.latest(con, self.combination)
        if (
            latest is None
            or latest["event_hash"] != self.event_hash
            or latest["phase"] != expected
            or latest["state"]["target_date"] != target_date.isoformat()
            or (identity is not None and latest["state"]["identity"] != identity)
            or (
                dataset is not None
                and (
                    identity is None
                    or dataset != self.store.manifest()["dataset_fingerprint"]
                )
            )
        ):
            raise ValueError("Unverified or superseded causal phase")
        return latest
