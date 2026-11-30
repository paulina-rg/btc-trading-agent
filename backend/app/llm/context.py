import json
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from pydantic import ValidationError

from app.forecasting.config import MODEL_VERSION
from app.llm.errors import Failure, LLMError
from app.schemas.common import ExecutionMode
from app.schemas.market import MarketSnapshot
from app.schemas.portfolio import Portfolio
from app.schemas.prediction import Prediction


@dataclass(frozen=True, init=False)
class DecisionContext:
    """Copia validada, serializada e inmutable; lecturas devuelven copias nuevas."""

    _market: str
    _portfolio: str
    _reference: str
    candle_date: date
    effective_at: datetime
    mode: ExecutionMode

    def __init__(self, market, prediction, portfolio, effective_at):
        try:
            m = MarketSnapshot.model_validate(market.model_dump())
            p = Prediction.model_validate(prediction.model_dump())
            f = Portfolio.model_validate(portfolio.model_dump())
            if (
                not isinstance(effective_at, datetime)
                or effective_at.utcoffset() is None
            ):
                raise ValueError("aware cutoff required")
            cutoff = effective_at.astimezone(UTC)
            close_at = datetime.combine(m.candle_date + timedelta(days=1), time(), UTC)
            if (
                m.candle_date != p.observed_candle_date
                or p.model_version != MODEL_VERSION
                or not close_at <= cutoff < close_at + timedelta(days=1)
                or f.updated_at > cutoff
            ):
                raise ValueError("context mismatch")
            if (
                f.mode == ExecutionMode.LIVE_PAPER
                and not close_at <= p.generated_at <= cutoff
            ):
                raise ValueError("prediction outside cutoff")
            market_data = m.model_dump(mode="json", exclude={"returns20"})
            market_data.update(
                predicted_return=p.predicted_return,
                target_date=p.target_date.isoformat(),
                model_version=p.model_version,
            )
            portfolio_data = f.model_dump(
                mode="json",
                include={
                    "mode",
                    "strategy",
                    "cash",
                    "quantity_btc",
                    "average_entry_price",
                    "valuation_price",
                    "equity",
                },
            )
            portfolio_data["position"] = "LONG" if f.quantity_btc > 0 else "CASH"
            forecast_condition = p.predicted_return > 0.0005
            sma_condition = m.close > m.sma20
            reference = {
                "date": m.candle_date.isoformat(),
                "threshold": 0.0005,
                "forecast_condition": forecast_condition,
                "sma_condition": sma_condition,
                "signal": "LONG" if forecast_condition and sma_condition else "CASH",
                "reason": "Exposición comprada requiere ambas condiciones estrictas.",
            }
            for key, value in (
                ("_market", market_data),
                ("_portfolio", portfolio_data),
                ("_reference", reference),
            ):
                object.__setattr__(
                    self, key, json.dumps(value, ensure_ascii=False, allow_nan=False)
                )
            if (
                sum(
                    len(s.encode("utf-8"))
                    for s in (self._market, self._portfolio, self._reference)
                )
                > 16384
            ):
                raise ValueError("context too large")
            object.__setattr__(self, "candle_date", m.candle_date)
            object.__setattr__(self, "effective_at", cutoff)
            object.__setattr__(self, "mode", f.mode)
        except (ValidationError, ValueError, TypeError, AttributeError, OverflowError):
            raise LLMError(Failure.CONTEXT) from None

    def market(self):
        return json.loads(self._market)

    def portfolio(self):
        return json.loads(self._portfolio)

    def reference(self):
        return json.loads(self._reference)

    def summary(self):
        return {
            "symbol": "BTCUSDT",
            "candle_date": self.candle_date.isoformat(),
            "effective_at": self.effective_at.isoformat(),
            "mode": self.mode.value,
        }
