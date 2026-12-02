"""Pinned methodology, with no real-dataset execution switch."""

import hashlib
import json
from pathlib import Path

from app.risk.config import unique_pairs

ROOT = Path(__file__).resolve().parents[3]
STRATEGIES = ("LSTM_REFERENCE", "LLM_AGENT", "BUY_AND_HOLD", "LINEAR_REFERENCE", "CASH")
SCENARIOS = ("OFFICIAL", "SENSITIVITY")
PROVENANCE = "SYNTHETIC_TEST"
PIN = "2fc57248cdad6478f8eae5f3f146341e0178a46fa6a6525432d980f078212b6e"


def canonical(value):
    def default(item):
        from app.replay.history import History

        if isinstance(item, History):
            return item.reference()
        raise TypeError("Unsupported experimental serialization")

    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False, default=default
    )


REVISION_PIN = "301577e9951e43c6be00f15cbac454f739cc174448481fc4f46f56ed9dde8cd4"


def load_revision():
    value = strict_json((ROOT / "config/evaluation-v1.1.json").read_text("utf-8"))
    if fingerprint(value) != REVISION_PIN or value["original_fingerprint"] != PIN:
        raise ValueError("Experimental revision identity mismatch")
    load_config()
    return value


def fingerprint(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def invalid_constant(value):
    raise ValueError("Non-finite JSON forbidden")


def strict_json(raw):
    return json.loads(
        raw, object_pairs_hook=unique_pairs, parse_constant=invalid_constant
    )


def load_config():
    value = strict_json((ROOT / "config/evaluation-v1.json").read_text("utf-8"))
    if fingerprint(value) != PIN:
        raise ValueError(
            "Experimental protocol differs from approved pinned composition"
        )
    from app.agent.config import load_config as agent_policy
    from app.agent.live.clock import policy as clock_policy
    from app.risk.config import load_policy

    actual = dict(
        risk=load_policy().fingerprint,
        agent=agent_policy().fingerprint,
        clock=clock_policy()["fingerprint"],
    )
    if actual != value["fingerprints"]:
        raise ValueError("Frozen policy identity changed")
    return value


def source_identity():
    """Bind code and versions without deserialization or inference."""
    import importlib.metadata
    import re

    protected = re.findall(
        r"^/([^\s]+) -text !eol$", (ROOT / ".gitattributes").read_text(), re.MULTILINE
    )
    paths = set(protected)
    for directory in ("backend/app/replay", "backend/app/risk", "backend/app/trading"):
        paths.update(
            p.relative_to(ROOT).as_posix() for p in (ROOT / directory).glob("*.py")
        )
    paths.update(
        (
            "backend/app/schemas/common.py",
            "config/risk.json",
            "config/agent.json",
            "config/agent-clock-v1.json",
            "config/agent-live-paper-v1.json",
            "config/evaluation-v1.json",
            "config/evaluation-v1.1.json",
            "artifacts/lstm-v1/manifest.json",
            "backend/tests/fixtures/lstm_parity_2026-11-18.json",
        )
    )
    config = load_config()
    for entry in config["models"]["LSTM_ENSEMBLE"]["files"]:
        name = "artifacts/lstm-v1/" + entry["name"]
        paths.add(name)
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError("Frozen original artifact mismatch")
    return dict(
        files={
            name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            for name in sorted(paths)
        },
        versions={
            name: importlib.metadata.version(name)
            for name in ("pydantic", "numpy", "scikit-learn", "torch", "SQLAlchemy")
        },
    )
