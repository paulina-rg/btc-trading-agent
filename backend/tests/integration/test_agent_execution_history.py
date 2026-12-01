"""Authenticated history from actual controlled broker executions, not mock rows."""

from decimal import Context, Decimal, localcontext

import pytest
from agent_fixtures import assembly
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.agent.monitor import Monitor
from app.core.config import Settings
from app.core.security_config import SecuritySettings
from app.db.financial import BrokerReceipt
from app.db.models import OrderRow, RunRow
from app.db.session import transaction
from app.risk.config import ARITHMETIC

ADMIN = "Synthetic_Admin_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"
KEY = "Synthetic_Gateway_012_abcdefghijklmnopqrstuvwxyz"[:42] + "A"


@pytest.fixture(params=["OFFICIAL", "SENSITIVITY"])
def setup(request):
    from app.main import create_app

    fixture = assembly(scenario=request.param)
    app = create_app(
        Settings(),
        security=SecuritySettings(
            auth_enabled=True, admin_auth_secret=ADMIN, llm_gateway_api_key=KEY
        ),
        controlled_agent=fixture.agent,
    )
    try:
        with TestClient(app, base_url="http://localhost:8000") as client:
            response = client.post(
                "/api/v1/auth/login",
                json={"secret": ADMIN},
                headers={"origin": "http://localhost:8000"},
            )
            assert response.status_code == 200
            fixture.agent.controls.change("RUNNING")
            yield client, fixture, app
    finally:
        fixture.boundary.close()


def items(client, query=""):
    response = client.get("/api/v1/orders" + query)
    assert response.status_code == 200, response.text
    return response.json()["items"]


def assert_ledger_matches(client, fixture, expected):
    history = items(client)
    assert len(history) == expected
    assert len({item["execution_id"] for item in history}) == expected
    with transaction(fixture.agent.broker.engine) as session:
        rows = session.scalars(
            select(BrokerReceipt).where(BrokerReceipt.side.is_not(None))
        ).all()
        assert len(rows) == expected
        by_id = {str(row.request_id): row for row in rows}
        assert set(by_id) == {item["execution_id"] for item in history}
        with localcontext(ARITHMETIC):
            cash, quantity, pnl, commission = (
                Decimal(50000),
                Decimal(0),
                Decimal(0),
                Decimal(0),
            )
            for item in history:
                receipt = by_id[item["execution_id"]]
                assert item["cost_scenario"] == fixture.identity.scenario
                for field, column in (
                    ("quantity_btc", "quantity"),
                    ("execution_price", "price"),
                    ("gross_amount", "gross"),
                    ("commission", "commission"),
                    ("slippage_cost", "slippage"),
                ):
                    assert isinstance(item[field], str)
                    assert Decimal(item[field]) == getattr(receipt, column)
                assert isinstance(item["reference_price"], str)
                assert isinstance(item["net_cash_amount"], str)
                flow, qty = (
                    Decimal(item["net_cash_amount"]),
                    Decimal(item["quantity_btc"]),
                )
                if item["side"] == "BUY":
                    assert item["realized_pnl"] is None
                    assert item["cash_direction"] == "DEBIT"
                    cash -= flow
                    quantity += qty
                else:
                    assert isinstance(item["realized_pnl"], str)
                    assert Decimal(item["realized_pnl"]) == receipt.realized_pnl
                    cash += flow
                    quantity -= qty
                    pnl += Decimal(item["realized_pnl"])
                commission += Decimal(item["commission"])
        # Do not open another BEGIN IMMEDIATE while this read transaction is active.
    portfolio = fixture.agent.broker.inspect(fixture.identity)["portfolio"]
    assert Decimal(portfolio["cash"]) == cash
    assert Decimal(portfolio["quantity_btc"]) == quantity
    assert commission >= 0
    if quantity == 0:
        assert Decimal(portfolio["equity"]) == cash == Decimal(50000) + pnl
    assert fixture.agent.broker.reconcile(fixture.identity)["ok"]
    return history


def test_empty_and_single_buy(setup):
    client, fixture, _ = setup
    assert items(client) == []
    assert fixture.agent.cycle()["status"] == "EXECUTED"
    history = assert_ledger_matches(client, fixture, 1)
    assert history[0]["origin"] == "SIGNAL_ENTRY"
    assert history[0]["order_id"] is not None
    assert history[0]["position_id"] is not None


def test_history_reconciliation_uses_approved_decimal_context(setup):
    from app.agent.executions import execution_history

    client, fixture, _ = setup
    assert fixture.agent.cycle()["status"] == "EXECUTED"
    expected = items(client)
    with localcontext(Context(prec=4)):
        assert (
            execution_history(
                fixture.agent.broker, fixture.identity, limit=100, offset=0
            )
            == expected
        )


@pytest.mark.parametrize("exit_type", ["SELL", "STOP_LOSS", "TAKE_PROFIT"])
def test_buy_and_every_exit_in_unified_history(setup, exit_type):
    client, fixture, _ = setup
    assert fixture.agent.cycle()["status"] == "EXECUTED"
    if exit_type == "SELL":
        fixture.clock.advance(86400)
        fixture.llm.action = "SELL"
        result = fixture.agent.cycle()
    else:
        fixture.clock.advance(60)
        fixture.market.price = "57500" if exit_type == "STOP_LOSS" else "65000"
        result = Monitor(fixture.agent).tick()
    assert result["status"] == "EXECUTED", result
    history = assert_ledger_matches(client, fixture, 2)
    assert [item["side"] for item in history] == ["BUY", "SELL"]
    assert history[0]["position_id"] == history[1]["position_id"]
    assert history[1]["origin"] == ("SIGNAL_EXIT" if exit_type == "SELL" else exit_type)
    if exit_type != "SELL":
        assert history[1]["order_id"] is None
        assert fixture.llm.calls == fixture.forecast.calls == 1
        with transaction(fixture.agent.broker.engine) as session:
            assert len(session.scalars(select(OrderRow)).all()) == 1
            assert len(session.scalars(select(RunRow)).all()) == 1


@pytest.mark.parametrize(
    "case",
    ["HOLD_CASH", "HOLD_POSITION", "risk_reject", "valuation", "blocked_protection"],
)
def test_non_movements_are_excluded(setup, case):
    client, fixture, _ = setup
    expected = 0
    if case in ("HOLD_POSITION", "valuation", "blocked_protection"):
        assert fixture.agent.cycle()["status"] == "EXECUTED"
        expected = 1
    if case.startswith("HOLD"):
        fixture.llm.action = case
        if case == "HOLD_POSITION":
            fixture.clock.advance(86400)
        assert fixture.agent.cycle()["status"] == "NO_ORDER"
    elif case == "risk_reject":
        original = fixture.market.rules

        def minimum():
            value = original()
            return type(value).model_validate(
                value.model_dump() | {"min_notional": "60000"}
            )

        fixture.market.rules = minimum
        assert fixture.agent.cycle()["status"] == "REJECTED"
    elif case == "valuation":
        fixture.agent.controls.change("PAUSED")
        assert Monitor(fixture.agent).tick()["status"] == "VALUED"
    else:
        fixture.market.price = "50000"
        assert Monitor(fixture.agent).tick()["status"] == "REJECTED"
    assert_ledger_matches(client, fixture, expected)


def test_mixed_pagination_positions_idempotency_and_no_duplicate_orders(setup):
    client, fixture, _ = setup
    for day in range(3):
        if day:
            fixture.clock.advance(86400)
        fixture.market.price, fixture.llm.action = "60000", "BUY"
        assert fixture.agent.cycle()["status"] == "EXECUTED"
        assert fixture.agent.cycle()["status"] == "SKIPPED"
        if day == 0:
            from app.trading.contracts import SignalRequest

            with transaction(fixture.agent.broker.engine) as session:
                first = session.scalar(
                    select(BrokerReceipt).where(BrokerReceipt.side == "BUY")
                )
                request = SignalRequest.model_validate(first.request["input"])
            control = fixture.agent.controls.read()
            fixture.agent.broker.dispatch_controlled(
                request, control["generation"], control["signature"], duration=0.1
            )
            assert len(items(client)) == 1
        if day < 2:
            fixture.market.price = "65000"
            assert Monitor(fixture.agent).tick()["status"] == "EXECUTED"
    fixture.clock.advance(86400)
    fixture.llm.action = "SELL"
    assert fixture.agent.cycle()["status"] == "EXECUTED"
    all_items = assert_ledger_matches(client, fixture, 6)
    paged = [
        item
        for offset in range(0, 8, 2)
        for item in items(client, f"?limit=2&offset={offset}")
    ]
    assert paged == all_items == items(client)
    assert len({item["position_id"] for item in all_items}) == 3
    assert sum(item["order_id"] is not None for item in all_items) == 4
    assert items(client) == all_items


def test_history_survives_restart_and_is_authenticated(setup):
    client, fixture, app = setup
    assert fixture.agent.cycle()["status"] == "EXECUTED"
    fixture.market.price = "65000"
    assert Monitor(fixture.agent).tick()["status"] == "EXECUTED"
    original = items(client)
    fixture.agent.startup()
    assert fixture.agent.controls.read()["state"]["status"] == "STOPPED"
    assert items(client) == original
    schema = app.openapi()
    assert "FinancialExecution" in schema["components"]["schemas"]
    assert (
        "canonical broker receipt"
        in schema["paths"]["/api/v1/orders"]["get"]["description"]
    )
    client.cookies.clear()
    assert client.get("/api/v1/orders").status_code == 401
    assert client.get("/api/v1/orders", headers={"x-api-key": KEY}).status_code == 401


def test_foreign_portfolio_cannot_enter_history(setup):
    client, fixture, _ = setup
    from test_paper_broker import buy
    from test_paper_extended import replay

    from app.trading.boundary import _CONSTRUCTION
    from app.trading.service import PaperBroker

    # Another legitimate controlled ledger in the SAME database, created by the
    # approved broker using its historical-mode synthetic fixture. No HTTP input.
    other = PaperBroker(_CONSTRUCTION, fixture.boundary, fixture.agent.broker.engine)
    ctx = replay()
    other.initialize(ctx.identity, ctx.effective_at.replace(hour=0))
    other.set_status(ctx.identity, "RUNNING", ctx.effective_at)
    assert buy(other, ctx)[1]["status"] == "EXECUTED"
    assert fixture.agent.cycle()["status"] == "EXECUTED"
    with transaction(fixture.agent.broker.engine) as session:
        assert (
            len(
                session.scalars(
                    select(BrokerReceipt).where(BrokerReceipt.side.is_not(None))
                ).all()
            )
            == 2
        )
    assert len(items(client)) == 1
    assert all(
        item["portfolio_id"] == str(fixture.identity.portfolio_id)
        for item in items(client)
    )
    assert (
        client.get(
            f"/api/v1/orders?portfolio_id={ctx.identity.portfolio_id}"
        ).status_code
        == 422
    )
