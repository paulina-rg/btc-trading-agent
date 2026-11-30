"""Unambiguous derived facts; original tool results and v4 remain unchanged."""

import json

from app.llm.generation import contextual_schema as schema_v4
from app.llm.generation import facts_from_tools as facts_v4
from app.llm.prompts_v5 import FINAL_SYSTEM

VERSION = "011.5-contextual-schema-v1"
REASON_LIMIT = 450


def contextual_schema(context):
    schema = schema_v4(context)
    schema["properties"]["reason"]["maxLength"] = REASON_LIMIT
    return schema


def facts_from_tools(obtained):
    facts = facts_v4(obtained)  # Validates strict conditions against actual results.
    has_btc = facts.pop("position") == "LONG"
    target_long = facts.pop("reference_signal") == "LONG"
    facts.update(
        current_portfolio_position="HAS_BTC" if has_btc else "NO_BTC",
        reference_target_exposure="LONG_BTC" if target_long else "ZERO_BTC",
        reference_action_if_followed=("HOLD_POSITION" if has_btc else "BUY")
        if target_long
        else ("SELL" if has_btc else "HOLD_CASH"),
        frozen_threshold_percent="0.05",
        frozen_threshold_percent_text="0.05%",
    )
    return facts


def final_messages(facts):
    return [
        {"role": "system", "content": FINAL_SYSTEM},
        {
            "role": "user",
            "content": (
                "Devuelve solo JSON con symbol="
                + facts["symbol"]
                + ", candle_date="
                + facts["required_candle_date"]
                + ". Elige libremente entre "
                + ", ".join(facts["compatible_actions"])
                + ". Hechos completos obtenidos de herramientas:\n"
                + json.dumps(facts, ensure_ascii=False)
            ),
        },
    ]
