"""Única frontera de confirmación de evidencia financiera ya construida."""

from sqlalchemy import select

from app.db.models import (
    CandleRow,
    DecisionRow,
    OrderRow,
    PortfolioRow,
    PredictionRow,
    RunRow,
)
from app.db.repositories import (
    ContextConflict,
    ContextRepository,
    EvidenceRepository,
    required,
    values,
)
from app.db.session import transaction
from app.schemas.agent import AgentRun
from app.schemas.common import Action, DecisionResult, RunStatus
from app.schemas.decision import AgentDecision
from app.schemas.portfolio import EquitySnapshot, Portfolio
from app.schemas.trading import PaperOrder


def finalize_in_session(
    session, run, decision=None, order=None, portfolio=None, snapshot=None
):
    """Participa en la transacción del llamante; no confirma por su cuenta."""
    with session.begin_nested():
        _write_terminal(session, run, decision, order, portfolio, snapshot)


def _write_terminal(session, run, decision, order, portfolio, snapshot):
    from app.db.financial import require_broker_write

    require_broker_write(session, run.portfolio_id)
    run = AgentRun.model_validate(run.model_dump())
    decision = (
        None
        if decision is None
        else AgentDecision.model_validate(decision.model_dump())
    )
    order = None if order is None else PaperOrder.model_validate(order.model_dump())
    portfolio = (
        None if portfolio is None else Portfolio.model_validate(portfolio.model_dump())
    )
    snapshot = (
        None
        if snapshot is None
        else EquitySnapshot.model_validate(snapshot.model_dump())
    )
    current = required(session, RunRow, run.run_id)
    if current.status != RunStatus.IN_PROGRESS or run.status == RunStatus.IN_PROGRESS:
        raise ContextConflict("Run is not available for completion")
    allowed = {
        RunStatus.COMPLETED: {
            DecisionResult.EXECUTED,
            DecisionResult.NO_ORDER,
            DecisionResult.REJECTED,
        },
        RunStatus.FAILED: {DecisionResult.FAILED},
        RunStatus.CANCELLED: {DecisionResult.CANCELLED},
    }
    if decision is None:
        if run.status == RunStatus.COMPLETED or run.decision_id is not None:
            raise ContextConflict("Terminal decision reference requires its record")
        if order is not None:
            raise ContextConflict("An order requires an executed decision")
    elif decision.result not in allowed[run.status]:
        raise ContextConflict("Run status and decision result mismatch")
    if session.scalar(select(DecisionRow).where(DecisionRow.run_id == run.run_id)):
        raise ContextConflict("Active run already has a final decision")
    for name in (
        "session_id",
        "portfolio_id",
        "symbol",
        "mode",
        "started_at",
        "simulated_at",
    ):
        if getattr(current, name) != getattr(run, name):
            raise ContextConflict("Run context mismatch")
    if current.candle_date is not None and current.candle_date != run.candle_date:
        raise ContextConflict("Reserved candle mismatch")
    if run.status == RunStatus.COMPLETED:
        required(session, CandleRow, (run.symbol, "1d", run.candle_date))
    if decision is not None and (
        decision.run_id,
        decision.portfolio_id,
        decision.mode,
        decision.candle_date,
        decision.decision_id,
    ) != (run.run_id, run.portfolio_id, run.mode, run.candle_date, run.decision_id):
        raise ContextConflict("Decision context mismatch")
    if decision is not None and decision.prediction_id is not None:
        prediction = required(session, PredictionRow, decision.prediction_id)
        if (prediction.symbol, prediction.observed_candle_date) != (
            run.symbol,
            run.candle_date,
        ):
            raise ContextConflict("Prediction candle mismatch")
    executed = decision is not None and decision.result == DecisionResult.EXECUTED
    if executed != (order is not None):
        raise ContextConflict("Execution requires exactly one coherent order")
    if executed and portfolio is None:
        raise ContextConflict("Execution requires an updated portfolio")
    if order is not None:
        if (
            order.order_id,
            order.decision_id,
            order.portfolio_id,
            order.mode,
            order.candle_date,
            order.symbol,
            order.side.value,
            order.quantity_btc,
        ) != (
            decision.order_id,
            decision.decision_id,
            run.portfolio_id,
            run.mode,
            run.candle_date,
            run.symbol,
            decision.action.value,
            decision.risk.authorized_quantity,
        ):
            raise ContextConflict("Order context or authorized quantity mismatch")
    for item in (portfolio, snapshot):
        if item is not None and (item.portfolio_id, item.mode) != (
            run.portfolio_id,
            run.mode,
        ):
            raise ContextConflict("Portfolio or snapshot context mismatch")
    previous = required(session, PortfolioRow, run.portfolio_id)
    if portfolio is not None:
        if executed:
            if (
                decision.action == Action.BUY
                and portfolio.quantity_btc <= previous.quantity_btc
            ) or (
                decision.action == Action.SELL
                and portfolio.quantity_btc >= previous.quantity_btc
            ):
                raise ContextConflict("Position change contradicts executed side")
        elif any(
            getattr(portfolio, field) != getattr(previous, field)
            for field in ("cash", "quantity_btc", "average_entry_price")
        ):
            raise ContextConflict("Position or cash changed without execution")
    effective = previous if portfolio is None else portfolio
    if snapshot is not None:
        fields = ["cash", "quantity_btc"]
        if snapshot.valued_at == effective.updated_at:
            fields += ["valuation_price", "equity"]
        if any(
            getattr(snapshot, field) != getattr(effective, field) for field in fields
        ):
            raise ContextConflict("Final snapshot differs from effective portfolio")
    if decision is not None:
        session.add(DecisionRow(**values(decision, ("order_id",))))
        session.flush()
    if order is not None:
        session.add(OrderRow(**values(order)))
        session.flush()
    if portfolio is not None:
        ContextRepository(session).save_portfolio(portfolio, run.session_id)
    if snapshot is not None:
        EvidenceRepository(session).save_snapshot(snapshot)
    for key, value in values(run, ("decision_id",)).items():
        setattr(current, key, value)
    session.flush()


def finalize(engine, run, decision=None, order=None, portfolio=None, snapshot=None):
    with transaction(engine) as session:
        finalize_in_session(session, run, decision, order, portfolio, snapshot)
