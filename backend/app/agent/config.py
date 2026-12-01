"""Approved operational values, separate from effective live authorization."""

import hashlib
import json
from typing import Literal

from pydantic import ConfigDict, model_validator

from app.db.session import ROOT
from app.risk.config import Frozen, unique_pairs


class AgentPolicy(Frozen):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    policy_id: Literal["agent-operational-v1"]
    timezone: Literal["UTC"]
    daily_time: Literal["00:05"]
    model_frequency: Literal["1d"]
    monitor_seconds: Literal[60]
    ticker_max_age_seconds: Literal[30]
    ticker_acquisition_seconds: Literal[10]
    rules_max_age_seconds: Literal[86400]
    paper_increment: Literal["0.000001"]
    market_attempts: Literal[3]
    daily_concurrency: Literal[1]
    restart_status: Literal["STOPPED"]
    paused_orders: Literal[False]
    stopped_observation: Literal[False]
    locked_orders: Literal[False]
    excess_exposure_orders: Literal[False]
    llm_fallback: Literal[False]
    scheduler: Literal["stdlib"]
    execution: Literal["PAPER_ONLY"]
    real_market_execution: Literal[False]
    real_llm_execution: Literal[False]
    autonomous_live_activation: Literal[False]

    @model_validator(mode="before")
    @classmethod
    def exact_types(cls, data):
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, float):
                    raise ValueError("Float configuration forbidden")
                numeric = {
                    "monitor_seconds",
                    "ticker_max_age_seconds",
                    "ticker_acquisition_seconds",
                    "rules_max_age_seconds",
                    "market_attempts",
                    "daily_concurrency",
                }
                booleans = {
                    "paused_orders",
                    "stopped_observation",
                    "locked_orders",
                    "excess_exposure_orders",
                    "llm_fallback",
                    "real_market_execution",
                    "real_llm_execution",
                    "autonomous_live_activation",
                }
                if key in booleans and type(value) is not bool:
                    raise ValueError("Boolean required")
                if key in numeric and type(value) is not int:
                    raise ValueError("Integer required")
        return data

    @property
    def fingerprint(self):
        raw = json.dumps(self.model_dump(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode()).hexdigest()


def load_config():
    raw = (ROOT / "config/agent.json").read_text(encoding="utf-8")
    return AgentPolicy.model_validate(json.loads(raw, object_pairs_hook=unique_pairs))
