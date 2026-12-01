"""One transaction records failure, provider restriction and eligible state change."""

from datetime import UTC, datetime
from decimal import localcontext

from app.agent.controls import event, provider_block
from app.agent.errors import AgentError
from app.db.agent import AgentControl
from app.db.financial import _BROKER_WRITE
from app.db.repositories import RunRepository
from app.db.session import transaction
from app.llm.errors import LLMError
from app.market.errors import Failure, MarketError
from app.risk.config import ARITHMETIC

CANCELLATIONS = {"CONTROL_INVALIDATED", "POSITION_CHANGED", "APPLICATION_CLOSED"}
FINANCIAL_BLOCKS = {"DAILY_LOCKED", "EXPOSURE_EXCEEDED"}


def classify(error, source):
    if isinstance(error, MarketError):
        if error.category in (Failure.BANNED, Failure.RATE_LIMIT):
            kind = "PROVIDER_RESTRICTION"
        elif error.category == Failure.STALE:
            kind = "STALE_DATA"
        elif error.category in (
            Failure.STRUCTURE,
            Failure.JSON,
            Failure.SYMBOL,
            Failure.TEMPORAL,
            Failure.INSUFFICIENT,
        ):
            kind = "INVALID_DATA"
        else:
            kind = "EXTERNAL_FAILURE"
        return error.event_code, kind, error.category.value
    if isinstance(error, LLMError):
        return str(error.event_code), "LLM_FAILURE", error.failure.value
    if isinstance(error, AgentError):
        kind = (
            "HUMAN_OR_CONTEXT_CANCELLATION"
            if error.code in CANCELLATIONS
            else "FINANCIAL_BLOCK"
            if error.code in FINANCIAL_BLOCKS
            else "FINANCIAL_INTEGRITY"
            if error.code == "RECONCILIATION_FAILED"
            else "PROVIDER_RESTRICTION"
            if error.code in {"MARKET_REVIEW_REQUIRED", "MARKET_COOLDOWN"}
            else "STALE_DATA"
            if "STALE" in error.code or "EXPIRED" in error.code
            else "INVALID_DATA"
        )
        return error.code, kind, None
    return (
        "MONITOR_DEPENDENCY_FAILURE"
        if source == "MONITOR"
        else "DEPENDENCY_OR_CONTRACT_FAILED",
        "EXTERNAL_FAILURE",
        None,
    )


def handle_failure(controls, error, generation, *, source, run_id=None):
    code, category, detail = classify(error, source)
    with localcontext(ARITHMETIC), transaction(controls.broker.engine) as session:
        session.info["broker_write"] = _BROKER_WRITE
        account, portfolio = controls.broker._load(session, controls.identity)
        current = controls.broker._state(session, account, controls.identity)
        control = session.get(AgentControl, controls.identity.portfolio_id)
        if control is None:
            raise AgentError("CONTROL_UNINITIALIZED")
        stale = generation is not None and control.generation != generation
        if isinstance(error, MarketError):
            # Genuine restrictions apply to the provider/context, across generations.
            controls._market_failure(control, error)
        provider_applies = (
            category == "PROVIDER_RESTRICTION"
            and provider_block(control.cooldown, controls.clock()) is not None
        )
        persistent_integrity = (
            category == "FINANCIAL_INTEGRITY"
            and not controls.broker._reconcile(session, controls.identity)["ok"]
        )
        if persistent_integrity:
            control.recovery_error = "RECONCILIATION_FAILED"
        cancelled = stale or code in CANCELLATIONS
        pause = (
            category != "FINANCIAL_BLOCK"
            and code not in CANCELLATIONS
            and (
                (not stale and generation is not None)
                or provider_applies
                or persistent_integrity
            )
        )
        observed_generation = control.generation
        if pause and current.status == "RUNNING":
            controls._transition(
                session,
                account,
                portfolio,
                control,
                "PAUSED",
                "PROVIDER_RESTRICTION"
                if provider_applies
                else "FINANCIAL_INTEGRITY_FAILURE"
                if persistent_integrity
                else "DEPENDENCY_FAILURE",
            )
        if run_id is not None:
            repo = RunRepository(session)
            run = repo.get(run_id)
            if run is not None and run.status == "IN_PROGRESS":
                repo.finish_attempt(
                    type(run).model_validate(
                        run.model_dump()
                        | dict(
                            status="CANCELLED" if cancelled else "FAILED",
                            finished_at=max(datetime.now(UTC), run.started_at),
                        )
                    )
                )
        result_status = (
            "CANCELLED"
            if cancelled
            else "SKIPPED"
            if code in FINANCIAL_BLOCKS
            else "REJECTED"
            if source == "MONITOR" and isinstance(error, AgentError)
            else "FAILED"
        )
        reason = "CONTROL_INVALIDATED" if stale else code
        payload = dict(
            source=source,
            category=category,
            cause=code,
            market_or_llm_category=detail,
            original_generation=generation,
            observed_generation=observed_generation,
            resulting_generation=control.generation,
            stale=stale,
            provider_applies=provider_applies,
            automatic_pause=pause and current.status == "RUNNING",
            result=result_status,
        )
        event(
            session,
            controls.identity,
            controls.clock(),
            code,
            observed_generation if generation is None else generation,
            payload,
            run_id,
        )
        return {"status": result_status, "reason": reason}
