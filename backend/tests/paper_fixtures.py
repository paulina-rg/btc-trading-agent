from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.risk.config import load_policy
from app.risk.daily import start_day
from app.risk.types import ExecutionQuote, Identity, MarketConstraints, RiskContext

NOW = datetime(2026, 11, 30, 1, tzinfo=UTC)
MIDNIGHT = NOW.replace(hour=0)
DAY = (NOW - timedelta(days=1)).date()


def context(scenario="OFFICIAL", action="BUY"):
    policy = load_policy()
    identity = Identity(
        session_id=UUID(int=1),
        portfolio_id=UUID(int=2),
        mode="LIVE_PAPER",
        policy_id="risk-v1",
        policy_hash=policy.fingerprint,
        scenario=scenario,
        strategy="LLM_AGENT",
    )
    return RiskContext(
        identity=identity,
        evidence_scope="SYNTHETIC_DIAGNOSTIC",
        state=dict(
            status="RUNNING",
            mode="LIVE_PAPER",
            portfolio_id=UUID(int=2),
            session_id=UUID(int=1),
            changed_at=MIDNIGHT,
        ),
        portfolio=dict(
            portfolio_id=UUID(int=2),
            mode="LIVE_PAPER",
            strategy="LLM_AGENT",
            base_currency="BTC",
            quote_currency="USDT",
            initial_capital="50000",
            cash="50000",
            quantity_btc="0",
            equity="50000",
            updated_at=NOW,
        ),
        effective_at=NOW,
        # Strictly subsequent quote; equality needs backend-issued phases in 014.1.
        decision_at=NOW - timedelta(microseconds=1),
        candle=dict(
            symbol="BTCUSDT",
            interval="1d",
            candle_date=DAY,
            open_time=MIDNIGHT - timedelta(days=1),
            close_time=MIDNIGHT,
            open="60000",
            high="61000",
            low="59000",
            close="60000",
            volume_base="1",
        ),
        snapshot=dict(
            symbol="BTCUSDT",
            candle_date=DAY,
            close="60000",
            returns20=[0.0] * 20,
            sma20="60000",
            sma20_distance=0.0,
            volatility20=0.0,
        ),
        prediction=dict(
            prediction_id=UUID(int=3),
            symbol="BTCUSDT",
            observed_candle_date=DAY,
            target_date=NOW.date(),
            predicted_return=0.0005,
            model_version="synthetic",
            generated_at=MIDNIGHT,
        ),
        proposal=dict(
            action=action, symbol="BTCUSDT", candle_date=DAY, reason="Synthetic"
        ),
        daily=start_day(
            identity, "50000", MIDNIGHT, "synthetic midnight fixture", policy
        ),
        quote=ExecutionQuote(
            symbol="BTCUSDT",
            reference_price="60000",
            acquired_at=NOW,
            source="SYNTHETIC",
            max_age_seconds=60,
            freshness_evidence="synthetic test convention only",
            freshness_scope="SYNTHETIC_DIAGNOSTIC",
        ),
        constraints=MarketConstraints(
            symbol="BTCUSDT",
            verified=True,
            spot_allowed=True,
            acquired_at=NOW,
            source="synthetic quantity lattice; not MEXC",
            synthetic=True,
            quantity_precision=8,
            money_precision=2,
            quantity_step="0.000001",
            min_quantity="0.000001",
            min_notional="1",
            max_notional="4000000",
        ),
    )
