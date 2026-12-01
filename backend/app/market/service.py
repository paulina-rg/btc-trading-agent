"""Adquisición explícita: toda E/S remota termina antes de BEGIN IMMEDIATE."""

from dataclasses import replace

from app.db.repositories import MarketRepository
from app.db.session import transaction
from app.market.client import MexcClient, utc_now
from app.market.indicators import build_snapshot
from app.market.normalization import (
    closed_candles,
    instant,
    milliseconds,
    normalize_klines,
    recent_window,
)
from app.market.types import Acquisition


class MarketService:
    def __init__(
        self, client: MexcClient, engine, *, clock=utc_now, cutoff_selector=None
    ):
        self.client, self.engine, self.clock = client, engine, clock
        self.cutoff_selector = cutoff_selector

    def acquire(self) -> Acquisition:
        server = self.client.server_time()
        cutoff = (
            server.time
            if self.cutoff_selector is None
            else self.cutoff_selector(server)
        )
        result = self.client.daily_klines(limit=22)
        payload, acquired = result
        receipt = getattr(result, "receipt", None)
        if receipt is not None:
            last = receipt.verify(
                "/api/v3/klines",
                {"symbol": "BTCUSDT", "interval": "1d", "limit": 22},
                payload,
            )
            if acquired != last.observed_at:
                raise ValueError("Klines acquisition timestamp mismatch")
        candles = normalize_klines(payload)
        closed = closed_candles(candles, cutoff=cutoff)
        window = recent_window(closed, cutoff=cutoff)
        snapshot = build_snapshot(window)
        if receipt is not None:
            receipt = replace(
                receipt, normalization_finished_monotonic=self.client.monotonic()
            )
        conventions = tuple(
            sorted(
                {
                    "exclusive"
                    if milliseconds(row[6]) == candle.close_time
                    else "inclusive_ms"
                    for row, candle in zip(payload, candles)
                }
            )
        )
        with transaction(self.engine) as session:
            inserted = sum(MarketRepository(session).put_candle(c) for c in closed)
        return Acquisition(
            snapshot=snapshot,
            candles=window,
            closed_candles=closed,
            cutoff=cutoff,
            acquired_at=acquired,
            recorded_at=instant(self.clock()),
            received_count=len(candles),
            closed_count=len(closed),
            inserted_count=inserted,
            close_conventions=conventions,
            server_offset_seconds=(server.time - server.acquired_at).total_seconds(),
            server=server,
            receipt=receipt,
        )

    def historical_snapshot(self, *, cutoff):
        """Consulta explícita SQLite; nunca fallback automático a datos anteriores."""
        cutoff = instant(cutoff)
        with transaction(self.engine) as session:
            candles = MarketRepository(session).candles_through(cutoff.date(), limit=22)
        # Excluir registros posteriores al reloj efectivo antes de validar la ventana.
        candles = [c for c in candles if c.close_time <= cutoff]
        return build_snapshot(recent_window(candles, cutoff=cutoff))
