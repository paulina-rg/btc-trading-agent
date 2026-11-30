from app.llm.errors import Failure, LLMError

VERSION = "011-tools-v1"
NAMES = ("get_market_snapshot", "get_portfolio_state", "get_reference_signal")


def definitions():
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
            },
        }
        for name, description in zip(
            NAMES,
            (
                "Lee mercado diario y pronóstico LSTM preparados.",
                "Lee cartera virtual preparada.",
                "Lee señal contextual de referencia congelada.",
            ),
        )
    ]


def validate_call(call):
    if not isinstance(call, dict) or set(call) - {"function", "id", "type"}:
        raise LLMError(Failure.ARGUMENTS)
    function = call.get("function")
    if not isinstance(function, dict) or set(function) - {"name", "arguments", "index"}:
        raise LLMError(Failure.ARGUMENTS)
    name = function.get("name")
    if not isinstance(name, str) or name not in NAMES:
        raise LLMError(Failure.TOOL)
    if type(function.get("arguments")) is not dict or function["arguments"] != {}:
        raise LLMError(Failure.ARGUMENTS)
    return name


def execute(name, context):
    if name == NAMES[0]:
        return context.market()
    if name == NAMES[1]:
        return context.portfolio()
    if name == NAMES[2]:
        return context.reference()
    raise LLMError(Failure.TOOL)
