"""Adversarial offline requests still traverse the original risk and accounting."""

from datetime import timedelta

import pytest
from sqlalchemy import delete, select

from app.db.agent import AgentEvidence
from app.db.session import transaction
from tests.live_fixtures import assembly


@pytest.mark.parametrize(
    "mutation",
    [
        "generation",
        "signature",
        "synthetic_scope",
        "synthetic_ticker",
        "old_ticker",
        "future_ticker",
        "wrong_price",
        "wrong_step",
        "synthetic_rules",
        "missing_decision",
        "tampered_decision",
        "tampered_rules",
        "tampered_ticker",
        "tampered_filter_only",
    ],
)
def test_unverified_or_manipulated_request_never_moves_funds(
    monkeypatch, tmp_path, mutation
):
    env = assembly(monkeypatch, tmp_path, action="BUY")
    agent = env.agent
    original = agent._dispatch_request

    def dispatch(request, generation, signature, *, duration=None):
        ctx = request.context
        quote, rules = ctx.quote, ctx.constraints
        if mutation == "generation":
            generation -= 1
        elif mutation == "signature":
            signature = "invalid"
        elif mutation == "synthetic_scope":
            ctx = ctx.model_copy(update={"evidence_scope": "SYNTHETIC_DIAGNOSTIC"})
        elif mutation == "synthetic_ticker":
            quote = quote.model_copy(update={"source": "SYNTHETIC"})
        elif mutation in ("old_ticker", "future_ticker"):
            quote = quote.model_copy(
                update={
                    "acquired_at": quote.acquired_at
                    + timedelta(seconds=-31 if mutation == "old_ticker" else 31)
                }
            )
        elif mutation == "wrong_price":
            quote = quote.model_copy(
                update={"reference_price": quote.reference_price + 1}
            )
        elif mutation == "wrong_step":
            rules = rules.model_copy(
                update={"quantity_step": rules.quantity_step * 1000}
            )
        elif mutation == "synthetic_rules":
            rules = rules.model_copy(update={"synthetic": True})
        else:
            code = {
                "missing_decision": "LIVE_DECISION_READY",
                "tampered_decision": "LIVE_DECISION_READY",
                "tampered_rules": "LIVE_RULES_VERIFIED",
                "tampered_ticker": "LIVE_TICKER_ACQUIRED",
                "tampered_filter_only": "LIVE_RULES_VERIFIED",
            }[mutation]
            with transaction(agent.broker.engine) as session:
                if mutation == "missing_decision":
                    session.execute(
                        delete(AgentEvidence).where(AgentEvidence.code == code)
                    )
                else:
                    row = session.scalars(
                        select(AgentEvidence)
                        .where(AgentEvidence.code == code)
                        .order_by(AgentEvidence.at.desc())
                    ).first()
                    if mutation == "tampered_filter_only":
                        row.payload = row.payload | {
                            "fields": row.payload["fields"] | {"filters": []}
                        }
                    else:
                        row.payload = {
                            "runtime_id": str(agent.boundary.runtime_id),
                            "forged": True,
                        }
        ctx = ctx.model_copy(update={"quote": quote, "constraints": rules})
        request = request.model_copy(update={"context": ctx})
        return original(request, generation, signature, duration=duration)

    agent._dispatch_request = dispatch
    try:
        agent.preflight()
        agent.controls.change("RUNNING")
        result = agent.cycle()
        assert result["status"] in ("FAILED", "CANCELLED", "REJECTED"), result
        portfolio = agent.broker.inspect(agent.identity)
        assert portfolio["portfolio"]["cash"] == "50000"
        assert portfolio["portfolio"]["quantity_btc"] == "0"
        assert portfolio["reconciliation"]["ok"]
    finally:
        agent.close()


@pytest.mark.parametrize("restart", [False, True])
def test_stop_during_inference_invalidates_proposal_without_pausing_new_generation(
    monkeypatch, tmp_path, restart
):
    env = assembly(monkeypatch, tmp_path, action="BUY")
    agent = env.agent
    try:
        identity = agent.preflight()["llm_ps"]
        agent.controls.change("RUNNING")

        def stop():
            agent.controls.change("STOPPED")
            if restart:
                # STOP invalidates the previous preparation generation.
                # This case isolates stale-generation handling with an
                # independently available model verifier. The ordinary API
                # suite separately checks a busy shared model client.
                agent.dependencies.llm.verify_identity = lambda: identity
                agent.start()

        env.before_proposal[0] = stop
        result = agent.cycle()
        assert result["status"] == "CANCELLED", result
        assert agent.controls.read()["state"]["status"] == (
            "RUNNING" if restart else "STOPPED"
        )
        assert agent.broker.inspect(agent.identity)["portfolio"]["quantity_btc"] == "0"
    finally:
        agent.close()
