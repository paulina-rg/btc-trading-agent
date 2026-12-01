"""Fixed versioned composition policy; configuration confers no execution right."""

import json
import shutil
from typing import Literal

from app.agent.config import load_config
from app.agent.errors import AgentError
from app.db.session import ROOT
from app.risk.config import Frozen, load_policy, unique_pairs


class Activation(Frozen):
    activation_id: Literal["live-paper-v1"]
    mode: Literal["LIVE_PAPER"]
    strategy: Literal["LLM_AGENT"]
    scenario: Literal["OFFICIAL"]
    risk_fingerprint: Literal[
        "e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66"
    ]
    agent_fingerprint: Literal[
        "04c7311d50fbf8361dc23371f3b804f688c36f520893bb1c924887ed52544789"
    ]
    llm_profile: Literal["qwen3-4b-2048-grounded-v1"]
    llm_tag: Literal["qwen3:4b-instruct-2507-q4_K_M"]
    llm_digest: Literal[
        "0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0"
    ]
    database: Literal["data/runtime/agent.sqlite3"]
    execution: Literal["PAPER_ONLY"]


def load_activation():
    data = json.loads(
        (ROOT / "config/agent-live-paper-v1.json").read_text(encoding="utf-8"),
        object_pairs_hook=unique_pairs,
    )
    result = Activation.model_validate(data)
    if (
        load_policy().fingerprint != result.risk_fingerprint
        or load_config().fingerprint != result.agent_fingerprint
    ):
        raise AgentError("ACTIVATION_POLICY_MISMATCH")
    return result


def storage_guard():
    try:
        available = shutil.disk_usage("C:/").free
    except OSError:
        raise AgentError("STORAGE_UNVERIFIABLE") from None
    if available < 4294967296:
        raise AgentError("STORAGE_BELOW_MINIMUM")
    return available
