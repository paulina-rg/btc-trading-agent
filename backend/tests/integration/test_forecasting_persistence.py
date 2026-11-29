"""Predicción real con SQLite migrado desechable, sin registros financieros."""

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError

from app.db.repositories import MarketRepository
from app.db.session import DatabaseSettings, make_engine, transaction
from app.forecasting import service as service_module
from app.forecasting.config import ROOT
from app.forecasting.diagnostics import fixture_window
from app.forecasting.service import ForecastService


@pytest.fixture
def database(tmp_path, monkeypatch):
    path = tmp_path / "forecast.sqlite3"
    monkeypatch.setenv("SQLITE_PATH", str(path))
    command.upgrade(Config(str(ROOT / "backend/alembic.ini")), "head")
    engine = make_engine(DatabaseSettings(sqlite_path=path))
    yield engine, path
    engine.dispose()


def test_missing_observed_candle(database):
    engine, _ = database
    service = ForecastService().initialize()
    with pytest.raises(IntegrityError):
        service.predict_and_save(fixture_window()[3], engine)
    with transaction(engine) as session:
        assert MarketRepository(session).predictions() == []


def test_reopen_and_no_transaction_during_inference(database, monkeypatch):
    engine, path = database
    _, candles, _, snapshot = fixture_window()
    with transaction(engine) as session:
        for candle in candles:
            MarketRepository(session).put_candle(candle)
    active = set()
    event.listen(engine, "begin", lambda connection: active.add(connection))
    event.listen(engine, "commit", lambda connection: active.discard(connection))
    event.listen(engine, "rollback", lambda connection: active.discard(connection))
    original = service_module.infer

    def checked(*args):
        assert not active
        return original(*args)

    monkeypatch.setattr(service_module, "infer", checked)
    service = ForecastService().initialize()
    prediction = service.predict_and_save(snapshot, engine)
    engine.dispose()
    reopened = make_engine(DatabaseSettings(sqlite_path=path))
    try:
        with transaction(reopened) as session:
            repo = MarketRepository(session)
            assert repo.get_prediction(prediction.prediction_id) == prediction
            assert repo.predictions() == [prediction]
            assert all(c.candle_date != prediction.target_date for c in repo.candles())
    finally:
        reopened.dispose()
