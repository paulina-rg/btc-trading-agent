"""Bounded append buffers over immutable indexed historical records."""

from collections.abc import Sequence
from copy import deepcopy

from app.replay.config import fingerprint, strict_json

HISTORY_KEYS = (
    "receipts",
    "closed_pnls",
    "equity_curve",
    "daily_history",
    "predictions_history",
    "decisions_history",
    "risk_observations",
    "protections",
    "contexts",
    "inferences",
    "tools",
    "attempts",
)
BLOB_KEYS = (
    "context",
    "predictions",
    "decision",
    "opening",
    "candle",
    "inference_evidence",
)


class History(Sequence):
    def __init__(self, store, combination, kind, count=0, head="", pending=None):
        self.store, self.combination, self.kind = store, combination, kind
        self.count, self.head, self.pending = count, head, pending or []

    def __deepcopy__(self, memo):
        return History(
            self.store,
            self.combination,
            self.kind,
            self.count,
            self.head,
            deepcopy(self.pending, memo),
        )

    def __len__(self):
        return self.count + len(self.pending)

    def __iter__(self):
        with self.store.raw_read() as con:
            for row in con.execute(
                "SELECT data FROM records WHERE combination=? AND kind=? "
                "AND ordinal<=? ORDER BY ordinal",
                (self.combination, self.kind, self.count),
            ):
                yield strict_json(row[0])
        yield from self.pending

    def __getitem__(self, index):
        if isinstance(index, slice):
            return [self[i] for i in range(*index.indices(len(self)))]
        if index < 0:
            index += len(self)
        if not 0 <= index < len(self):
            raise IndexError(index)
        if index >= self.count:
            return self.pending[index - self.count]
        with self.store.raw_read() as con:
            row = con.execute(
                "SELECT data FROM records WHERE combination=? AND kind=? AND ordinal=?",
                (self.combination, self.kind, index + 1),
            ).fetchone()
        if row is None:
            raise ValueError("Missing historical record")
        return strict_json(row[0])

    def __eq__(self, other):
        return list(self) == list(other)

    def append(self, value):
        self.pending.append(value)

    def lookup(self, external_id):
        for value in self.pending:
            if isinstance(value, dict) and value.get("receipt_id") == external_id:
                return value
        with self.store.raw_read() as con:
            row = con.execute(
                "SELECT data FROM records WHERE combination=? AND kind=? "
                "AND external_id=? AND ordinal<=?",
                (self.combination, self.kind, external_id, self.count),
            ).fetchone()
        return None if row is None else strict_json(row[0])

    def reference(self):
        return (
            {
                "$history": self.kind,
                "count": self.count,
                "head": self.head,
                "pending": self.pending,
            }
            if self.pending
            else {"$history": self.kind, "count": self.count, "head": self.head}
        )


def record_hash(combination, kind, ordinal, previous, data, *, checkpoint, target):
    return fingerprint(
        dict(
            combination=combination,
            kind=kind,
            ordinal=ordinal,
            previous=previous,
            data=data,
            checkpoint=checkpoint,
            target=target,
        )
    )
