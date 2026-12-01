from agent_fixtures import assembly
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.security_config import SecuritySettings


def test_repeated_lifespans_recover_stopped():
    from app.main import create_app

    fixture = assembly()
    app = create_app(
        Settings(),
        security=SecuritySettings(
            auth_enabled=True,
            admin_auth_secret="Synthetic_Admin_012_abcdefghijklmnopqrstuvwxyz"[:42]
            + "A",
            llm_gateway_api_key="Synthetic_Gateway_012_abcdefghijklmnopqrstuvwxyz"[:42]
            + "A",
        ),
        controlled_agent=fixture.agent,
        controlled_background=True,
    )
    try:
        previous = fixture.agent.controls.read()["generation"]
        for _ in range(2):
            with TestClient(app, base_url="http://localhost:8000"):
                assert fixture.agent.controls.read()["state"]["status"] == "STOPPED"
                assert fixture.agent.controls.read()["generation"] > previous
                fixture.agent.controls.change("RUNNING")
                previous = fixture.agent.controls.read()["generation"]
            assert app.state.agent_shutdown_complete
            assert fixture.agent.controls.read()["state"]["status"] == "STOPPED"
    finally:
        fixture.boundary.close()


def test_insufficient_capital_for_fixture_minimum_is_normal_rejection():
    fixture = assembly()
    original = fixture.market.rules

    def expensive_minimum():
        value = original()
        return type(value).model_validate(
            value.model_dump() | {"min_notional": "60000"}
        )

    fixture.market.rules = expensive_minimum
    try:
        result = fixture.agent.cycle()
        assert result["status"] == "REJECTED"
        assert result["reason"] == "MINIMUM_ORDER_NOT_MET"
        assert fixture.agent.controls.read()["state"]["status"] == "RUNNING"
        assert (
            fixture.agent.broker.inspect(fixture.identity)["portfolio"]["cash"]
            == "50000"
        )
    finally:
        fixture.boundary.close()


def test_existing_market_service_with_simulated_transport():
    import httpx

    from app.market.client import MexcClient
    from app.market.service import MarketService

    fixture = assembly()
    acquisition = fixture.market.acquire()

    def handler(request):
        if request.url.path.endswith("/time"):
            return httpx.Response(
                200, json={"serverTime": int(fixture.clock.at.timestamp() * 1000)}
            )
        return httpx.Response(
            200,
            json=[
                [
                    int(c.open_time.timestamp() * 1000),
                    str(c.open),
                    str(c.high),
                    str(c.low),
                    str(c.close),
                    str(c.volume_base),
                    int(c.close_time.timestamp() * 1000),
                    "60000",
                ]
                for c in acquisition.candles
            ],
        )

    client = MexcClient(
        transport=httpx.MockTransport(handler),
        clock=fixture.clock.now,
        monotonic=fixture.clock.monotonic,
        wait=fixture.clock.advance,
    )
    fixture.market.acquire = MarketService(
        client, fixture.agent.broker.engine, clock=fixture.clock.now
    ).acquire
    try:
        assert fixture.agent.cycle()["status"] == "EXECUTED"
        assert len(client.metadata) == 2
    finally:
        client.close()
        fixture.boundary.close()


def test_simulated_mexc_has_three_total_attempts():
    import httpx

    from app.market.client import MexcClient
    from app.market.service import MarketService

    fixture = assembly()
    counts = []

    def handler(request):
        counts.append(request.url.path)
        return httpx.Response(503)

    client = MexcClient(
        transport=httpx.MockTransport(handler),
        clock=fixture.clock.now,
        monotonic=fixture.clock.monotonic,
        wait=fixture.clock.advance,
    )
    fixture.market.acquire = MarketService(client, fixture.agent.broker.engine).acquire
    try:
        assert fixture.agent.cycle()["reason"] == "MARKET_UNAVAILABLE"
        assert len(counts) == 3
        assert fixture.llm.calls == 0
    finally:
        client.close()
        fixture.boundary.close()
