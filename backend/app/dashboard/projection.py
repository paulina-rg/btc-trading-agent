"""One short SQLite snapshot; no network, model calls, writes or volatile snapshot."""

from datetime import UTC, datetime
from decimal import Decimal, localcontext
from math import isfinite
from uuid import UUID

from sqlalchemy import func, select

from app.dashboard.contracts import Dashboard, DecisionDetail, Observation
from app.db.agent import AgentControl, AgentEvidence
from app.db.financial import BrokerDaily, BrokerReceipt
from app.db.models import DecisionRow, PredictionRow, RunRow, SnapshotRow
from app.db.repositories import (
    EvidenceRepository,
    MarketRepository,
    RunRepository,
    contract,
)
from app.db.session import transaction
from app.llm.tools import NAMES
from app.risk.config import ARITHMETIC
from app.schemas.market import MarketSnapshot
from app.schemas.portfolio import EquitySnapshot
from app.schemas.prediction import Prediction


def latest(session, model, portfolio_id, *order, conditions=()):
    return session.scalar(
        select(model)
        .where(model.portfolio_id == portfolio_id, *conditions)
        .order_by(*(column.desc() for column in order))
        .limit(1)
    )


def selected(raw, fields):
    """Only known diagnostic scalars, never arbitrary nested payloads."""
    return {key: raw[key] for key in fields if key in raw}


def detail(session, row, portfolio_id):
    if row is None or row.portfolio_id != portfolio_id:
        return None
    decision = EvidenceRepository(session).get_decision(row.decision_id)
    prediction = (
        session.get(PredictionRow, row.prediction_id) if row.prediction_id else None
    )
    # Shared prediction rows are usable only through this exact decision's FK/date.
    if prediction and prediction.observed_candle_date != row.candle_date:
        prediction = None
    context = latest(
        session,
        AgentEvidence,
        portfolio_id,
        AgentEvidence.at,
        AgentEvidence.evidence_id,
        conditions=(
            AgentEvidence.run_id == row.run_id,
            AgentEvidence.code == "CONTEXT_PREPARED",
        ),
    )
    link = "decision.prediction_id" if prediction else None
    if prediction is None and row.prediction_id is None and context:
        raw_prediction = context.payload.get("prediction", {})
        try:
            candidate = session.get(
                PredictionRow, UUID(raw_prediction["prediction_id"])
            )
            if (
                candidate
                and candidate.observed_candle_date == row.candle_date
                and contract(candidate, Prediction).model_dump(mode="json")
                == raw_prediction
            ):
                prediction = candidate
                link = "CONTEXT_PREPARED.run_id"
        except (ValueError, KeyError, TypeError):
            pass  # Missing or invalid exact reference means unavailable.
    proposal = latest(
        session,
        AgentEvidence,
        portfolio_id,
        AgentEvidence.at,
        AgentEvidence.evidence_id,
        conditions=(
            AgentEvidence.run_id == row.run_id,
            AgentEvidence.code == "PROPOSAL_VALIDATED",
        ),
    )
    reference = None
    if (
        context
        and prediction
        and context.payload.get("prediction", {}).get("prediction_id")
        == str(prediction.prediction_id)
    ):
        raw = context.payload.get("reference", {})
        # Allowlist excludes context tokens, arbitrary tool output and thinking.
        reference = {
            key: raw[key]
            for key in (
                "date",
                "threshold",
                "forecast_condition",
                "sma_condition",
                "signal",
            )
            if key in raw
        }
    observed = proposal.payload.get("tools", {}) if proposal else {}
    provenance = proposal.payload.get("provenance") if proposal else None
    witness = latest(
        session,
        AgentEvidence,
        portfolio_id,
        AgentEvidence.at,
        AgentEvidence.evidence_id,
        conditions=(
            AgentEvidence.run_id == row.run_id,
            AgentEvidence.code == "LIVE_DECISION_READY",
        ),
    )
    seconds = None
    if witness and decision.llm_proposal and prediction:
        raw = witness.payload
        if raw.get("proposal") == decision.llm_proposal.model_dump(
            mode="json"
        ) and raw.get("context", {}).get("prediction") == contract(
            prediction, Prediction
        ).model_dump(mode="json"):
            candidate = raw.get("inference", {}).get("result", {}).get("total_seconds")
            if (
                type(candidate) in (int, float)
                and isfinite(candidate)
                and candidate >= 0
            ):
                seconds = candidate
    return DecisionDetail(
        decision=decision,
        prediction=contract(prediction, Prediction),
        prediction_link=link,
        reference=reference,
        tools_observed=[name for name in NAMES if name in observed],
        proposal_provenance=provenance
        if provenance in ("CONTROLLED_EXECUTOR", "OLLAMA_LOCAL_GROUNDED")
        else None,
        context_recorded_at=context.at if context else None,
        llm_seconds=seconds,
    )


def project(agent):
    broker, identity = agent.broker, agent.identity
    now = datetime.now(UTC)
    # These are recorded runtime flags, not a fresh dependency health check.
    dependencies = None
    if hasattr(agent, "preparation"):
        dependencies = dict(
            preparing=agent.preparation.locked(),
            ready=agent.ready,
            models_verified=agent.model_ready,
            market_ready_at=agent.market_ready_at,
            last_failure=None
            if agent.preparation_failure is None
            else selected(
                agent.preparation_failure, ("generation", "reason", "category")
            ),
        )
    with localcontext(ARITHMETIC), transaction(broker.engine) as session:
        account, portfolio = broker._load(session, identity)
        state = broker._state(session, account, identity)
        control = session.get(AgentControl, identity.portfolio_id)
        position = broker._position(session, identity)
        pid = identity.portfolio_id

        def count(model, *conditions):
            return session.scalar(
                select(func.count())
                .select_from(model)
                .where(model.portfolio_id == pid, *conditions)
            )

        movement = (
            BrokerReceipt.side.in_(("BUY", "SELL")),
            BrokerReceipt.result["status"].as_string() == "EXECUTED",
        )
        # SQLite TEXT decimals must never be summed as floating-point SQL numbers.
        realized = sum(
            session.scalars(
                select(BrokerReceipt.realized_pnl).where(
                    BrokerReceipt.portfolio_id == pid,
                    *movement,
                    BrokerReceipt.side == "SELL",
                )
            ),
            Decimal(0),
        )
        decision = latest(
            session, DecisionRow, pid, DecisionRow.decided_at, DecisionRow.decision_id
        )
        started = latest(session, RunRow, pid, RunRow.started_at, RunRow.run_id)
        completed = latest(
            session,
            RunRow,
            pid,
            RunRow.finished_at,
            RunRow.run_id,
            conditions=(RunRow.status == "COMPLETED",),
        )
        # Observe only a persisted context belonging to a run in this portfolio.
        context = session.scalar(
            select(AgentEvidence)
            .join(RunRow, RunRow.run_id == AgentEvidence.run_id)
            .where(
                AgentEvidence.portfolio_id == pid,
                RunRow.portfolio_id == pid,
                AgentEvidence.code == "CONTEXT_PREPARED",
            )
            .order_by(AgentEvidence.at.desc(), AgentEvidence.evidence_id.desc())
            .limit(1)
        )
        observation = None
        candles = []
        if context:
            raw = context.payload.get("market", {})
            from app.market.indicators import build_snapshot

            day = context.payload.get("reference", {}).get("date")
            if day:
                from datetime import date

                candles = MarketRepository(session).candles_through(
                    date.fromisoformat(day), limit=60
                )
                if len(candles) >= 21:
                    snapshot = build_snapshot(candles[-21:])
                    if all(
                        raw.get(key) == value
                        for key, value in snapshot.model_dump(
                            mode="json", exclude={"returns20"}
                        ).items()
                    ):
                        observation = Observation(
                            snapshot=snapshot,
                            observed_at=context.at,
                            recorded_at=context.at,
                            time_basis="context_recorded_at",
                            run_id=context.run_id,
                            evidence_id=context.evidence_id,
                            source=agent.snapshot_provenance,
                        )
        acquired = latest(
            session,
            AgentEvidence,
            pid,
            AgentEvidence.at,
            AgentEvidence.evidence_id,
            conditions=(AgentEvidence.code == "LIVE_DAILY_ACQUIRED",),
        )
        # LiveMarket persists this event only after MarketService validated the
        # window and its cutoff_selector accepted the clock. No memory is used.
        if acquired and (context is None or acquired.at > context.at):
            snapshot = MarketSnapshot.model_validate(acquired.payload["snapshot"])
            observation = Observation(
                snapshot=snapshot,
                observed_at=acquired.payload["acquired_at"],
                recorded_at=acquired.at,
                time_basis="acquired_at",
                run_id=acquired.run_id,
                evidence_id=acquired.evidence_id,
                source="MEXC_PUBLIC"
                if acquired.payload.get("transport") == "PUBLIC_TLS_HTTP"
                else "SYNTHETIC_FIXTURE",
            )
            candles = MarketRepository(session).candles_through(
                snapshot.candle_date, limit=60
            )
        equity = list(
            session.scalars(
                select(SnapshotRow)
                .where(SnapshotRow.portfolio_id == pid)
                .order_by(
                    SnapshotRow.valued_at.desc(),
                    SnapshotRow.recorded_at.desc(),
                    SnapshotRow.equity_snapshot_id.desc(),
                )
                .limit(100)
            )
        )
        daily = latest(session, BrokerDaily, pid, BrokerDaily.utc_day)
        value = (
            None
            if portfolio.valuation_price is None and portfolio.quantity_btc
            else portfolio.quantity_btc * (portfolio.valuation_price or Decimal(0))
        )
        return Dashboard(
            read_at=now,
            provenance=agent.provenance,
            identity=identity.model_dump(mode="json"),
            state=state,
            generation=control.generation,
            policy_hash=control.policy_hash,
            recovery_error=control.recovery_error,
            cooldown=control.cooldown,
            dependency_status=dependencies,
            dependency_status_at=now,
            portfolio=portfolio,
            position_id=position.position_id if position else None,
            protection=selected(
                position.protection,
                (
                    "quantity",
                    "entry_price",
                    "stop_price",
                    "target_price",
                    "risk_budget",
                    "estimated_loss",
                    "effective_at",
                ),
            )
            if position
            else None,
            blocked_reason=account.blocked_reason,
            position_value=None if value is None else str(value),
            exposure=str(value / portfolio.equity)
            if value is not None and portfolio.equity
            else None,
            unrealized_pnl=None
            if value is None
            else str(value - position.entry_total_cost if position else Decimal(0)),
            realized_pnl=str(realized),
            portfolio_return=str(portfolio.equity / portfolio.initial_capital - 1)
            if portfolio.equity is not None
            else None,
            daily=None
            if daily is None
            else {
                "utc_day": daily.utc_day,
                "evidence": selected(
                    daily.evidence,
                    (
                        "reference_equity",
                        "reference_at",
                        "observed_equity",
                        "observed_at",
                        "loss",
                        "loss_fraction",
                        "locked",
                        "activated_at",
                    ),
                ),
            },
            risk_policy=broker.policy.model_dump(mode="json"),
            operational_policy=broker.operational.model_dump(mode="json"),
            counts=dict(
                executions=count(BrokerReceipt, *movement),
                completed_cycles=count(RunRow, RunRow.status == "COMPLETED"),
                decisions=count(DecisionRow),
                equity=count(SnapshotRow),
                events=count(AgentEvidence),
            ),
            latest_started_run=RunRepository(session).get(started.run_id)
            if started
            else None,
            latest_completed_run=RunRepository(session).get(completed.run_id)
            if completed
            else None,
            latest_decision=detail(session, decision, pid),
            observation=observation,
            candles=candles,
            equity=[contract(row, EquitySnapshot) for row in reversed(equity)],
            equity_method="last_100_chronological",
        )
