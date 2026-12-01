"""Private transaction scope for verified Live Paper evidence.

Neither hashes nor serialized models can reconstruct this scope. It never grants
permission by itself: the owning broker verifies control and persisted evidence.
"""

from contextlib import contextmanager
from contextvars import ContextVar

_CONSTRUCTION = object()
_CURRENT = ContextVar("verified_live_paper_operation", default=None)


class VerifiedOperation:
    def __init__(self, key, identity, quote, constraints, signal, revalidate):
        if key is not _CONSTRUCTION:
            raise ValueError("Internal Live Paper construction required")
        self.identity = identity
        self.quote = quote
        self.constraints = constraints
        self.signal = signal
        self.revalidate = revalidate

    def accepts_quote(self, quote, at, mode, scope):
        self.revalidate()
        return (
            mode == self.identity.mode == "LIVE_PAPER"
            and scope == "REAL_MARKET"
            and quote == self.quote
            and quote.source == "MEXC_TICKER"
            and 0 <= (at - quote.acquired_at).total_seconds() <= 30
        )

    def accepts_context(self, ctx):
        self.revalidate()
        if self.signal is None:
            return False
        fields = (
            "identity",
            "decision_at",
            "candle",
            "snapshot",
            "prediction",
            "proposal",
            "evidence_scope",
            "replay_timing",
        )
        return (
            ctx.identity == self.identity
            and ctx.constraints == self.constraints
            and ctx.quote == self.quote
            and ctx.evidence_scope == "REAL_MARKET"
            and all(getattr(ctx, name) == getattr(self.signal, name) for name in fields)
        )


@contextmanager
def _verified_scope(operation):
    if type(operation) is not VerifiedOperation:
        raise ValueError("Verified internal operation required")
    token = _CURRENT.set(operation)
    try:
        yield
    finally:
        _CURRENT.reset(token)


def verified_quote(quote, at, mode, scope):
    operation = _CURRENT.get()
    return operation is not None and operation.accepts_quote(quote, at, mode, scope)


def verified_context(ctx):
    operation = _CURRENT.get()
    return operation is not None and operation.accepts_context(ctx)
