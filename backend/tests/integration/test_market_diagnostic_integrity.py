"""Regresiones 009.1: lote original sintético, MockTransport y SQLite temporal."""

import ast
import inspect as python_inspect
import json
import subprocess
import sys
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.db.repositories import CandleConflict, MarketRepository
from app.db.session import transaction
from app.market import diagnostics
from app.market.diagnostics import DiagnosticError, DiagnosticFailure, persistence_check
from app.market.normalization import normalize_klines
from tests.integration.test_market_service import market_database as market_database
from tests.integration.test_market_service import service
from tests.unit.test_market import CUTOFF, START, make_client, ms, rows, rules


def acquire(engine, *, all_closed=False):
    cutoff = CUTOFF + timedelta(days=1) if all_closed else CUTOFF
    acquisition_service = service(engine, server=cutoff)
    with acquisition_service.client:
        return acquisition_service.acquire()


@pytest.mark.parametrize("all_closed", [False, True])
def test_original_batch_distinct_from_predictive_window(market_database, all_closed):
    acquisition = acquire(market_database, all_closed=all_closed)
    size = 22 if all_closed else 21
    assert acquisition.received_count == 22
    assert acquisition.closed_count == acquisition.inserted_count == size
    assert len(acquisition.closed_candles) == size
    assert len(acquisition.candles) == 21
    assert acquisition.candles == acquisition.closed_candles[-21:]
    assert acquisition.snapshot.candle_date == acquisition.candles[-1].candle_date
    report = persistence_check(market_database, acquisition)
    assert report["original_count"] == report["recovered_count"] == size
    assert report["final_recovered_count"] == size
    assert report["predictive_window_count"] == 21
    assert report["full_batch_compared"] is True
    assert report["final_full_batch_compared"] is True
    assert report["reinsertion_source"] == "original_closed_batch"
    assert report["reinserted_count"] == 0
    assert report["snapshot_reconstructed"] is True


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("volume_base", "999.1234567890123456789"),
        ("volume_quote", "999.000000000000000001"),
        ("open", "99"),
        ("high", "101"),
        ("low", "99"),
    ],
)
def test_detect_full_record_tampering_without_repair(market_database, field, value):
    acquisition = acquire(market_database, all_closed=True)
    # Alterar la primera de 22: tampoco pertenece a la ventana de indicadores.
    with market_database.begin() as connection:
        if field == "open":
            connection.execute(
                text("UPDATE market_candles SET low='99' WHERE candle_date=:day"),
                {"day": START.date().isoformat()},
            )
        connection.execute(
            text(f"UPDATE market_candles SET {field}=:value WHERE candle_date=:day"),
            {"value": value, "day": START.date().isoformat()},
        )
    with pytest.raises(DiagnosticError) as caught:
        persistence_check(market_database, acquisition)
    assert caught.value.category == DiagnosticFailure.CANDLE_MISMATCH
    with market_database.connect() as connection:
        stored = connection.execute(
            text(f"SELECT {field} FROM market_candles WHERE candle_date=:day"),
            {"day": START.date().isoformat()},
        ).scalar()
        assert Decimal(stored) == Decimal(value)


@pytest.mark.parametrize("change", ["missing", "additional"])
def test_detect_missing_or_additional_record(market_database, change):
    acquisition = acquire(market_database)
    with transaction(market_database) as session:
        if change == "missing":
            session.execute(
                text("DELETE FROM market_candles WHERE candle_date=:day"),
                {"day": START.date().isoformat()},
            )
        else:
            previous = rows(1)[0]
            previous[0] = ms(START - timedelta(days=1))
            previous[6] = ms(START)
            MarketRepository(session).put_candle(normalize_klines([previous])[0])
    with pytest.raises(DiagnosticError) as caught:
        persistence_check(market_database, acquisition)
    assert caught.value.category == DiagnosticFailure.CANDLE_MISMATCH
    with transaction(market_database) as session:
        assert len(MarketRepository(session).candles()) == (
            20 if change == "missing" else 22
        )


def test_reinsert_uses_original_instances_and_reopens_connections(
    market_database, monkeypatch
):
    acquisition = acquire(market_database, all_closed=True)
    original_put = MarketRepository.put_candle
    original_dispose = market_database.dispose
    reinserted = []
    disposed = []

    def dispose():
        disposed.append(True)
        original_dispose()

    def put(repository, candle):
        assert disposed
        reinserted.append(candle)
        return original_put(repository, candle)

    monkeypatch.setattr(market_database, "dispose", dispose)
    monkeypatch.setattr(MarketRepository, "put_candle", put)
    persistence_check(market_database, acquisition)
    assert len(reinserted) == 22
    assert all(a is b for a, b in zip(reinserted, acquisition.closed_candles))


def test_numeric_decimal_equality_and_exact_difference(market_database):
    acquisition = acquire(market_database)
    with market_database.begin() as connection:
        connection.exec_driver_sql(
            "UPDATE market_candles SET volume_base='0.1234567890123456789000'"
        )
    assert persistence_check(market_database, acquisition)["full_batch_compared"]
    with market_database.begin() as connection:
        # Diferencia que se perdería al convertir ambos valores a float.
        connection.exec_driver_sql(
            "UPDATE market_candles SET volume_base='0.1234567890123456789001'"
        )
    with pytest.raises(DiagnosticError) as caught:
        persistence_check(market_database, acquisition)
    assert caught.value.category == DiagnosticFailure.CANDLE_MISMATCH


def test_snapshot_discrepancy(market_database):
    acquisition = acquire(market_database)
    changed = acquisition.snapshot.model_copy(update={"sma20": Decimal("999")})
    with pytest.raises(DiagnosticError) as caught:
        persistence_check(market_database, replace(acquisition, snapshot=changed))
    assert caught.value.category == DiagnosticFailure.SNAPSHOT_MISMATCH


@pytest.mark.parametrize(
    "changes",
    [
        {"received_count": 20},
        {"closed_count": 22},
        {"inserted_count": 23},
        {"closed_count": True},
        {"candles": ()},
        {"closed_candles": ()},
    ],
)
def test_acquisition_counters_checked(market_database, changes):
    acquisition = acquire(market_database)
    with pytest.raises(DiagnosticError) as caught:
        persistence_check(market_database, replace(acquisition, **changes))
    assert caught.value.category == DiagnosticFailure.ACQUISITION_MISMATCH


def test_final_rows_checked_again(market_database, monkeypatch):
    acquisition = acquire(market_database)
    original = MarketRepository.candles
    reads = []

    def read(repository):
        result = original(repository)
        reads.append(True)
        return result if len(reads) == 1 else result[:-1]

    monkeypatch.setattr(MarketRepository, "candles", read)
    with pytest.raises(DiagnosticError) as caught:
        persistence_check(market_database, acquisition)
    assert caught.value.category == DiagnosticFailure.CANDLE_MISMATCH
    assert len(reads) == 2


def test_unexpected_new_insertion_fails_and_rolls_back(market_database, monkeypatch):
    acquisition = acquire(market_database)
    original = MarketRepository.put_candle

    def put(repository, candle):
        # Simular una escritura indebida para probar rollback de toda la comprobación.
        repository.session.execute(text("UPDATE market_candles SET volume_base='99'"))
        original(repository, candle)  # Conflicto seguro: no sobreescribe evidencia.
        return True

    monkeypatch.setattr(MarketRepository, "put_candle", put)
    with pytest.raises(DiagnosticError) as caught:
        persistence_check(market_database, acquisition)
    assert caught.value.category == DiagnosticFailure.CANDLE_CONFLICT
    with transaction(market_database) as session:
        assert tuple(MarketRepository(session).candles()) == acquisition.closed_candles


def test_nonzero_reinsertion_result_rejected(market_database, monkeypatch):
    acquisition = acquire(market_database)
    monkeypatch.setattr(MarketRepository, "put_candle", lambda *args: True)
    with pytest.raises(DiagnosticError) as caught:
        persistence_check(market_database, acquisition)
    assert caught.value.category == DiagnosticFailure.REINSERTION


def mock_diagnostic_client():
    def respond(request):
        if request.url.path == "/api/v3/time":
            return httpx.Response(200, json={"serverTime": ms(CUTOFF)})
        if request.url.path == "/api/v3/klines":
            return httpx.Response(200, json=rows())
        if request.url.path == "/api/v3/exchangeInfo":
            return httpx.Response(200, json={"symbols": [rules()]})
        return httpx.Response(200, json={"symbol": "BTCUSDT", "price": "123"})

    return make_client(respond)


@pytest.mark.parametrize(
    ("error", "category"),
    [
        (DiagnosticError(DiagnosticFailure.CANDLE_MISMATCH), "candle_mismatch"),
        (CandleConflict("DO_NOT_EXPOSE_PRIVATE_PAYLOAD"), "candle_conflict"),
        (
            OperationalError("PRIVATE_SQL", {}, Exception("PRIVATE_DETAIL")),
            "persistence",
        ),
    ],
)
def test_diagnostic_failure_preserves_http_and_safe_cli_report(
    monkeypatch, tmp_path, error, category
):
    monkeypatch.setattr(diagnostics, "MexcClient", mock_diagnostic_client)

    def fail(*args):
        raise error

    monkeypatch.setattr(diagnostics, "persistence_check", fail)
    output = tmp_path / "synthetic-failure.json"
    monkeypatch.setattr(sys, "argv", ["diagnostics", "--output", str(output)])
    assert diagnostics.main() == 1
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["verified"] is False
    assert report["failure"]["category"] == category
    assert len(report["requests"]) == 4
    assert all(r["status"] == 200 for r in report["requests"])
    assert len(report["acquisition"]["closed_candles"]) == 21
    assert report["acquisition"]["predictive_window_count"] == 21
    assert "PRIVATE" not in output.read_text(encoding="utf-8")


def test_unexpected_exception_not_hidden(monkeypatch):
    monkeypatch.setattr(diagnostics, "MexcClient", mock_diagnostic_client)

    def fail(*args):
        raise RuntimeError("Synthetic programmer failure")

    monkeypatch.setattr(diagnostics, "persistence_check", fail)
    with pytest.raises(RuntimeError, match="Synthetic programmer failure"):
        diagnostics.run_diagnostics()


def test_no_operational_assert_and_optimized_python(market_database):
    source = python_inspect.getsource(diagnostics)
    assert not any(isinstance(node, ast.Assert) for node in ast.walk(ast.parse(source)))
    acquisition = acquire(market_database)
    path = str(market_database.url.database)
    # Nuevo proceso optimizado: adquirir sintéticamente y alterar un volumen en disco.
    code = """
from app.db.session import DatabaseSettings, make_engine
from app.market.diagnostics import DiagnosticError, persistence_check
from tests.integration.test_market_diagnostic_integrity import acquire
import sys
engine = make_engine(DatabaseSettings(sqlite_path=sys.argv[1]))
try:
    acquired = acquire(engine)
    with engine.begin() as connection:
        connection.exec_driver_sql("UPDATE market_candles SET volume_quote='99'")
    try:
        persistence_check(engine, acquired)
    except DiagnosticError as error:
        print(error.category.value)
    else:
        raise RuntimeError('Optimized validation failed to detect alteration')
finally:
    engine.dispose()
"""
    result = subprocess.run(
        [sys.executable, "-O", "-c", code, path],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "candle_mismatch" in result.stdout
    assert acquisition.closed_count == 21


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("open_time", "not-a-timestamp"),
        ("volume_quote", "not-a-decimal"),
        ("close_time", "2025-01-01T12:00:00.000000+00:00"),
    ],
)
def test_invalid_stored_contract_is_safe_persistence_error(
    market_database, field, value
):
    acquisition = acquire(market_database)
    with market_database.begin() as connection:
        connection.execute(
            text(f"UPDATE market_candles SET {field}=:value"), {"value": value}
        )
    with pytest.raises(DiagnosticError) as caught:
        persistence_check(market_database, acquisition)
    assert caught.value.category == DiagnosticFailure.PERSISTENCE
    assert value not in str(caught.value)


def test_real_comparison_failure_reaches_cli(monkeypatch, tmp_path):
    monkeypatch.setattr(diagnostics, "MexcClient", mock_diagnostic_client)
    original_check = diagnostics.persistence_check

    def corrupt_and_check(engine, acquisition):
        with engine.begin() as connection:
            connection.exec_driver_sql("UPDATE market_candles SET volume_base='99'")
        return original_check(engine, acquisition)

    monkeypatch.setattr(diagnostics, "persistence_check", corrupt_and_check)
    output = tmp_path / "synthetic-corruption.json"
    monkeypatch.setattr(sys, "argv", ["diagnostics", "--output", str(output)])
    assert diagnostics.main() == 1
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["verified"] is False
    assert report["failure"]["category"] == "candle_mismatch"
    assert len(report["requests"]) == 4


def test_closed_unique_count_does_not_count_duplicate_rows(market_database):
    data = rows()[:21] + rows()[:1]  # 22 recibidas, 21 identidades cerradas.
    acquisition_service = service(market_database, data=data)
    with acquisition_service.client:
        acquisition = acquisition_service.acquire()
    assert acquisition.received_count == 22
    assert acquisition.closed_count == acquisition.inserted_count == 21
    assert len(acquisition.closed_candles) == 21
    assert persistence_check(market_database, acquisition)["original_count"] == 21


def test_cleanup_failure_cannot_leave_verified_true(monkeypatch):
    monkeypatch.setattr(diagnostics, "MexcClient", mock_diagnostic_client)
    original_check = diagnostics.persistence_check

    def check_then_fail_cleanup(engine, acquisition):
        result = original_check(engine, acquisition)
        original_dispose = engine.dispose

        def fail_cleanup():
            original_dispose()
            raise OSError("PRIVATE_DISK_DETAIL")

        monkeypatch.setattr(engine, "dispose", fail_cleanup)
        return result

    monkeypatch.setattr(diagnostics, "persistence_check", check_then_fail_cleanup)
    report = diagnostics.run_diagnostics()
    assert report["verified"] is False
    assert report["failure"]["category"] == "persistence"
    assert len(report["requests"]) == 4
    assert "PRIVATE" not in report["failure"]["message"]
