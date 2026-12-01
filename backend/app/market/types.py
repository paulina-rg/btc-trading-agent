"""Resultados internos: no alteran los 13 contratos públicos aprobados."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from app.schemas.market import MarketCandle, MarketSnapshot


@dataclass(frozen=True)
class ServerTime:
    time: datetime
    acquired_at: datetime
    receipt: object = field(default=None, compare=False, repr=False)


@dataclass(frozen=True)
class Ticker:
    price: Decimal
    acquired_at: datetime
    symbol: str = "BTCUSDT"
    receipt: object = field(default=None, compare=False, repr=False)
    # El endpoint no proporciona timestamp del último intercambio.


@dataclass(frozen=True)
class SymbolRules:
    fields: dict
    acquired_at: datetime
    source: str = "https://api.mexc.com/api/v3/exchangeInfo?symbol=BTCUSDT"
    receipt: object = field(default=None, compare=False, repr=False)


@dataclass(frozen=True)
class Acquisition:
    snapshot: MarketSnapshot
    # Ventana predictiva: exactamente los últimos 21 cierres.
    candles: tuple[MarketCandle, ...]
    # Lote original completo, cerrado y único que se entregó a persistencia.
    closed_candles: tuple[MarketCandle, ...]
    cutoff: datetime
    acquired_at: datetime
    recorded_at: datetime
    received_count: int
    closed_count: int
    inserted_count: int
    close_conventions: tuple[str, ...]
    server_offset_seconds: float
    server: ServerTime | None = field(default=None, compare=False, repr=False)
    receipt: object = field(default=None, compare=False, repr=False)
