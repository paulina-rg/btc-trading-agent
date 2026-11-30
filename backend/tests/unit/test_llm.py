import json
import subprocess
import sys
import threading
import time
from dataclasses import replace
from datetime import timedelta

import httpx
import pytest

from app.llm.client import OllamaClient
from app.llm.config import LLMConfig
from app.llm.context import DecisionContext
from app.llm.diagnostics import cases
from app.llm.errors import Failure, LLMError
from app.llm.service import LLMService
from app.llm.tools import NAMES, definitions, execute, validate_call
from app.llm.validation import strict_json, validate_proposal
from app.schemas.market import MarketSnapshot
from app.schemas.portfolio import Portfolio
from app.schemas.prediction import Prediction

TAG = "qwen2.5:3b-instruct-q4_K_M"
DIGEST = "a" * 64  # Solo identidad sintética de MockTransport.


@pytest.fixture
def config():
    return LLMConfig(TAG, DIGEST, "0.40.19")


@pytest.fixture
def context():
    return cases()[0][1]


def proposal(context, **changes):
    return {
        "action": "BUY",
        "symbol": "BTCUSDT",
        "candle_date": context.candle_date.isoformat(),
        "reason": "Pronóstico positivo y cierre superior a SMA20.",
        **changes,
    }


def reply(content="", names=(), **changes):
    data = {
        "model": TAG,
        "done": True,
        "done_reason": "stop",
        "message": {"role": "assistant", "content": content},
    }
    if names:
        data["message"]["tool_calls"] = [
            {"function": {"name": n, "arguments": {}}} for n in names
        ]
    return {**data, **changes}


def client_for(config, chats=(), *, tags=None, show=None, requests=None):
    responses = iter(chats)

    def handle(request):
        if requests is not None:
            requests.append(request)
        path = request.url.path
        if path == "/api/version":
            data = {"version": "0.40.19"}
        elif path == "/api/tags":
            data = (
                tags
                if tags is not None
                else {"models": [{"name": TAG, "digest": DIGEST}]}
            )
        elif path == "/api/show":
            data = (
                show
                if show is not None
                else {
                    "details": {"family": "qwen2", "quantization_level": "Q4_K_M"},
                    "capabilities": ["completion", "tools"],
                }
            )
        elif path == "/api/ps":
            data = {"models": []}
        else:
            data = next(responses)
        return httpx.Response(200, json=data)

    return OllamaClient(config, transport=httpx.MockTransport(handle))


@pytest.mark.parametrize(
    "url",
    [
        "https://127.0.0.1:11434",
        "http://localhost:11434",
        "http://127.0.0.1:11435",
        "http://example.com",
        "http://127.0.0.1:11434/",
        "http://u:p@127.0.0.1:11434",
        "http://127.0.0.1:11434/api",
        "http://[::1]:11434",
    ],
)
def test_config_rejects_destinations(config, url):
    with pytest.raises(LLMError):
        replace(config, base_url=url)


@pytest.mark.parametrize(
    "changes",
    [
        {"digest": ""},
        {"digest": "b" * 63},
        {"model": "latest"},
        {"budget_seconds": 181},
        {"budget_seconds": float("nan")},
        {"read_seconds": 0},
        {"max_calls": True},
        {"max_rounds": 1.1},
        {"ollama_version": "preview"},
        {"max_context_bytes": -1},
    ],
)
def test_config_bounds(config, changes):
    with pytest.raises(LLMError):
        replace(config, **changes)


@pytest.mark.parametrize("action", ["BUY", "SELL", "HOLD_POSITION", "HOLD_CASH"])
def test_four_actions(context, action):
    assert (
        validate_proposal(
            json.dumps(proposal(context, action=action)), context.candle_date
        ).action
        == action
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"action": "WAIT"},
        {"action": 1},
        {"symbol": "ETHUSDT"},
        {"symbol": 1},
        {"candle_date": "2020-01-02"},
        {"candle_date": "2020-02-30"},
        {"candle_date": 1},
        {"reason": ""},
        {"reason": " "},
        {"reason": 3},
        {"reason": "a" * 1001},
        {"reason": "x\ny"},
        {"reason": "x\u0000"},
        {"reason": "x\u202ey"},
        {"quantity": "1"},
        {"risk": "approved"},
    ],
)
def test_bad_proposals(context, changes):
    with pytest.raises(LLMError) as error:
        validate_proposal(json.dumps(proposal(context, **changes)), context.candle_date)
    assert error.value.failure == Failure.JSON


@pytest.mark.parametrize(
    "text",
    [
        "[]",
        "null",
        "true",
        "1",
        '"text"',
        "{} junk",
        "```json\n{}\n```",
        '{"a":1,"a":2}',
        '{"a":{"x":1,"x":2}}',
        '{"a":NaN}',
        '{"a":Infinity}',
        '{"a":-Infinity}',
        "{",
        "",
        "{}{}",
    ],
)
def test_strict_json(text):
    with pytest.raises(LLMError):
        strict_json(text)


@pytest.mark.parametrize("field", ["action", "symbol", "candle_date", "reason"])
def test_missing_fields(context, field):
    data = proposal(context)
    del data[field]
    with pytest.raises(LLMError):
        validate_proposal(json.dumps(data), context.candle_date)


def test_proposal_size(context):
    with pytest.raises(LLMError):
        validate_proposal(" " * 8193, context.candle_date)


def make_context(context, **changes):
    md = context.market()
    for key in ("predicted_return", "target_date", "model_version"):
        md.pop(key)
    m = MarketSnapshot(**{**md, "returns20": [0.001] * 20, **changes.get("market", {})})
    p = Prediction(
        prediction_id="00000000-0000-0000-0000-000000000002",
        symbol="BTCUSDT",
        observed_candle_date=m.candle_date,
        target_date=m.candle_date + timedelta(days=1),
        predicted_return=changes.get("forecast", 0.001),
        model_version=changes.get("model_version", "lstm-v1"),
        generated_at=changes.get("generated_at", context.effective_at),
    )
    pd = context.portfolio()
    pd.pop("position")
    f = Portfolio(
        **{
            **pd,
            "portfolio_id": "00000000-0000-0000-0000-000000000001",
            "base_currency": "BTC",
            "quote_currency": "USDT",
            "initial_capital": "50000",
            "updated_at": context.effective_at,
            **changes.get("portfolio", {}),
        }
    )
    return DecisionContext(m, p, f, changes.get("cutoff", context.effective_at))


def test_context_exact_decimal_isolation_null(context):
    changed = make_context(
        context,
        market={"close": "110.1234567890123456789"},
        portfolio={"quantity_btc": "1", "valuation_price": None, "equity": None},
    )
    assert changed.market()["close"] == "110.1234567890123456789"
    assert changed.portfolio()["equity"] is None
    copy = changed.market()
    copy["close"] = "1"
    assert changed.market()["close"] != "1"
    with pytest.raises(AttributeError):
        changed._market = "{}"


@pytest.mark.parametrize(
    "changes",
    [
        {"forecast": 0.0005},
        {"forecast": -0.1},
        {"market": {"close": "100", "sma20": "100"}},
    ],
)
def test_strict_frozen_reference(context, changes):
    assert make_context(context, **changes).reference()["signal"] == "CASH"


@pytest.mark.parametrize(
    "changes",
    [
        {"cutoff": None},
        {"cutoff": "2020"},
        {"model_version": "wrong"},
        {"cutoff": None},
        {"portfolio": {"updated_at": "2020-01-03T00:00:00Z"}},
        {"portfolio": {"mode": "LIVE_PAPER"}, "generated_at": "2020-01-03T00:00:00Z"},
    ],
)
def test_invalid_context(context, changes):
    with pytest.raises(LLMError):
        make_context(context, **changes)


def test_future_candle_and_old_context(context):
    for delta in (-1, 1):
        with pytest.raises(LLMError):
            make_context(context, cutoff=context.effective_at + timedelta(days=delta))
    replay = make_context(context, generated_at="2026-11-29T00:00:00Z")
    assert replay.reference()["signal"] == "LONG"


@pytest.mark.parametrize("name", NAMES)
def test_tools(context, name):
    assert validate_call({"function": {"name": name, "arguments": {}}}) == name
    assert execute(name, context)
    assert all(
        t["function"]["parameters"]["additionalProperties"] is False
        for t in definitions()
    )


@pytest.mark.parametrize(
    "call",
    [
        {},
        {"function": {}},
        {"function": {"name": "run_shell", "arguments": {}}},
        {"function": {"name": NAMES[0], "arguments": {"sql": "select 1"}}},
        {"function": {"name": NAMES[0], "arguments": "{}"}},
        {"function": {"name": NAMES[0], "arguments": []}},
    ],
)
def test_bad_tools(call):
    with pytest.raises(LLMError):
        validate_call(call)


def test_full_flow(config, context):
    requests = []
    client = client_for(
        config,
        [reply(names=NAMES), reply(json.dumps(proposal(context)))],
        requests=requests,
    )
    result = LLMService(client).propose(context)
    assert result.proposal.action == "BUY"
    assert result.tool_names == NAMES
    bodies = [json.loads(r.content) for r in requests if r.url.path == "/api/chat"]
    assert bodies[0]["stream"] is False
    assert len(bodies[0]["tools"]) == 3
    assert "tools" not in bodies[1]
    from app.llm.generation import contextual_schema

    assert bodies[1]["format"] == contextual_schema(context)
    assert [m["role"] for m in bodies[1]["messages"]] == ["system", "user"]
    assert "required_candle_date" in bodies[1]["messages"][1]["content"]
    assert result.total_seconds >= 0
    assert not client._http._trust_env
    assert not client._http.follow_redirects


def test_separate_rounds(config, context):
    chats = [reply(names=[n]) for n in NAMES] + [reply(json.dumps(proposal(context)))]
    assert LLMService(client_for(config, chats)).propose(context).tool_names == NAMES


@pytest.mark.parametrize(
    "chats,failure",
    [
        ([reply()], Failure.SOURCES),
        ([reply(names=[NAMES[0]]), reply(names=[NAMES[0]])], Failure.LIMIT),
        ([reply(names=[NAMES[0]] * 7)], Failure.LIMIT),
        ([reply(names=["shell"])], Failure.TOOL),
        ([reply(names=NAMES), reply(names=[NAMES[0]])], Failure.TOOL),
        ([reply(names=NAMES), reply("not JSON")], Failure.JSON),
    ],
)
def test_flow_errors(config, context, chats, failure):
    with pytest.raises(LLMError) as error:
        LLMService(client_for(config, chats)).propose(context)
    assert error.value.failure == failure


def test_round_limit(config, context):
    with pytest.raises(LLMError) as error:
        LLMService(
            client_for(replace(config, max_rounds=1), [reply(names=[NAMES[0]])])
        ).propose(context)
    assert error.value.failure == Failure.SOURCES


@pytest.mark.parametrize(
    "tags,failure",
    [
        ({"models": []}, Failure.MISSING),
        ({"models": [{"name": TAG, "digest": "b" * 64}]}, Failure.DIGEST),
        ({"models": None}, Failure.OUTER),
        ({"models": [{"name": TAG, "model": "wrong"}]}, Failure.MODEL),
    ],
)
def test_wrong_identity_no_inference(config, context, tags, failure):
    requests = []
    with pytest.raises(LLMError) as error:
        LLMService(client_for(config, tags=tags, requests=requests)).propose(context)
    assert error.value.failure == failure
    assert all(r.url.path != "/api/chat" for r in requests)


@pytest.mark.parametrize(
    "changes,failure",
    [
        ({"done": False}, Failure.TRUNCATED),
        ({"done_reason": "length"}, Failure.TRUNCATED),
        ({"model": "other"}, Failure.MODEL),
        ({"message": {}}, Failure.OUTER),
        ({"message": {"role": "user", "content": ""}}, Failure.OUTER),
        ({"eval_count": -1}, Failure.OUTER),
        ({"total_duration": True}, Failure.OUTER),
    ],
)
def test_bad_chat_response(config, changes, failure):
    with pytest.raises(LLMError) as error:
        client_for(config, [reply(**changes)]).chat([])
    assert error.value.failure == failure


def test_metrics_and_no_thinking(config):
    client = client_for(
        config, [reply(total_duration=1000000000, eval_count=10), reply()]
    )
    _, metrics = client.chat([])
    assert metrics["total_duration_seconds"] == 1
    assert metrics["eval_count"] == 10
    assert "eval_duration_seconds" not in metrics
    assert "total_duration_seconds" not in client.chat([])[1]


@pytest.mark.parametrize("status", [301, 302, 400, 404, 429, 500])
def test_http_no_redirect(config, status):
    requests = []

    def handle(request):
        requests.append(request)
        return httpx.Response(status, headers={"location": "https://example.com"})

    client = OllamaClient(config, transport=httpx.MockTransport(handle))
    with pytest.raises(LLMError):
        client.version()
    assert len(requests) == 1


@pytest.mark.parametrize(
    "exception,failure",
    [
        (httpx.ConnectError, Failure.UNAVAILABLE),
        (httpx.ConnectTimeout, Failure.TIMEOUT),
        (httpx.ReadTimeout, Failure.TIMEOUT),
    ],
)
def test_network_errors(config, exception, failure):
    def handle(request):
        raise exception("private detail", request=request)

    with pytest.raises(LLMError) as error:
        OllamaClient(config, transport=httpx.MockTransport(handle)).version()
    assert error.value.failure == failure
    assert "private" not in str(error.value)


@pytest.mark.parametrize(
    "body", [b"not JSON", b"[]", b"\xff", b'{"x":1,"x":2}', b" " * 131073]
)
def test_bad_outer(config, body):
    with pytest.raises(LLMError):
        OllamaClient(
            config,
            transport=httpx.MockTransport(lambda _: httpx.Response(200, content=body)),
        ).version()


def test_endpoint_allowlist(config):
    client = client_for(config)
    for method, endpoint in [
        ("POST", "/api/pull"),
        ("DELETE", "/api/tags"),
        ("GET", "https://example.com"),
    ]:
        with pytest.raises(LLMError):
            client._request(method, endpoint)


def test_total_budget_and_busy(config, context):
    entered, release = threading.Event(), threading.Event()

    def handle(_):
        entered.set()
        release.wait(2)
        return httpx.Response(200, json={"version": "0.40.19"})

    client = OllamaClient(
        replace(config, budget_seconds=0.05), transport=httpx.MockTransport(handle)
    )
    service = LLMService(client)
    start = time.monotonic()
    try:
        with pytest.raises(LLMError) as error:
            service.propose(context)
        assert entered.is_set()
        assert error.value.failure == Failure.BUDGET
        assert time.monotonic() - start < 0.5
        with pytest.raises(LLMError) as busy:
            service.propose(context)
        assert busy.value.failure == Failure.BUSY
    finally:
        release.set()


def test_injected_clock(config, context):
    now = [0]

    def clock():
        now[0] += 181
        return now[0]

    with pytest.raises(LLMError) as error:
        LLMService(client_for(config), clock=clock).propose(context)
    assert error.value.failure == Failure.BUDGET


def test_invalid_context_no_network(config):
    requests = []
    with pytest.raises(LLMError):
        LLMService(client_for(config, requests=requests)).propose({})
    assert requests == []


def test_imports_no_requests():
    code = """
import httpx, socket, importlib
def forbidden(*args, **kwargs):
    raise RuntimeError('Network during import')
httpx.Client.send = forbidden
socket.socket.connect = forbidden
names = ('config', 'context', 'client', 'tools', 'prompts', 'service', 'diagnostics')
for name in names:
    importlib.import_module('app.llm.' + name)
"""
    assert (
        subprocess.run([sys.executable, "-c", code], capture_output=True).returncode
        == 0
    )


def test_optimized_validation():
    code = """
from datetime import date
from app.llm.validation import validate_proposal
from app.llm.errors import LLMError
try:
    validate_proposal('{"action":"INVALID"}', date(2020,1,1))
except LLMError:
    raise SystemExit(0)
raise SystemExit(2)
"""
    assert (
        subprocess.run(
            [sys.executable, "-O", "-c", code], capture_output=True
        ).returncode
        == 0
    )


def test_fastapi_routes_unchanged(client):
    assert set(client.get("/openapi.json").json()["paths"]) == {"/api/v1/health"}


def test_no_market_sql_or_commands(config, context, monkeypatch):
    import sqlite3

    from app.market.client import MexcClient

    def forbidden(*args, **kwargs):
        raise AssertionError("Forbidden side effect")

    monkeypatch.setattr(sqlite3, "connect", forbidden)
    monkeypatch.setattr(MexcClient, "__init__", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    before = (context.market(), context.portfolio(), context.reference())
    result = LLMService(
        client_for(config, [reply(names=NAMES), reply(json.dumps(proposal(context)))])
    ).propose(context)
    assert result.proposal
    assert before == (context.market(), context.portfolio(), context.reference())


def test_safe_error_log(config, context, caplog):
    def handle(request):
        return httpx.Response(500, text="secret-private-body")

    client = OllamaClient(config, transport=httpx.MockTransport(handle))
    with pytest.raises(LLMError):
        LLMService(client).propose(context)
    assert "http_failure" in caplog.text
    assert "secret-private-body" not in caplog.text


def test_repeated_proposals_isolated(config, context):
    requests = []
    chats = [reply(names=NAMES), reply(json.dumps(proposal(context)))] * 2
    service = LLMService(client_for(config, chats, requests=requests))
    assert service.propose(context).proposal == service.propose(context).proposal
    chats = [json.loads(r.content) for r in requests if r.url.path == "/api/chat"]
    assert chats[0]["messages"] == chats[2]["messages"]
    assert len(chats[2]["messages"]) == 2


def test_all_or_nothing_tool_validation(config, context, monkeypatch):
    import app.llm.service as module

    executed = []
    monkeypatch.setattr(module, "execute", lambda *a: executed.append(a))
    with pytest.raises(LLMError):
        LLMService(client_for(config, [reply(names=[NAMES[0], "shell"])])).propose(
            context
        )
    assert executed == []


def test_context_revalidates_mutated_public_models(context):
    md = context.market()
    for key in ("predicted_return", "target_date", "model_version"):
        md.pop(key)
    m = MarketSnapshot(**md, returns20=[0.001] * 20)
    m.symbol = "ETHUSDT"
    with pytest.raises(LLMError):
        DecisionContext(m, None, None, context.effective_at)


@pytest.mark.parametrize("text", ['{"x":1e999}', '{"x":-1e999}'])
def test_exponent_overflow_rejected(text):
    with pytest.raises(LLMError):
        strict_json(text)


def test_client_context_limit(config):
    with pytest.raises(LLMError) as error:
        client_for(config).chat([{"role": "user", "content": "x" * 24577}])
    assert error.value.failure == Failure.SIZE


def test_response_metrics_invalid_no_secret(config):
    client = client_for(
        config,
        [
            reply(
                message={
                    "role": "assistant",
                    "content": "ok",
                    "thinking": "private reasoning",
                }
            )
        ],
    )
    message, _ = client.chat([])
    assert message == {"role": "assistant", "content": "ok"}


def test_six_cases_predefined():
    battery = cases()
    assert len(battery) == 6
    assert battery[-1][1].candle_date.isoformat() == "2026-11-18"
    assert battery[-1][1].reference()["signal"] == "CASH"
    assert [c.portfolio()["position"] for _, c in battery] == [
        "CASH",
        "CASH",
        "LONG",
        "LONG",
        "CASH",
        "CASH",
    ]


@pytest.mark.parametrize(
    "field", ["prompt_version", "tools_version", "output_schema_version", "generation"]
)
def test_versioned_configuration_mismatch(tmp_path, monkeypatch, field):
    import app.llm.config as module

    data = json.loads(module.IDENTITY.read_text(encoding="utf-8"))
    data[field] = "incompatible"
    path = tmp_path / "identity.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(module, "IDENTITY", path)
    with pytest.raises(LLMError) as error:
        LLMConfig.load()
    assert error.value.failure == Failure.CONFIG
