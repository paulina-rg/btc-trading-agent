"""Explicit daily references and monotonic same-day lock transitions."""

from datetime import time
from decimal import localcontext

from app.risk.config import ARITHMETIC, NonNegative, RiskPolicy
from app.risk.types import DailyRiskState, Identity
from app.schemas.common import Instant


def validate_daily(state: DailyRiskState, policy: RiskPolicy):
    policy = RiskPolicy.model_validate(policy.model_dump())
    state = DailyRiskState.model_validate(state.model_dump())
    with localcontext(ARITHMETIC):
        loss = max(0, state.reference_equity - state.observed_equity)
        fraction = loss / state.reference_equity
        if (
            state.identity.policy_hash != policy.fingerprint
            or state.reference_at.date() != state.utc_day
            or state.reference_at.time() != time()
            or state.observed_at.date() != state.utc_day
            or state.observed_at < state.reference_at
            or state.loss != loss
            or state.loss_fraction != fraction
            or (fraction >= policy.daily_loss_limit and not state.locked)
            or state.locked != (state.activated_at is not None)
            or (
                state.activated_at is not None
                and not state.reference_at <= state.activated_at <= state.observed_at
            )
        ):
            raise ValueError("Invalid daily risk evidence")
    return state


def start_day(
    identity: Identity,
    reference_equity,
    reference_at,
    evidence: str,
    policy: RiskPolicy,
) -> DailyRiskState:
    """Caller supplies a verified midnight reference; never uses system time."""
    from pydantic import TypeAdapter

    reference_at = TypeAdapter(Instant).validate_python(reference_at)
    state = DailyRiskState(
        identity=identity,
        utc_day=reference_at.date(),
        reference_equity=reference_equity,
        reference_at=reference_at,
        reference_evidence=evidence,
        observed_equity=reference_equity,
        observed_at=reference_at,
        loss="0",
        loss_fraction="0",
        locked=False,
    )
    return validate_daily(state, policy)


def observe_day(state: DailyRiskState, equity, at, policy: RiskPolicy):
    from pydantic import TypeAdapter

    equity = TypeAdapter(NonNegative).validate_python(equity)
    at = TypeAdapter(Instant).validate_python(at)
    state = validate_daily(state, policy)
    if at.date() != state.utc_day or at < state.observed_at:
        raise ValueError(
            "New day requires new verified reference; clock cannot reverse"
        )
    with localcontext(ARITHMETIC):
        loss = max(0, state.reference_equity - equity)
        fraction = loss / state.reference_equity
        locked = state.locked or fraction >= policy.daily_loss_limit
        return validate_daily(
            DailyRiskState(
                **{
                    **state.model_dump(),
                    "observed_equity": equity,
                    "observed_at": at,
                    "loss": loss,
                    "loss_fraction": fraction,
                    "locked": locked,
                    "activated_at": state.activated_at or (at if locked else None),
                }
            ),
            policy,
        )
