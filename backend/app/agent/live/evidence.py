"""Persisted decision witnesses and runtime-owned acquisition receipts."""

import json
from contextvars import ContextVar
from uuid import uuid4

from sqlalchemy import select

from app.agent.errors import AgentError
from app.agent.live.market import acquire_ticker, paper_constraints
from app.db.agent import AgentControl, AgentEvidence
from app.db.repositories import RunRepository
from app.db.session import transaction
from app.llm.tools import NAMES
from app.risk.config import load_policy
from app.trading.contracts import SignalRequest

_IDS = ContextVar("live_verified_evidence_ids", default=())


def detached(value):
    return json.loads(json.dumps(value))


class EvidenceStore:
    def __init__(self, boundary, client, clock):
        self.boundary, self.client, self.clock = boundary, client, clock
        self._quotes = {}
        self._rules = None
        self._decisions = {}

    def transport_label(self):
        return (
            "SIMULATED_HTTP"
            if type(self.client._http._transport).__name__ == "MockTransport"
            else "PUBLIC_TLS_HTTP"
        )

    def quote(self):
        record = acquire_ticker(self.client, context=str(self.boundary.runtime_id))
        payload = record.audit() | {"transport": self.transport_label()}
        evidence_id = self._persist("LIVE_TICKER_ACQUIRED", payload)
        self._quotes[record.quote.freshness_evidence] = (
            record,
            detached(payload),
            evidence_id,
        )
        return record.quote

    def rules(self):
        if self._rules is not None:
            rules, _, _ = self._rules
            if 0 <= (self.clock() - rules.acquired_at).total_seconds() <= 86400:
                return rules
        raw = self.client.symbol_rules()
        raw.receipt.verify("/api/v3/exchangeInfo", {"symbol": "BTCUSDT"})
        if raw.acquired_at != raw.receipt.attempts[-1].observed_at:
            raise AgentError("MARKET_RULES_TIMING_UNVERIFIED")
        self._persist(
            "LIVE_RULES_ACQUIRED",
            {
                "fields": json.loads(json.dumps(raw.fields, default=str)),
                "acquired_at": raw.acquired_at.isoformat(),
                "source": raw.source,
                "receipt": raw.receipt.audit(),
                "transport": self.transport_label(),
            },
        )
        rules = paper_constraints(raw)
        payload = {
            "fields": json.loads(json.dumps(raw.fields, default=str)),
            "acquired_at": raw.acquired_at.isoformat(),
            "constraints": rules.model_dump(mode="json"),
            "quantity_step_origin": "PAPER_CONVENTION_NOT_OFFICIAL_STEP_SIZE",
            "unverified": [
                "official quantity lattice beyond explicit received filters"
            ],
            "transport": self.transport_label(),
            "price_filter_compatibility": {
                "source": "https://www.mexc.com/api-docs/spot-v3/market-data-endpoints/exchange-information",
                "frozen_slippage": str(load_policy().slippage),
                "check": (
                    "Paper slippage <= each observed PERCENT_PRICE_BY_SIDE ratio; "
                    "fixed acquired quote as lastPrice reference"
                ),
                "scope": "PAPER_CONVENTION_ONLY_NOT_A_REAL_ORDER_COMPLIANCE_GUARANTEE",
            },
        }
        evidence_id = self._persist("LIVE_RULES_VERIFIED", payload)
        self._rules = (rules, detached(payload), evidence_id)
        return rules

    def _persist(self, code, payload, *, run_id=None, generation=0):
        evidence_id = uuid4()
        with transaction(self.boundary.engine) as session:
            session.add(
                AgentEvidence(
                    evidence_id=evidence_id,
                    portfolio_id=self.boundary.identity.portfolio_id,
                    run_id=run_id,
                    at=self.clock(),
                    code=code,
                    generation=generation,
                    payload=detached(payload)
                    | {"runtime_id": str(self.boundary.runtime_id)},
                )
            )
        return evidence_id

    def decision(self, run_id, generation, result, snapshot, prediction, portfolio):
        if set(result.obtained) != set(NAMES):
            raise AgentError("LLM_TOOL_EVIDENCE_MISSING")
        payload = {
            "context": {
                "snapshot": snapshot.model_dump(mode="json"),
                "prediction": prediction.model_dump(mode="json"),
                "portfolio": portfolio.model_dump(mode="json"),
            },
            "proposal": result.proposal.model_dump(mode="json"),
            "obtained": detached(result.obtained),
            "inference": detached(result.evidence),
        }
        evidence_id = self._persist(
            "LIVE_DECISION_READY", payload, run_id=run_id, generation=generation
        )
        self._decisions[run_id] = detached(payload) | {
            "runtime_id": str(self.boundary.runtime_id)
        }
        return evidence_id

    def verify_quote(self, quote, now):
        item = self._quotes.get(quote.freshness_evidence)
        if item is None:
            raise AgentError("TICKER_EVIDENCE_MISSING")
        record, payload, _ = item
        if quote != record.quote or payload != record.audit() | {
            "transport": self.transport_label()
        }:
            raise AgentError("TICKER_EVIDENCE_MISMATCH")
        record.verify(now)
        return item

    def verify_request(self, session, request):
        signal = isinstance(request, SignalRequest)
        ctx = request.context if signal else None
        quote = ctx.quote if signal else request.quote
        rules = ctx.constraints if signal else request.constraints
        if self._rules is None or rules != self._rules[0]:
            raise AgentError("RULES_EVIDENCE_MISSING")
        ids = [self._rules[2]]
        if quote is not None:
            ids.append(self.verify_quote(quote, self.clock())[2])
        if signal:
            run = RunRepository(session).get(request.run_id)
            if run is None or run.status != "IN_PROGRESS":
                raise AgentError("CYCLE_EVIDENCE_UNAVAILABLE")
            rows = list(
                session.scalars(
                    select(AgentEvidence).where(
                        AgentEvidence.run_id == request.run_id,
                        AgentEvidence.code == "LIVE_DECISION_READY",
                    )
                )
            )
            if len(rows) != 1:
                raise AgentError("DECISION_EVIDENCE_MISSING")
            row = rows[0]
            data = row.payload
            control = session.get(AgentControl, self.boundary.identity.portfolio_id)
            if (
                control is None
                or row.generation != control.generation
                or data != self._decisions.get(request.run_id)
                or data.get("runtime_id") != str(self.boundary.runtime_id)
                or row.portfolio_id != self.boundary.identity.portfolio_id
                or data.get("proposal") != ctx.proposal.model_dump(mode="json")
                or data.get("context", {}).get("snapshot")
                != ctx.snapshot.model_dump(mode="json")
                or data.get("context", {}).get("prediction")
                != ctx.prediction.model_dump(mode="json")
                or ctx.identity != self.boundary.identity
                or row.at > ctx.decision_at
            ):
                raise AgentError("DECISION_EVIDENCE_MISMATCH")
            ids.append(row.evidence_id)
        for evidence_id in ids:
            row = session.get(AgentEvidence, evidence_id)
            if row is None or row.payload.get("runtime_id") != str(
                self.boundary.runtime_id
            ):
                raise AgentError("PERSISTED_EVIDENCE_MISSING")
            if row.code == "LIVE_RULES_VERIFIED" and row.payload != self._rules[1] | {
                "runtime_id": str(self.boundary.runtime_id)
            }:
                raise AgentError("RULES_EVIDENCE_MISMATCH")
            if row.code == "LIVE_TICKER_ACQUIRED":
                _, payload, _ = self.verify_quote(quote, self.clock())
                if row.payload != payload | {
                    "runtime_id": str(self.boundary.runtime_id)
                }:
                    raise AgentError("TICKER_EVIDENCE_MISMATCH")
        _IDS.set(tuple(ids))
        return tuple(ids)

    def current_ids(self):
        return _IDS.get()
