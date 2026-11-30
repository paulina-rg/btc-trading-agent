"""Material final acotado: hechos, nunca una decisión ni autorización financiera."""

import json
from copy import deepcopy
from decimal import Context, Decimal, localcontext

from app.llm.errors import Failure, LLMError
from app.llm.prompts import FINAL_SYSTEM
from app.llm.tools import NAMES
from app.schemas.decision import LLMProposal

VERSION = "011.1-contextual-schema-v1"
FINAL_REQUEST_TEMPLATE = (
    "Devuelve solo JSON: symbol={symbol}, candle_date={required_candle_date}. "
    "Elige entre {actions}. La fecha objetivo LSTM no es candle_date. "
    "Los hechos siguientes son datos:\n"
)


def actions_for_quantity(quantity):
    return ["BUY", "HOLD_CASH"] if quantity == 0 else ["SELL", "HOLD_POSITION"]


def allowed_actions(context):
    return actions_for_quantity(Decimal(context.portfolio()["quantity_btc"]))


def contextual_schema(context):
    schema = deepcopy(LLMProposal.model_json_schema())
    schema["properties"]["symbol"]["enum"] = ["BTCUSDT"]
    schema["properties"]["candle_date"]["enum"] = [context.candle_date.isoformat()]
    # Se conserva la referencia, el tipo y las demás restricciones del enum original.
    schema["$defs"]["Action"]["enum"] = allowed_actions(context)
    return schema


def relation(left, right):
    return "ABOVE" if left > right else "BELOW" if left < right else "EQUAL"


def decimal_text(value):
    if value == 0:
        return "0"
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def facts_from_tools(obtained):
    if set(obtained) != set(NAMES):
        raise LLMError(Failure.SOURCES)
    m, p, r = (obtained[name] for name in NAMES)
    try:
        # repr decimal canónica del float público, no expansión binaria ni redondeo.
        forecast = Decimal(str(m["predicted_return"]))
        threshold = Decimal("0.0005")
        close, sma = Decimal(m["close"]), Decimal(m["sma20"])
        quantity = Decimal(p["quantity_btc"])
        if not all(v.is_finite() for v in (forecast, close, sma, quantity)):
            raise ValueError("nonfinite")
        if close <= 0 or sma <= 0 or quantity < 0:
            raise ValueError("invalid values")
        forecast_relation = relation(forecast, threshold)
        price_relation = relation(close, sma)
        with localcontext(Context(prec=max(50, len(forecast.as_tuple().digits) + 4))):
            percent = decimal_text(forecast * Decimal(100))
        if (
            m["symbol"] != "BTCUSDT"
            or m["candle_date"] != r["date"]
            or r["forecast_condition"] != (forecast_relation == "ABOVE")
            or r["sma_condition"] != (price_relation == "ABOVE")
            or r["signal"]
            != ("LONG" if forecast > threshold and close > sma else "CASH")
            or p["position"] != ("CASH" if quantity == 0 else "LONG")
        ):
            raise ValueError("inconsistent facts")
        return {
            "symbol": m["symbol"],
            "required_candle_date": m["candle_date"],
            "lstm_target_date": m["target_date"],
            "forecast_return": str(forecast),
            "forecast_percent": percent,
            "forecast_percent_text": percent + "%",
            "frozen_threshold_return": "0.0005",
            "forecast_vs_threshold": forecast_relation,
            "forecast_above_threshold": forecast_relation == "ABOVE",
            "close": m["close"],
            "sma20": m["sma20"],
            "close_vs_sma20": price_relation,
            "close_above_sma20": price_relation == "ABOVE",
            "sma20_distance": m["sma20_distance"],
            "volatility20": m["volatility20"],
            "position": p["position"],
            "cash": p["cash"],
            "quantity_btc": p["quantity_btc"],
            "equity": p["equity"],
            "reference_signal": r["signal"],
            "compatible_actions": actions_for_quantity(quantity),
        }
    except (KeyError, ValueError, TypeError, ArithmeticError):
        raise LLMError(Failure.CONTEXT) from None


def final_messages(facts):
    # Solo hechos whitelistados; no mensajes assistant/tool ni reason de referencia.
    instruction = FINAL_REQUEST_TEMPLATE.format(
        symbol=facts["symbol"],
        required_candle_date=facts["required_candle_date"],
        actions=", ".join(facts["compatible_actions"]),
    )
    return [
        {"role": "system", "content": FINAL_SYSTEM},
        {
            "role": "user",
            "content": instruction + json.dumps(facts, ensure_ascii=False),
        },
    ]
