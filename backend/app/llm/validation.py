import json
import math
import unicodedata

from pydantic import ValidationError

from app.llm.errors import Failure, LLMError
from app.schemas.decision import LLMProposal


def strict_json(text, *, limit=131072, failure=Failure.OUTER):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate")
            result[key] = value
        return result

    def constant(_):
        raise ValueError("nonfinite")

    def number(value):
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError("nonfinite")
        return parsed

    try:
        if not isinstance(text, str) or len(text.encode("utf-8")) > limit:
            raise ValueError("size")
        result = json.loads(
            text, object_pairs_hook=pairs, parse_constant=constant, parse_float=number
        )
        if not isinstance(result, dict):
            raise ValueError("object required")
        return result
    except (ValueError, TypeError, RecursionError, UnicodeError):
        raise LLMError(failure) from None


def _contract(data):
    try:
        proposal = LLMProposal.model_validate(data)
        if any(unicodedata.category(c) in ("Cc", "Cf", "Cs") for c in proposal.reason):
            raise ValueError("control character")
        return proposal
    except (ValidationError, ValueError):
        raise LLMError(Failure.JSON) from None


def validate_proposal(text, candle_date, limit=8192):
    proposal = _contract(strict_json(text, limit=limit, failure=Failure.JSON))
    if proposal.candle_date != candle_date:
        raise LLMError(Failure.JSON)
    return proposal


def validate_contextual_proposal(text, context, limit=8192):
    from app.llm.generation import allowed_actions

    proposal = _contract(strict_json(text, limit=limit, failure=Failure.JSON))
    if (
        proposal.symbol != "BTCUSDT"
        or proposal.candle_date != context.candle_date
        or proposal.action not in allowed_actions(context)
    ):
        raise LLMError(Failure.PROPOSAL_CONTEXT)
    return proposal


def validate_contextual_v5(text, context, limit=8192):
    from app.llm.generation_v5 import REASON_LIMIT

    proposal = validate_contextual_proposal(text, context, limit)
    if len(proposal.reason) > REASON_LIMIT:
        raise LLMError(Failure.PROPOSAL_CONTEXT)
    # Completeness/coherence require semantic review, never punctuation repair.
    return proposal
