"""Synthetic contract fixtures only: no market data or evaluation results."""

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

import pytest
from pydantic import ValidationError

from app.schemas.agent import AgentRun, AgentState
from app.schemas.decision import AgentDecision, LLMProposal, RiskValidation
from app.schemas.events import ErrorEvent
from app.schemas.market import MarketCandle, MarketSnapshot
from app.schemas.portfolio import EquitySnapshot, Portfolio
from app.schemas.prediction import Prediction, SeedPredictions
from app.schemas.trading import PaperOrder

ID = "00000000-0000-4000-8000-000000000007"
T = "2026-11-28T00:00:00Z"
D = "2026-11-27"
MODE = "LIVE_PAPER"
PROPOSAL = dict(action="BUY", symbol="BTCUSDT", candle_date=D, reason="Synthetic test")
RISK = dict(result="APPROVED", authorized_quantity="0.01", validated_at=T)
FIXTURES = {
    MarketCandle: dict(
        symbol="BTCUSDT",
        interval="1d",
        candle_date=D,
        open_time="2026-11-27T00:00:00Z",
        close_time=T,
        open="100",
        high="110",
        low="90",
        close="105",
        volume_base="2",
    ),
    MarketSnapshot: dict(
        symbol="BTCUSDT",
        candle_date=D,
        close="105",
        returns20=[0.01] * 20,
        sma20="100",
        sma20_distance=0.05,
        volatility20=0.01,
    ),
    SeedPredictions: dict(seed_101=0.01, seed_202=0.02, seed_303=0.03),
    Prediction: dict(
        prediction_id=ID,
        symbol="BTCUSDT",
        observed_candle_date=D,
        target_date="2026-11-28",
        predicted_return=-2.0,
        model_version="synthetic-test-only",
        generated_at=T,
        inference_ms=0,
    ),
    LLMProposal: PROPOSAL,
    RiskValidation: RISK,
    AgentDecision: dict(
        decision_id=ID,
        run_id=ID,
        portfolio_id=ID,
        candle_date=D,
        mode=MODE,
        action="BUY",
        risk=RISK,
        result="EXECUTED",
        order_id=ID,
        decided_at=T,
        recorded_at=T,
    ),
    PaperOrder: dict(
        order_id=ID,
        decision_id=ID,
        portfolio_id=ID,
        symbol="BTCUSDT",
        side="BUY",
        quantity_btc="0.01",
        execution_price="100",
        gross_amount="1",
        commission="0",
        executed_at=T,
        candle_date=D,
        mode=MODE,
    ),
    Portfolio: dict(
        portfolio_id=ID,
        mode=MODE,
        strategy="LSTM_REFERENCE",
        base_currency="BTC",
        quote_currency="USDT",
        initial_capital="50000",
        cash="50000",
        quantity_btc="0",
        equity="50000",
        updated_at=T,
    ),
    EquitySnapshot: dict(
        equity_snapshot_id=ID,
        portfolio_id=ID,
        mode=MODE,
        valued_at=T,
        cash="50000",
        quantity_btc="0",
        equity="50000",
        recorded_at=T,
    ),
    AgentRun: dict(
        run_id=ID,
        session_id=ID,
        portfolio_id=ID,
        symbol="BTCUSDT",
        mode=MODE,
        status="COMPLETED",
        candle_date=D,
        decision_id=ID,
        started_at=T,
        finished_at=T,
    ),
    AgentState: dict(status="STOPPED", mode=MODE, changed_at=T),
    ErrorEvent: dict(
        event_id=ID,
        code="MARKET_UNAVAILABLE",
        severity="ERROR",
        component="synthetic",
        message="Synthetic failure",
        timestamp=T,
        run_id=ID,
        retryable=True,
    ),
}


@pytest.mark.parametrize("model", FIXTURES)
def test_accept_schema_and_json_roundtrip(model):
    obj = model.model_validate_json(json.dumps(FIXTURES[model]))
    assert model.model_validate_json(obj.model_dump_json()) == obj
    assert model.model_validate(obj.model_dump()) == obj
    assert model.model_json_schema(mode="validation")
    assert model.model_json_schema(mode="serialization")


@pytest.mark.parametrize("model", FIXTURES)
def test_extra_fields_rejected(model):
    with pytest.raises(ValidationError):
        model.model_validate(dict(FIXTURES[model], untrusted_extra="forbidden"))


CASES = [
    (MarketCandle, "symbol", "ETHUSDT"),
    (MarketCandle, "interval", "1h"),
    (MarketCandle, "open", "0"),
    (MarketCandle, "close", "-1"),
    (MarketCandle, "high", "99"),
    (MarketCandle, "low", "106"),
    (MarketCandle, "volume_base", "-1"),
    (MarketCandle, "open", True),
    (MarketCandle, "open", 0.1),
    (MarketCandle, "open", "NaN"),
    (MarketCandle, "open", "Infinity"),
    (MarketCandle, "candle_date", "2026-11-26"),
    (MarketCandle, "close_time", "2026-11-29T00:00:00Z"),
    (MarketCandle, "open_time", "2026-11-27T01:00:00Z"),
    (MarketCandle, "open_time", "2026-11-27T00:00:00"),
    (MarketSnapshot, "returns20", [0.0] * 19),
    (MarketSnapshot, "returns20", [0.0] * 21),
    (MarketSnapshot, "returns20", [-1.0] * 20),
    (MarketSnapshot, "returns20", [True] * 20),
    (MarketSnapshot, "sma20", "0"),
    (MarketSnapshot, "volatility20", -0.1),
    (MarketSnapshot, "sma20_distance", float("nan")),
    (MarketSnapshot, "volatility20", float("inf")),
    (Prediction, "target_date", D),
    (Prediction, "predicted_return", float("nan")),
    (Prediction, "predicted_return", float("inf")),
    (Prediction, "predicted_return", True),
    (Prediction, "inference_ms", True),
    (Prediction, "inference_ms", -1),
    (Prediction, "model_version", ""),
    (SeedPredictions, "seed_101", float("inf")),
    (LLMProposal, "action", "WAIT"),
    (LLMProposal, "action", 1),
    (LLMProposal, "symbol", "btcusdt"),
    (LLMProposal, "candle_date", "2026-02-30"),
    (LLMProposal, "candle_date", "20261127"),
    (LLMProposal, "candle_date", 1795737600),
    (LLMProposal, "reason", " "),
    (LLMProposal, "reason", "x" * 1001),
    (LLMProposal, "reason", 7),
    (RiskValidation, "authorized_quantity", "-1"),
    (AgentDecision, "order_id", None),
    (AgentDecision, "result", "FAILED"),
    (AgentDecision, "risk", None),
    (AgentDecision, "recorded_at", "2026-11-27T00:00:00Z"),
    (PaperOrder, "quantity_btc", "0"),
    (PaperOrder, "execution_price", "-1"),
    (PaperOrder, "commission", "-1"),
    (PaperOrder, "slippage_cost", "-1"),
    (Portfolio, "cash", "-1"),
    (Portfolio, "quantity_btc", "-1"),
    (EquitySnapshot, "cash", "-1"),
    (AgentRun, "finished_at", None),
    (AgentRun, "status", "IN_PROGRESS"),
    (AgentRun, "finished_at", "2026-11-27T00:00:00Z"),
    (AgentRun, "mode", "REAL"),
    (AgentState, "status", "UNKNOWN"),
    (ErrorEvent, "severity", "DEBUG"),
    (ErrorEvent, "retryable", 1),
]


@pytest.mark.parametrize("model,field,value", CASES)
def test_invalid_contract(model, field, value):
    with pytest.raises(ValidationError):
        model.model_validate(dict(FIXTURES[model], **{field: value}))


@pytest.mark.parametrize("action", ["BUY", "SELL", "HOLD_POSITION", "HOLD_CASH"])
def test_llm_actions_real_json(action):
    obj = LLMProposal.model_validate_json(json.dumps(dict(PROPOSAL, action=action)))
    assert obj.candle_date == date(2026, 11, 27)


@pytest.mark.parametrize("field", list(PROPOSAL))
def test_llm_missing(field):
    payload = dict(PROPOSAL)
    del payload[field]
    with pytest.raises(ValidationError):
        LLMProposal.model_validate_json(json.dumps(payload))


@pytest.mark.parametrize(
    "field", ["quantity", "leverage", "price", "risk_approved", "order_id", "api_key"]
)
def test_llm_authority_fields(field):
    with pytest.raises(ValidationError):
        LLMProposal.model_validate_json(json.dumps(dict(PROPOSAL, **{field: "test"})))


def test_llm_malformed_json():
    with pytest.raises(ValidationError):
        LLMProposal.model_validate_json('{"action":')


@pytest.mark.parametrize("quantity", [None, "0", "1"])
def test_rejected_risk(quantity):
    payload = dict(result="REJECTED", validated_at=T, authorized_quantity=quantity)
    with pytest.raises(ValidationError):
        RiskValidation(**payload)
    payload["detail"] = "Synthetic rejection"
    if quantity is None:
        assert RiskValidation(**payload).result == "REJECTED"
    else:
        with pytest.raises(ValidationError):
            RiskValidation(**payload)


def test_optional_failure_and_benchmark():
    payload = dict(
        FIXTURES[AgentDecision], result="FAILED", order_id=None, action=None, risk=None
    )
    assert AgentDecision(**payload).llm_proposal is None
    payload.update(
        result="NO_ORDER",
        action="HOLD_CASH",
        risk=dict(result="NOT_APPLICABLE", validated_at=T),
    )
    assert AgentDecision(**payload).prediction_id is None
    payload = dict(FIXTURES[AgentRun], status="FAILED", candle_date=None)
    assert AgentRun(**payload).candle_date is None


def test_exact_decimal_and_unknown_valuation():
    exact = "12345.12345678901234567890123456789"
    obj = Portfolio(
        **dict(FIXTURES[Portfolio], cash=exact, quantity_btc="1", equity=None)
    )
    assert obj.cash == Decimal(exact)
    assert json.loads(obj.model_dump_json())["cash"] == exact
    assert obj.valuation_price is None and obj.equity is None
    with pytest.raises(ValidationError):
        Portfolio(**dict(FIXTURES[Portfolio], quantity_btc="1", equity="0"))


def test_utc_and_correlation():
    candle = MarketCandle(
        **dict(FIXTURES[MarketCandle], open_time="2026-11-26T18:00:00-06:00")
    )
    assert candle.open_time.hour == 0
    event = ErrorEvent(**FIXTURES[ErrorEvent])
    assert event.run_id == UUID(ID)


@pytest.mark.parametrize("model", FIXTURES)
def test_all_numeric_fields_reject_bool_and_nonfinite(model):
    # Exercise every supplied numeric field, not just one representative per model.
    obj = model.model_validate(FIXTURES[model])
    for field, value in obj:
        if isinstance(value, (Decimal, float, int)) and not isinstance(value, bool):
            for invalid in (True, float("nan"), float("inf")):
                with pytest.raises(ValidationError):
                    model.model_validate(dict(FIXTURES[model], **{field: invalid}))


@pytest.mark.parametrize("mode", ["LIVE_PAPER", "HISTORICAL_REPLAY"])
def test_modes(mode):
    payload = dict(FIXTURES[AgentRun], mode=mode)
    if mode == "HISTORICAL_REPLAY":
        payload["simulated_at"] = "2020-01-01T00:00:00Z"
    assert AgentRun(**payload).mode == mode


@pytest.mark.parametrize("status", ["STOPPED", "RUNNING", "PAUSED"])
def test_agent_states(status):
    assert (
        AgentState(
            **dict(FIXTURES[AgentState], status=status, session_id=ID, portfolio_id=ID)
        ).status
        == status
    )


def test_equity_missing_price_and_run_clock():
    with pytest.raises(ValidationError):
        EquitySnapshot(**dict(FIXTURES[EquitySnapshot], quantity_btc="1", equity="0"))
    with pytest.raises(ValidationError):
        AgentRun(**dict(FIXTURES[AgentRun], mode="HISTORICAL_REPLAY"))
    with pytest.raises(ValidationError):
        AgentRun(**dict(FIXTURES[AgentRun], simulated_at=T))
    with pytest.raises(ValidationError):
        AgentDecision(
            **dict(FIXTURES[AgentDecision], llm_proposal=dict(PROPOSAL, action="SELL"))
        )


@pytest.mark.parametrize(
    "risk", [None, RISK, dict(result="NOT_APPLICABLE", validated_at=T)]
)
def test_rejected_decision_requires_rejected_risk(risk):
    with pytest.raises(ValidationError):
        AgentDecision(
            **dict(FIXTURES[AgentDecision], result="REJECTED", order_id=None, risk=risk)
        )


def test_rejected_decision_valid():
    risk = dict(result="REJECTED", detail="Synthetic rejection", validated_at=T)
    assert (
        AgentDecision(
            **dict(FIXTURES[AgentDecision], result="REJECTED", order_id=None, risk=risk)
        ).result
        == "REJECTED"
    )


@pytest.mark.parametrize("field", ["candle_date", "decision_id"])
def test_completed_requires_context(field):
    with pytest.raises(ValidationError):
        AgentRun(**dict(FIXTURES[AgentRun], **{field: None}))


def test_completed_with_no_order_decision():
    decision = AgentDecision(
        **dict(
            FIXTURES[AgentDecision],
            result="NO_ORDER",
            order_id=None,
            action="HOLD_CASH",
            risk=dict(result="NOT_APPLICABLE", validated_at=T),
        )
    )
    cycle = AgentRun(**dict(FIXTURES[AgentRun], decision_id=decision.decision_id))
    assert cycle.decision_id == decision.decision_id and decision.order_id is None


@pytest.mark.parametrize("status", ["FAILED", "CANCELLED"])
def test_terminal_before_market(status):
    assert (
        AgentRun(
            **dict(
                FIXTURES[AgentRun], status=status, candle_date=None, decision_id=None
            )
        ).candle_date
        is None
    )
    assert (
        AgentDecision(
            **dict(
                FIXTURES[AgentDecision],
                result=status,
                order_id=None,
                action=None,
                risk=None,
            )
        ).order_id
        is None
    )
    with pytest.raises(ValidationError):
        AgentDecision(**dict(FIXTURES[AgentDecision], result=status))


@pytest.mark.parametrize("missing", ["session_id", "portfolio_id"])
def test_running_context_required(missing):
    payload = dict(
        FIXTURES[AgentState], status="RUNNING", session_id=ID, portfolio_id=ID
    )
    payload[missing] = None
    with pytest.raises(ValidationError):
        AgentState(**payload)


def test_stopped_retains_context():
    assert AgentState(
        **dict(FIXTURES[AgentState], session_id=ID, portfolio_id=ID)
    ).session_id == UUID(ID)


@pytest.mark.parametrize("code", ["", " ", "\t\n"])
def test_rejection_codes_not_blank(code):
    with pytest.raises(ValidationError):
        RiskValidation(
            result="REJECTED",
            rejection_codes=[code],
            detail="Otherwise valid",
            validated_at=T,
        )


def test_rejection_collection_independence():
    one = RiskValidation(**RISK)
    two = RiskValidation(**RISK)
    one.rejection_codes.append("synthetic")
    assert two.rejection_codes == []


@pytest.mark.parametrize(
    "value",
    [
        1795824000,
        1795824000.0,
        "1795824000",
        "1.5",
        True,
        "2026-11-28",
        date(2026, 11, 28),
        datetime(2026, 11, 28),
        "2026-11-28T00:00:00",
    ],
)
def test_instant_rejects_implicit_conversion(value):
    with pytest.raises(ValidationError):
        Prediction(**dict(FIXTURES[Prediction], generated_at=value))
    if not isinstance(value, (datetime, date)):
        with pytest.raises(ValidationError):
            Prediction.model_validate_json(
                json.dumps(dict(FIXTURES[Prediction], generated_at=value))
            )


@pytest.mark.parametrize(
    "value", ["2026-11-27T18:00:00-06:00", datetime(2026, 11, 28, tzinfo=UTC)]
)
def test_instant_explicit_utc(value):
    obj = Prediction(**dict(FIXTURES[Prediction], generated_at=value))
    assert obj.generated_at == datetime(2026, 11, 28, tzinfo=UTC)


def test_proposal_python_date_and_nested_reconstruction():
    proposal = LLMProposal(**dict(PROPOSAL, candle_date=date(2026, 11, 27)))
    assert LLMProposal.model_validate(proposal.model_dump()) == proposal
    assert LLMProposal.model_validate_json(proposal.model_dump_json()) == proposal
    decision = AgentDecision(**dict(FIXTURES[AgentDecision], llm_proposal=proposal))
    assert AgentDecision.model_validate(decision.model_dump()) == decision
    assert AgentDecision.model_validate_json(decision.model_dump_json()) == decision
    for value in (datetime(2026, 11, 27), "2026-11-27T00:00:00Z", True, None):
        with pytest.raises(ValidationError):
            LLMProposal(**dict(PROPOSAL, candle_date=value))


@pytest.mark.parametrize("model", [Portfolio, EquitySnapshot])
@pytest.mark.parametrize(
    "quantity,price,equity,valid",
    [
        ("0", None, None, False),
        ("0", None, "49999", False),
        ("0", None, "50000", True),
        ("1", None, None, True),
        ("1", None, "50001", False),
        ("1", "1", None, False),
        ("1", "1", "50001", True),
    ],
)
def test_equity_availability(model, quantity, price, equity, valid):
    payload = dict(
        FIXTURES[model], quantity_btc=quantity, valuation_price=price, equity=equity
    )
    if valid:
        assert model(**payload).equity == (Decimal(equity) if equity else None)
    else:
        with pytest.raises(ValidationError):
            model(**payload)


def test_equity_identifier_required():
    payload = dict(FIXTURES[EquitySnapshot])
    assert EquitySnapshot(**payload).equity_snapshot_id == UUID(ID)
    del payload["equity_snapshot_id"]
    with pytest.raises(ValidationError):
        EquitySnapshot(**payload)


@pytest.mark.parametrize(
    "model,effective", [(AgentDecision, "decided_at"), (EquitySnapshot, "valued_at")]
)
def test_separate_clocks(model, effective):
    # A synthetic replay effective instant may be after the real recording clock.
    payload = dict(FIXTURES[model], **{effective: "2030-01-01T00:00:00Z"})
    with pytest.raises(ValidationError):
        model(**payload)
    assert model(**dict(payload, mode="HISTORICAL_REPLAY")).recorded_at.year == 2026


@pytest.mark.parametrize("mode", ["LIVE_PAPER", "HISTORICAL_REPLAY"])
def test_processing_clock_order_in_both_modes(mode):
    payload = dict(FIXTURES[AgentRun], mode=mode, finished_at="2026-11-27T00:00:00Z")
    if mode == "HISTORICAL_REPLAY":
        payload["simulated_at"] = "2020-01-01T00:00:00Z"
    with pytest.raises(ValidationError):
        AgentRun(**payload)
