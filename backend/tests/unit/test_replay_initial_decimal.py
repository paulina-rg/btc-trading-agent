"""Regression: flat initial balance with fractional-price Decimal scales."""

from decimal import Decimal, localcontext

import pytest

from app.replay import checkpoints
from app.replay.checkpoints import Store
from app.replay.config import SCENARIOS, STRATEGIES
from app.replay.data import HistoricalData, synthetic_candles
from app.replay.engine import initial, prepare_day
from app.risk.config import ARITHMETIC


@pytest.mark.parametrize("strategy", STRATEGIES)
@pytest.mark.parametrize("scenario", SCENARIOS)
@pytest.mark.parametrize("scale", ["0.01", "0.00000001"])
def test_initial_fractional_close(tmp_path, monkeypatch, strategy, scenario, scale):
    monkeypatch.setattr(checkpoints, "ROOT", tmp_path)
    store = Store.create()
    rows = synthetic_candles()
    rows = [
        row.model_copy(update={"close": row.close.quantize(Decimal(scale))})
        for row in rows
    ]
    view = HistoricalData(rows).decision(21)
    identity = store.identity(strategy, scenario)
    with localcontext(ARITHMETIC):
        state = prepare_day(initial(identity), view, 1)
        assert state["daily_reference"] == "50000"
        with store.connect(write=True) as con:
            store.append(con, identity["combination"], 1, "DAY_READY", state)
            assert store.latest(con)["state"]["daily_reference"] == "50000"


def test_held_position_reference_unchanged():
    view = HistoricalData(synthetic_candles()).decision(21)
    state = initial({})
    state.update(cash="38000.00", quantity="0.200000")
    with localcontext(ARITHMETIC):
        expected = (
            Decimal(state["cash"]) + Decimal(state["quantity"]) * view.snapshot.close
        )
        assert Decimal(prepare_day(state, view, 2)["daily_reference"]) == expected
