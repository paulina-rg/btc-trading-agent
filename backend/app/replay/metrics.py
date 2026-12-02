"""Explicit coverage and undefined metrics; exact financial arithmetic."""

from decimal import Decimal, localcontext

from app.risk.config import ARITHMETIC, bounded_result

D = Decimal


def predictive(rows, expected_dates, model, provenance):
    if not expected_dates or expected_dates != sorted(set(expected_dates)):
        raise ValueError("Ordered unique expected dates required")
    dates = [r[0] for r in rows]
    if dates != sorted(set(dates)) or not set(dates) <= set(expected_dates):
        raise ValueError("Invalid prediction coverage")
    if provenance not in ("SYNTHETIC_TEST", "AUTHENTIC_HISTORICAL_REPLAY"):
        raise ValueError("Explicit experimental provenance required")
    with localcontext(ARITHMETIC):
        values = [(bounded_result(a), bounded_result(p)) for _, a, p in rows]
        complete = dates == expected_dates
        mae = rmse = accuracy = None
        if complete:
            n = D(len(values))
            mae = sum((abs(a - p) for a, p in values), D(0)) / n
            rmse = (sum(((a - p) ** 2 for a, p in values), D(0)) / n).sqrt()
            accuracy = (
                sum(D((a > 0) - (a < 0) == (p > 0) - (p < 0)) for a, p in values) / n
            )
        return dict(
            model=model,
            provenance=provenance,
            units="decimal_return",
            expected=len(expected_dates),
            evaluated=len(rows),
            complete=complete,
            missing=sorted(set(expected_dates) - set(dates)),
            mae=None if mae is None else str(mae),
            rmse=None if rmse is None else str(rmse),
            directional_accuracy=None if accuracy is None else str(accuracy),
        )


def financial(equities, closed_pnls, cash, quantity, last_close, fee, slippage):
    with localcontext(ARITHMETIC):
        curve = [bounded_result(v) for v in equities]
        pnls = [bounded_result(v) for v in closed_pnls]
        cash, quantity, last_close, fee, slippage = map(
            bounded_result, (cash, quantity, last_close, fee, slippage)
        )
        if not curve or curve[0] != 50000 or any(v <= 0 for v in curve):
            raise ValueError("Positive equity curve including initial 50000 required")
        if (
            cash < 0
            or quantity < 0
            or last_close <= 0
            or not 0 <= fee < 1
            or not 0 <= slippage < 1
        ):
            raise ValueError("Invalid final valuation")
        if curve[-1] != cash + quantity * last_close:
            raise ValueError("Final ledger equity mismatch")
        peak, drawdown = curve[0], D(0)
        for value in curve:
            peak = max(peak, value)
            drawdown = max(drawdown, 1 - value / peak)
        liquidation = cash + quantity * last_close * (1 - slippage) * (1 - fee)
        wins, losses, zero = (
            sum(1 for v in pnls if f(v))
            for f in (lambda v: v > 0, lambda v: v < 0, lambda v: v == 0)
        )
        return {
            "initial_equity": "50000",
            "observed_equity": str(curve[-1]),
            "theoretical_liquidation_equity": str(liquidation),
            "observed_return": str(curve[-1] / curve[0] - 1),
            "theoretical_liquidation_return": str(liquidation / curve[0] - 1),
            "total_pnl": str(curve[-1] - curve[0]),
            "realized_pnl": str(sum(pnls, D(0))),
            "maximum_drawdown": str(drawdown),
            "closed_positions": len(pnls),
            "winning": wins,
            "losing": losses,
            "breakeven": zero,
            "win_rate": str(D(wins) / len(pnls)) if pnls else None,
        }


def paired(left, right):
    keys = ("scenario", "dates", "provenance")
    if any(left[k] != right[k] for k in keys):
        raise ValueError("Paired comparison identity mismatch")
    with localcontext(ARITHMETIC):
        delta = D(left["metrics"]["observed_return"]) - D(
            right["metrics"]["observed_return"]
        )
        return {
            "provenance": left["provenance"],
            "delta_return": str(delta),
            "delta_return_percentage_points": str(delta * 100),
            "causal_claim": False,
            "statistical_significance": None,
        }
