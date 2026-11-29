"""Servicio y SQLite migrado con mercado sintético y transporte sin red."""

from datetime import timedelta

import httpx
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import event, inspect, text

from app.db.repositories import CandleConflict, MarketRepository
from app.db.session import ROOT, DatabaseSettings, make_engine, transaction
from app.market.client import MexcClient
from app.market.config import MarketSettings
from app.market.errors import Failure, MarketError
from app.market.service import MarketService
from tests.unit.test_market import CUTOFF, ms, rows


@pytest.fixture
def market_database(tmp_path, monkeypatch):
    path = tmp_path / "market-synthetic.sqlite3"
    monkeypatch.setenv("SQLITE_PATH", str(path))
    command.upgrade(Config(str(ROOT / "backend/alembic.ini")), "head")
    engine = make_engine(DatabaseSettings(sqlite_path=path))
    yield engine
    engine.dispose()


def service(engine, *, data=None, server=CUTOFF, handler=None, clock=lambda: CUTOFF):
    def respond(request):
        if request.url.path == "/api/v3/time":
            return httpx.Response(200, json={"serverTime": ms(server)})
        assert request.url.path == "/api/v3/klines"
        return httpx.Response(200, json=rows() if data is None else data)

    client = MexcClient(
        MarketSettings(),
        transport=httpx.MockTransport(handler or respond),
        clock=clock,
        wait=lambda _: None,
    )
    return MarketService(client, engine, clock=clock)


def counts(engine):
    with engine.connect() as connection:
        return {
            table: connection.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar()
            for table in inspect(connection).get_table_names()
        }


def test_acquisition_idempotence_reopen_and_no_financial_data(market_database):
    engine = market_database
    acquisition_service = service(engine)
    with acquisition_service.client:
        result = acquisition_service.acquire()
        assert result.inserted_count == result.closed_count == 21
        assert result.received_count == 22 and len(result.candles) == 21
        assert result.close_conventions == ("exclusive",)
        assert result.cutoff == CUTOFF
        assert result.acquired_at == result.recorded_at == CUTOFF
        assert acquisition_service.acquire().inserted_count == 0
        assert (
            len(acquisition_service.client.metadata) == 4
        )  # Sin exchangeInfo redundante.
    engine.dispose()
    assert acquisition_service.historical_snapshot(cutoff=CUTOFF) == result.snapshot
    state = counts(engine)
    assert state.pop("market_candles") == 21
    assert state.pop("alembic_version") == 1
    assert set(state.values()) == {0}
    with engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA integrity_check").scalar() == "ok"
        assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == []


def test_conflict_rolls_back_whole_batch(market_database):
    engine = market_database
    from app.market.normalization import normalize_klines

    data = rows()
    conflicting = rows()[10]
    conflicting[5] = "999"
    with transaction(engine) as session:
        MarketRepository(session).put_candle(normalize_klines([conflicting])[0])
    acquisition_service = service(engine, data=data)
    with acquisition_service.client, pytest.raises(CandleConflict):
        acquisition_service.acquire()
    assert counts(engine)["market_candles"] == 1


def test_mid_batch_failure_rolls_back(market_database, monkeypatch):
    original = MarketRepository.put_candle
    attempts = []

    def fail(repository, candle):
        attempts.append(candle)
        result = original(repository, candle)
        if len(attempts) == 10:
            raise RuntimeError("Synthetic disk failure")
        return result

    monkeypatch.setattr(MarketRepository, "put_candle", fail)
    acquisition_service = service(market_database)
    with acquisition_service.client, pytest.raises(RuntimeError):
        acquisition_service.acquire()
    assert counts(market_database)["market_candles"] == 0


def test_network_and_wait_outside_transactions(market_database):
    engine = market_database
    active = set()

    @event.listens_for(engine, "begin")
    def begin(connection):
        active.add(connection)

    @event.listens_for(engine, "commit")
    @event.listens_for(engine, "rollback")
    def end(connection):
        active.discard(connection)

    attempts = []

    def handle(request):
        assert not active
        attempts.append(request)
        if len(attempts) == 1:
            return httpx.Response(503)
        if request.url.path == "/api/v3/time":
            return httpx.Response(200, json={"serverTime": ms(CUTOFF)})
        return httpx.Response(200, json=rows())

    acquisition_service = service(engine, handler=handle)
    waits = []

    def wait(seconds):
        assert not active
        waits.append(seconds)

    acquisition_service.client.wait = wait
    with acquisition_service.client:
        assert acquisition_service.acquire().inserted_count == 21
    assert waits == [1] and not active


@pytest.mark.parametrize("case", ["gap", "insufficient", "stale", "network"])
def test_invalid_acquisition_never_persists_or_falls_back(market_database, case):
    valid = service(market_database)
    with valid.client:
        valid.acquire()
    if case == "gap":
        data = rows()[:5] + rows()[6:]
    elif case == "insufficient":
        data = rows()[10:]
    else:
        data = rows()

    def disconnected(request):
        raise httpx.ConnectError("Synthetic network failure")

    failed = service(
        market_database,
        data=data,
        server=CUTOFF + timedelta(days=2) if case == "stale" else CUTOFF,
        handler=disconnected if case == "network" else None,
    )
    with failed.client, pytest.raises(MarketError):
        failed.acquire()
    assert counts(market_database)["market_candles"] == 21


def test_cutoff_before_acquisition_prevents_late_close(market_database):
    cutoff = CUTOFF.replace(hour=0) - timedelta(milliseconds=1)
    after = cutoff + timedelta(seconds=10)
    acquisition_service = service(
        market_database, data=rows(21), server=cutoff, clock=lambda: after
    )
    with acquisition_service.client, pytest.raises(MarketError) as caught:
        acquisition_service.acquire()
    assert caught.value.category == Failure.INSUFFICIENT
    assert counts(market_database)["market_candles"] == 0


def test_historical_retrieval_does_not_see_future(market_database):
    acquisition_service = service(market_database)
    with acquisition_service.client:
        acquisition_service.acquire()
    with pytest.raises(MarketError):
        acquisition_service.historical_snapshot(cutoff=CUTOFF - timedelta(days=1))


def test_bounded_repository_query(market_database):
    acquisition_service = service(market_database)
    with acquisition_service.client:
        acquisition_service.acquire()
    with transaction(market_database) as session:
        repository = MarketRepository(session)
        result = repository.candles_through(CUTOFF.date(), limit=3)
        assert len(result) == 3
        assert result[0].candle_date < result[-1].candle_date
        with pytest.raises(ValueError):
            repository.candles_through(CUTOFF.date(), limit=501)


def test_diagnostic_success_uses_mock_only(monkeypatch):
    from app.market import diagnostics
    from tests.unit.test_market import make_client, rules

    def respond(request):
        if request.url.path == "/api/v3/time":
            return httpx.Response(200, json={"serverTime": ms(CUTOFF)})
        if request.url.path == "/api/v3/klines":
            return httpx.Response(200, json=rows(inclusive=True))
        if request.url.path == "/api/v3/exchangeInfo":
            return httpx.Response(200, json={"symbols": [rules()]})
        return httpx.Response(200, json={"symbol": "BTCUSDT", "price": "123"})

    monkeypatch.setattr(diagnostics, "MexcClient", lambda: make_client(respond))
    monkeypatch.setenv("SQLITE_PATH", "sentinel-do-not-open.sqlite3")
    report = diagnostics.run_diagnostics()
    import os

    assert os.environ["SQLITE_PATH"] == "sentinel-do-not-open.sqlite3"
    assert report["verified"] is True
    assert len(report["requests"]) == 4
    assert report["klines_format"]["observed_close_conventions"] == ("inclusive_ms",)
    assert report["persistence"]["recovered_count"] == 21


def test_diagnostic_failure_stops_flow(monkeypatch):
    from app.market import diagnostics
    from tests.unit.test_market import make_client

    monkeypatch.setattr(
        diagnostics, "MexcClient", lambda: make_client(lambda r: httpx.Response(403))
    )
    report = diagnostics.run_diagnostics()
    assert report["verified"] is False
    assert report["failure"]["category"] == "access"
    assert len(report["requests"]) == 1
    assert "acquisition" not in report
