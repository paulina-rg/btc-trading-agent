"""Live boundary on isolated files with simulated public/local HTTP transports."""

import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import httpx

from app.agent.live import broker, database, runtime
from app.llm.config import QWEN3_DIGEST, QWEN3_TAG
from app.llm.tools import NAMES
from tests.unit.test_live_market import fields
from tests.unit.test_llm import reply


def assembly(monkeypatch, directory, *, action="HOLD_CASH"):
    monkeypatch.setattr(database, "RUNTIME_PATH", directory / "agent.sqlite3")
    for module in (broker, database, runtime):
        monkeypatch.setattr(module, "storage_guard", lambda: 6 * 1024**3)
    selected = [action]
    requests = []
    before_proposal = [lambda: None]
    price = ["60000"]
    day_offset = [0]
    server_offset = [0]

    def ms(value):
        return int(value.timestamp() * 1000)

    def market(request):
        requests.append(("MEXC_SIMULATED", request.url.path))
        now = datetime.now(UTC) + timedelta(days=day_offset[0])
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        if request.url.path == "/api/v3/time":
            data = {"serverTime": ms(now + timedelta(seconds=server_offset[0]))}
        elif request.url.path == "/api/v3/exchangeInfo":
            data = {
                "symbols": [
                    fields()
                    | {
                        "baseSizePrecision": "0.000001",
                        "quoteAssetPrecision": 2,
                        "quotePrecision": 2,
                        "maxQuoteAmountMarket": "4000000",
                        "filters": [
                            {
                                "filterType": "PERCENT_PRICE_BY_SIDE",
                                "bidMultiplierUp": "0.005",
                                "askMultiplierDown": "0.005",
                            }
                        ],
                    }
                ]
            }
        elif request.url.path == "/api/v3/ticker/price":
            data = {"symbol": "BTCUSDT", "price": price[0]}
        elif request.url.path == "/api/v3/klines":
            data = []
            for i in range(21, -1, -1):
                opened = midnight - timedelta(days=i)
                data.append(
                    [
                        ms(opened),
                        "60000",
                        "61000",
                        "59000",
                        "60000",
                        "1",
                        ms(opened + timedelta(days=1)),
                        "60000",
                    ]
                )
        else:
            raise AssertionError("Unauthorized endpoint")
        return httpx.Response(200, json=data)

    def llm(request):
        requests.append(("OLLAMA_SIMULATED", request.url.path))
        if request.url.path == "/api/version":
            data = {"version": "0.40.19"}
        elif request.url.path == "/api/tags":
            data = {
                "models": [
                    {"name": QWEN3_TAG, "digest": QWEN3_DIGEST, "size": 2497293803}
                ]
            }
        elif request.url.path == "/api/show":
            data = {
                "details": {"family": "qwen3", "quantization_level": "Q4_K_M"},
                "capabilities": ["completion", "tools"],
            }
        elif request.url.path == "/api/ps":
            data = {
                "models": [
                    {
                        "name": QWEN3_TAG,
                        "digest": QWEN3_DIGEST,
                        "context_length": 2048,
                        "size_vram": 0,
                    }
                ]
            }
        elif request.url.path == "/api/chat":
            body = json.loads(request.content)
            if "tools" in body:
                data = reply(names=NAMES, model=QWEN3_TAG)
            else:
                before_proposal[0]()
                schema = body["format"]
                actions = schema["$defs"]["Action"]["enum"]
                index = actions.index(selected[0])
                proposal = {
                    "action": selected[0],
                    "symbol": "BTCUSDT",
                    "candle_date": schema["properties"]["candle_date"]["enum"][0],
                    "reason": schema["properties"]["reason"]["enum"][index],
                }
                data = reply(json.dumps(proposal), model=QWEN3_TAG)
        else:
            raise AssertionError("Unauthorized Ollama endpoint")
        return httpx.Response(200, json=data)

    boundary = database.LiveDatabase(
        database._ASSEMBLY, SimpleNamespace(auth_enabled=True)
    )
    agent = runtime.LiveRuntime(
        boundary,
        market_transport=httpx.MockTransport(market),
        llm_transport=httpx.MockTransport(llm),
        resource_reader=lambda: 6 * 1024**3,
    )
    agent.startup()
    return SimpleNamespace(
        agent=agent,
        boundary=boundary,
        requests=requests,
        action=selected,
        before_proposal=before_proposal,
        price=price,
        day_offset=day_offset,
        server_offset=server_offset,
    )
