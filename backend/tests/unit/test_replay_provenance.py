"""017.C F01: controlled comparisons and exports, without real inference or TE."""

import json
from copy import deepcopy

import pytest

import app.replay.checkpoints as checkpoints
from app.replay.checkpoints import Store
from app.replay.engine import run
from app.replay.export import export
from app.replay.metrics import paired
from tests.unit.test_replay_authentic import composition as composition

PROVENANCES = ("SYNTHETIC_TEST", "AUTHENTIC_HISTORICAL_REPLAY")


def portfolios(provenance):
    left = dict(
        scenario="OFFICIAL",
        dates=["2035-01-22", "2035-01-23"],
        provenance=provenance,
        metrics={"observed_return": "0.086181200000000000000001"},
    )
    return left, left | {"metrics": {"observed_return": "0.074983800000000000000000"}}


@pytest.mark.parametrize("provenance", PROVENANCES)
def test_paired_preserves_provenance_and_exact_numbers(provenance):
    left, right = portfolios(provenance)
    before = deepcopy((left, right))
    assert paired(left, right) == {
        "provenance": provenance,
        "delta_return": "0.011197400000000000000001",
        "delta_return_percentage_points": "1.119740000000000000000100",
        "causal_claim": False,
        "statistical_significance": None,
    }
    assert (left, right) == before


@pytest.mark.parametrize("provenance", PROVENANCES)
@pytest.mark.parametrize("key", ("scenario", "dates", "provenance"))
def test_paired_rejects_incompatible_identity(provenance, key):
    left, right = portfolios(provenance)
    other = {
        "scenario": "SENSITIVITY",
        "dates": ["2035-01-22", "2035-01-24"],
        "provenance": next(p for p in PROVENANCES if p != provenance),
    }
    with pytest.raises(ValueError, match="Paired comparison identity mismatch"):
        paired(left, right | {key: other[key]})


def assert_export_provenance(directory, provenance):
    comparisons = json.loads((directory / "comparison.json").read_bytes())
    metrics = json.loads((directory / "metrics.json").read_bytes())
    assert set(comparisons) == {"OFFICIAL", "SENSITIVITY"}
    for scenario, comparison in comparisons.items():
        assert comparison["provenance"] == provenance
        assert comparison["causal_claim"] is False
        assert comparison["statistical_significance"] is None
        left, right = (
            metrics["combinations"][f"{strategy}:{scenario}"]
            for strategy in ("LLM_AGENT", "LSTM_REFERENCE")
        )
        for key, expected in paired(left, right).items():
            assert comparison[key] == expected


def test_synthetic_export_preserves_provenance(tmp_path, monkeypatch):
    monkeypatch.setattr(checkpoints, "ROOT", tmp_path)
    store = Store.create()
    run(store)
    directory = export(store)
    assert_export_provenance(directory, "SYNTHETIC_TEST")
    assert export(store) == directory


def test_controlled_authentic_export_preserves_provenance(composition):
    # Reuses 2035 candles, ControlledForecast and httpx.MockTransport only.
    store, adapter, _ = composition
    run(store, composition=adapter)
    directory = export(store)
    assert_export_provenance(directory, "AUTHENTIC_HISTORICAL_REPLAY")
    assert export(store) == directory
