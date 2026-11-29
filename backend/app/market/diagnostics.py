"""Invocación voluntaria: cuatro GET, base desechable migrada, informe pequeño."""

import argparse
import json
import os
from dataclasses import asdict
from decimal import DecimalException
from enum import StrEnum
from pathlib import Path
from uuid import uuid4

from alembic import command
from alembic.config import Config
from alembic.util.exc import CommandError
from pydantic import ValidationError
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from app.db.repositories import CandleConflict, MarketRepository
from app.db.session import ROOT, DatabaseSettings, make_engine, transaction
from app.market.client import MexcClient, utc_now
from app.market.errors import MarketError
from app.market.indicators import build_snapshot
from app.market.normalization import recent_window
from app.market.service import MarketService
from app.schemas.market import MarketCandle


class DiagnosticFailure(StrEnum):
    ACQUISITION_MISMATCH = "acquisition_mismatch"
    CANDLE_MISMATCH = "candle_mismatch"
    CANDLE_CONFLICT = "candle_conflict"
    REINSERTION = "reinsertion"
    SNAPSHOT_MISMATCH = "snapshot_mismatch"
    INTEGRITY = "integrity"
    FINANCIAL_DATA = "financial_data"
    PERSISTENCE = "persistence"


class DiagnosticError(ValueError):
    """Fallo diagnóstico seguro, independiente del catálogo operativo EventCode."""

    def __init__(self, category: DiagnosticFailure):
        super().__init__(f"Diagnostic failure: {category.value}")
        self.category = category


def _candle_map(candles):
    result = {}
    for candle in candles:
        # Volver a validar contratos mutables y comparar todos sus campos.
        candle = MarketCandle.model_validate(candle.model_dump())
        identity = (candle.symbol, candle.interval, candle.candle_date)
        if identity in result:
            raise DiagnosticError(DiagnosticFailure.CANDLE_MISMATCH)
        result[identity] = candle
    return result


def _compare_candles(original, recovered):
    if _candle_map(original) != _candle_map(recovered):
        raise DiagnosticError(DiagnosticFailure.CANDLE_MISMATCH)


def _read_candles(repository):
    try:
        return repository.candles()
    except (ValueError, DecimalException):
        # Conversiones SQLite de fechas/Decimal o contratos inválidos, sin datos crudos.
        raise DiagnosticError(DiagnosticFailure.PERSISTENCE) from None


def persistence_check(engine, acquisition):
    """Base diagnóstica aislada: igualdad completa con el lote HTTP original.

    Compara antes de escribir; cualquier inserción inesperada revierte la transacción.
    Las discrepancias no se reparan. La igualdad de contratos conserva Decimal numérico.
    """
    original = acquisition.closed_candles
    if (
        any(
            type(n) is not int
            for n in (
                acquisition.received_count,
                acquisition.closed_count,
                acquisition.inserted_count,
            )
        )
        or not 0 <= acquisition.inserted_count <= acquisition.closed_count
        or not 21 <= acquisition.closed_count <= acquisition.received_count <= 500
        or len(original) != acquisition.closed_count
        or len(acquisition.candles) != 21
        or tuple(original[-21:]) != acquisition.candles
    ):
        raise DiagnosticError(DiagnosticFailure.ACQUISITION_MISMATCH)
    # Reabrir conexiones antes de recuperar cualquier fila.
    try:
        engine.dispose()
        with transaction(engine) as session:
            repository = MarketRepository(session)
            recovered = _read_candles(repository)
            _compare_candles(original, recovered)
            inserted_again = sum(repository.put_candle(c) for c in original)
            if inserted_again != 0:
                raise DiagnosticError(DiagnosticFailure.REINSERTION)
            final_recovered = _read_candles(repository)
            _compare_candles(original, final_recovered)
            if len(final_recovered) != len(recovered):
                raise DiagnosticError(DiagnosticFailure.CANDLE_MISMATCH)
            recovered_snapshot = build_snapshot(
                recent_window(final_recovered, cutoff=acquisition.cutoff)
            )
            if recovered_snapshot != acquisition.snapshot:
                raise DiagnosticError(DiagnosticFailure.SNAPSHOT_MISMATCH)
            connection = session.connection()
            integrity = connection.exec_driver_sql("PRAGMA integrity_check").scalar()
            foreign_keys = connection.exec_driver_sql("PRAGMA foreign_keys").scalar()
            violations = connection.exec_driver_sql("PRAGMA foreign_key_check").all()
            counts = {
                table: connection.execute(
                    text(f'SELECT COUNT(*) FROM "{table}"')
                ).scalar()
                for table in inspect(connection).get_table_names()
                if table not in ("market_candles", "alembic_version")
            }
            if integrity != "ok" or foreign_keys != 1 or violations:
                raise DiagnosticError(DiagnosticFailure.INTEGRITY)
            if any(counts.values()):
                raise DiagnosticError(DiagnosticFailure.FINANCIAL_DATA)
    except CandleConflict:
        raise DiagnosticError(DiagnosticFailure.CANDLE_CONFLICT) from None
    except (SQLAlchemyError, ValidationError, DecimalException):
        raise DiagnosticError(DiagnosticFailure.PERSISTENCE) from None
    return {
        "original_count": len(original),
        "predictive_window_count": len(acquisition.candles),
        "recovered_count": len(recovered),
        "final_recovered_count": len(final_recovered),
        "full_batch_compared": True,
        "final_full_batch_compared": True,
        "reinsertion_source": "original_closed_batch",
        "reinserted_count": inserted_again,
        "snapshot_reconstructed": True,
        "integrity_check": integrity,
        "foreign_keys": foreign_keys,
        "foreign_key_violations": len(violations),
        "nonmarket_counts": counts,
    }


def run_diagnostics():
    report = {
        "kind": "real_public_connectivity_not_backtesting",
        "diagnostic_version": "009.1",
        "verified": False,
        "started_at": utc_now(),
    }
    with MexcClient() as client:
        try:
            # Migración solo en ubicación nueva e independiente de SQLITE_PATH habitual.
            path = (
                ROOT / ".cache" / f"market-diagnostic-{uuid4().hex}" / "market.sqlite3"
            )
            previous = os.environ.get("SQLITE_PATH")
            os.environ["SQLITE_PATH"] = str(path)
            try:
                config = Config(str(ROOT / "backend/alembic.ini"))
                command.upgrade(config, "head")
                command.check(config)
            finally:
                if previous is None:
                    os.environ.pop("SQLITE_PATH", None)
                else:
                    os.environ["SQLITE_PATH"] = previous
            engine = make_engine(DatabaseSettings(sqlite_path=path))
            try:
                acquisition = MarketService(client, engine).acquire()
                rules = client.symbol_rules()
                ticker = client.ticker()
                report["acquisition"] = asdict(acquisition) | {
                    "snapshot": acquisition.snapshot.model_dump(mode="json"),
                    "candles": [c.model_dump(mode="json") for c in acquisition.candles],
                    "closed_candles": [
                        c.model_dump(mode="json") for c in acquisition.closed_candles
                    ],
                    "predictive_window_count": len(acquisition.candles),
                }
                # No respuestas completas: solo campos públicos relevantes.
                names = (
                    "symbol",
                    "status",
                    "baseAsset",
                    "quoteAsset",
                    "baseAssetPrecision",
                    "quotePrecision",
                    "quoteAssetPrecision",
                    "baseSizePrecision",
                    "quoteAmountPrecision",
                    "quoteAmountPrecisionMarket",
                    "maxQuoteAmount",
                    "maxQuoteAmountMarket",
                    "tradeSideType",
                    "isSpotTradingAllowed",
                    "orderTypes",
                    "filters",
                    "makerCommission",
                    "takerCommission",
                )
                report["rules"] = {
                    "fields": {k: rules.fields[k] for k in names if k in rules.fields},
                    "present_fields": sorted(rules.fields),
                    "source": rules.source,
                    "acquired_at": rules.acquired_at,
                }
                report["ticker"] = asdict(ticker)
                # Convención de la misma adquisición, sin solicitudes extra.
                report["klines_format"] = {
                    "row_length": 8,
                    "observed_close_conventions": acquisition.close_conventions,
                }
                report["persistence"] = persistence_check(engine, acquisition)
                report["temporary_database"] = str(path.relative_to(ROOT))
            finally:
                engine.dispose()
            report["verified"] = True
        except MarketError as error:
            report["failure"] = {
                "category": error.category.value,
                "retry_after": error.retry_after,
                "message": str(error),
            }
            report["verified"] = False
        except DiagnosticError as error:
            report["failure"] = {
                "category": error.category.value,
                "message": str(error),
            }
        except CandleConflict:
            report["failure"] = {
                "category": DiagnosticFailure.CANDLE_CONFLICT.value,
                "message": "Diagnostic candle conflict",
            }
        except (
            SQLAlchemyError,
            ValidationError,
            DecimalException,
            CommandError,
            OSError,
        ):
            report["failure"] = {
                "category": DiagnosticFailure.PERSISTENCE.value,
                "message": "Diagnostic persistence failure",
            }
        finally:
            report["requests"] = [asdict(m) for m in client.metadata]
            report["finished_at"] = utc_now()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, help="Small sanitized JSON evidence file"
    )
    args = parser.parse_args()
    report = run_diagnostics()
    serialized = json.dumps(report, default=str, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized, encoding="utf-8")
    else:
        print(serialized)
    return 0 if report["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
