"""Synthetic inputs only. Existing market, grounded, risk and broker code runs."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

from app.agent.boundary import PersistentTestSimulation
from app.agent.dependencies import ControlledDependencies
from app.agent.orchestrator import Orchestrator
from app.forecasting.config import MODEL_VERSION
from app.llm.grounded_reasons import build_options
from app.llm.tools import NAMES, execute
from app.market.indicators import build_snapshot
from app.risk.config import load_policy
from app.risk.types import ExecutionQuote, Identity, MarketConstraints
from app.schemas.decision import LLMProposal
from app.schemas.market import MarketCandle
from app.schemas.prediction import Prediction


class Clock:
    def __init__(self):
        self.at = datetime(2026, 11, 25, 0, tzinfo=UTC)
        self.elapsed = 100.0

    def now(self):
        return self.at

    def monotonic(self):
        return self.elapsed

    def advance(self, seconds):
        self.at += timedelta(seconds=seconds)
        self.elapsed += seconds


class Market:
    def __init__(self, clock):
        self.clock = clock
        self.price = "60000"
        self.duration = 0.1
        self.age = 0
        self.rules_age = 0
        self.fail = False

    def acquire(self):
        if self.fail:
            raise OSError("Synthetic unavailable")
        midnight = self.clock.at.replace(hour=0, minute=0, second=0, microsecond=0)
        candles = tuple(
            MarketCandle(
                symbol="BTCUSDT",
                interval="1d",
                candle_date=(midnight - timedelta(days=i)).date(),
                open_time=midnight - timedelta(days=i),
                close_time=midnight - timedelta(days=i - 1),
                open="60000",
                high="61000",
                low="59000",
                close="60000",
                volume_base="1",
            )
            for i in range(21, 0, -1)
        )
        return SimpleNamespace(
            candles=candles,
            snapshot=build_snapshot(candles),
            cutoff=self.clock.at,
            acquired_at=self.clock.at,
        )

    def quote(self):
        self.clock.advance(self.duration)
        return ExecutionQuote(
            symbol="BTCUSDT",
            reference_price=self.price,
            acquired_at=self.clock.at - timedelta(seconds=self.age),
            source="SYNTHETIC",
            max_age_seconds=30,
            freshness_scope="SYNTHETIC_DIAGNOSTIC",
            freshness_evidence="015.A synthetic controlled receipt",
        )

    def rules(self):
        return MarketConstraints(
            symbol="BTCUSDT",
            verified=True,
            spot_allowed=True,
            synthetic=True,
            acquired_at=self.clock.at - timedelta(seconds=self.rules_age),
            source="015.A synthetic lattice; not MEXC",
            quantity_precision=6,
            money_precision=2,
            quantity_step="0.000001",
            min_quantity="0.000001",
            min_notional="1",
            max_notional="4000000",
        )


class Forecast:
    def __init__(self, clock):
        self.clock = clock
        self.calls = 0
        self.hook = lambda: None

    def predict(self, snapshot):
        self.calls += 1
        self.hook()
        return Prediction(
            prediction_id=uuid4(),
            symbol="BTCUSDT",
            observed_candle_date=snapshot.candle_date,
            target_date=snapshot.candle_date + timedelta(days=1),
            predicted_return=0.001,
            model_version=MODEL_VERSION,
            generated_at=self.clock.at,
        )


class LLM:
    def __init__(self):
        self.action = "BUY"
        self.calls = 0
        self.hook = lambda: None

    def propose(self, context):
        self.calls += 1
        self.hook()
        obtained = {name: execute(name, context) for name in NAMES}
        _, options = build_options(obtained, context)
        option = next(option for option in options if option.action == self.action)
        return SimpleNamespace(
            proposal=LLMProposal(
                action=self.action,
                symbol="BTCUSDT",
                candle_date=context.candle_date,
                reason=option.text,
            ),
            obtained=obtained,
        )


def assembly(*, scenario="OFFICIAL"):
    clock, llm = Clock(), LLM()
    market, forecast = Market(clock), Forecast(clock)
    boundary = PersistentTestSimulation.create()
    identity = Identity(
        session_id=uuid4(),
        portfolio_id=uuid4(),
        mode="LIVE_PAPER",
        strategy="LLM_AGENT",
        policy_id="risk-v1",
        policy_hash=load_policy().fingerprint,
        scenario=scenario,
    )
    dependencies = ControlledDependencies(
        market, forecast, llm, clock.now, clock.monotonic, lambda: True
    )
    agent = Orchestrator(boundary, identity, dependencies)
    agent.broker.initialize(identity, clock.at.replace(hour=0))
    agent.startup()
    agent.controls.change("RUNNING")
    clock.advance(3600)
    return SimpleNamespace(
        agent=agent,
        boundary=boundary,
        clock=clock,
        market=market,
        llm=llm,
        forecast=forecast,
        identity=identity,
    )
