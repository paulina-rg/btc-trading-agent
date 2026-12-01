"""Exact accounting, independent of the ambient Decimal context."""

from decimal import Decimal, localcontext

from app.risk.config import ARITHMETIC


def movement(side, quantity, reference, scenario, policy):
    with localcontext(ARITHMETIC):
        fee = policy.official_fee if scenario == "OFFICIAL" else policy.sensitivity_fee
        execution = reference * (
            1 + policy.slippage if side == "BUY" else 1 - policy.slippage
        )
        gross = quantity * execution
        commission = gross * fee
        return dict(
            side=side,
            quantity=quantity,
            reference=reference,
            price=execution,
            gross=gross,
            commission=commission,
            slippage=quantity * abs(execution - reference),
            flow=gross + commission if side == "BUY" else gross - commission,
        )


def stringify(data):
    return {k: str(v) if isinstance(v, Decimal) else v for k, v in data.items()}
