import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from app.llm.errors import Failure, LLMError

ROOT = Path(__file__).resolve().parents[3]
IDENTITY = ROOT / "config/llm.json"
QWEN3_IDENTITY = ROOT / "config/llm-qwen3-4b-diagnostic.json"
QWEN3_REDUCED_IDENTITY = ROOT / "config/llm-qwen3-4b-2048-diagnostic.json"
QWEN3_V5_IDENTITY = ROOT / "config/llm-qwen3-4b-2048-v5-diagnostic.json"
QWEN3_GROUNDED_IDENTITY = ROOT / "config/llm-qwen3-4b-2048-grounded-v1.json"
QWEN3_TAG = "qwen3:4b-instruct-2507-q4_K_M"
QWEN3_DIGEST = "0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0"
PREVIOUS_TAG = "qwen2.5:3b-instruct-q4_K_M"
MODEL_FAMILIES = MappingProxyType({PREVIOUS_TAG: "qwen2", QWEN3_TAG: "qwen3"})
SERVER_VERSION = "0.40.19"


@dataclass(frozen=True)
class LLMConfig:
    model: str
    digest: str
    ollama_version: str
    base_url: str = "http://127.0.0.1:11434"
    connect_seconds: float = 5
    read_seconds: float = 120
    budget_seconds: float = 180
    max_response_bytes: int = 131072
    max_context_bytes: int = 24576
    max_proposal_bytes: int = 8192
    max_rounds: int = 3
    max_calls: int = 6
    diagnostic_profile: str = "original"

    def __post_init__(self):
        if self.diagnostic_profile not in (
            "original",
            "qwen3-2048",
            "qwen3-2048-v5",
            "qwen3-2048-grounded-v1",
        ) or (self.diagnostic_profile.startswith("qwen3-") and self.model != QWEN3_TAG):
            raise LLMError(Failure.CONFIG)
        if (self.is_v5 or self.is_grounded) and self.digest != QWEN3_DIGEST:
            raise LLMError(Failure.CONFIG)
        if (
            self.base_url != "http://127.0.0.1:11434"
            or not isinstance(self.model, str)
            or self.model not in MODEL_FAMILIES
            or not isinstance(self.digest, str)
            or not re.fullmatch(r"[0-9a-f]{64}", self.digest)
            or not isinstance(self.ollama_version, str)
            or not re.fullmatch(r"\d+\.\d+\.\d+", self.ollama_version)
            or self.ollama_version != SERVER_VERSION
        ):
            raise LLMError(Failure.CONFIG)
        for value, maximum in (
            (self.connect_seconds, 5),
            (self.read_seconds, 120),
            (self.budget_seconds, 180),
            (self.max_response_bytes, 131072),
            (self.max_context_bytes, 24576),
            (self.max_proposal_bytes, 8192),
            (self.max_rounds, 3),
            (self.max_calls, 6),
        ):
            if type(value) not in (int, float) or not math.isfinite(value):
                raise LLMError(Failure.CONFIG)
            if value <= 0 or value > maximum:
                raise LLMError(Failure.CONFIG)
        for value in (
            self.max_response_bytes,
            self.max_context_bytes,
            self.max_proposal_bytes,
            self.max_rounds,
            self.max_calls,
        ):
            if type(value) is not int:
                raise LLMError(Failure.CONFIG)

    @classmethod
    def load(cls, profile="previous-3b"):
        from app.llm.prompts import SCHEMA_VERSION
        from app.llm.tools import VERSION as TOOLS_VERSION

        # Solo archivo versionado interno, no ruta ni identidad elegidas por el LLM.
        try:
            if profile == "previous-3b":
                path, tag = IDENTITY, PREVIOUS_TAG
            elif profile == "qwen3-4b":
                path, tag = QWEN3_IDENTITY, QWEN3_TAG
            elif profile == "qwen3-4b-2048":
                path, tag = QWEN3_REDUCED_IDENTITY, QWEN3_TAG
            elif profile == "qwen3-4b-2048-v5":
                path, tag = QWEN3_V5_IDENTITY, QWEN3_TAG
            elif profile == "qwen3-4b-2048-grounded-v1":
                path, tag = QWEN3_GROUNDED_IDENTITY, QWEN3_TAG
            else:
                raise LLMError(Failure.CONFIG)
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["tag"] != tag:
                raise LLMError(Failure.CONFIG)
            config = cls(
                model=data["tag"],
                digest=data["digest"],
                ollama_version=data["ollama_version"],
                diagnostic_profile="qwen3-2048-grounded-v1"
                if profile == "qwen3-4b-2048-grounded-v1"
                else "qwen3-2048-v5"
                if profile == "qwen3-4b-2048-v5"
                else "qwen3-2048"
                if profile == "qwen3-4b-2048"
                else "original",
            )
            if (
                data["prompt_version"] != config.prompt_version
                or data["tools_version"] != TOOLS_VERSION
                or data["output_schema_version"] != SCHEMA_VERSION
                or data["generation"] != {**config.options, "keep_alive": "5m"}
                or data["contextual_generation_schema_version"]
                != config.contextual_schema_version
                or data["operational_use_authorized"] is not False
                or data["family"] != config.family
                or data["quantization"] != config.quantization
            ):
                raise LLMError(Failure.CONFIG)
            if config.model == QWEN3_TAG and (
                not isinstance(data["capabilities"], list)
                or any(not isinstance(c, str) for c in data["capabilities"])
                or not set(config.required_capabilities) <= set(data["capabilities"])
            ):
                raise LLMError(Failure.CONFIG)
            if config.is_grounded:
                from app.llm.grounded_reasons import VERSION as REASONS_VERSION

                if (
                    data["grounded_reasons_version"] != REASONS_VERSION
                    or data["external_approval"] is not False
                ):
                    raise LLMError(Failure.CONFIG)
            return config
        except (OSError, ValueError, KeyError, TypeError):
            raise LLMError(Failure.CONFIG) from None

    @property
    def options(self):
        return {
            "temperature": 0,
            "num_ctx": 2048
            if self.diagnostic_profile.startswith("qwen3-2048")
            else 4096,
            "num_predict": 512,
            "num_gpu": 0,
        }

    @property
    def memory_entry_bytes(self):
        from app.llm.resources import REDUCED_START_BYTES, START_BYTES

        if self.model != QWEN3_TAG:
            return None  # Previous 3B diagnostic CLI receives no new memory guard.
        return (
            REDUCED_START_BYTES
            if self.diagnostic_profile.startswith("qwen3-2048")
            else START_BYTES
        )

    @property
    def family(self):
        return MODEL_FAMILIES[self.model]

    @property
    def quantization(self):
        return "Q4_K_M"

    @property
    def required_capabilities(self):
        return ("completion", "tools")

    @property
    def is_v5(self):
        return self.diagnostic_profile == "qwen3-2048-v5"

    @property
    def is_grounded(self):
        return self.diagnostic_profile == "qwen3-2048-grounded-v1"

    @property
    def prompt_version(self):
        from app.llm.prompts import VERSION
        from app.llm.prompts_v5 import VERSION as V5

        if self.is_grounded:
            from app.llm.grounded_reasons import PROMPT_VERSION

            return PROMPT_VERSION
        return V5 if self.is_v5 else VERSION

    @property
    def contextual_schema_version(self):
        from app.llm.generation import VERSION
        from app.llm.generation_v5 import VERSION as V5

        if self.is_grounded:
            from app.llm.grounded_reasons import SCHEMA_VERSION

            return SCHEMA_VERSION
        return V5 if self.is_v5 else VERSION

    @property
    def evidence_stage(self):
        if self.is_grounded:
            return "011.7"
        if self.is_v5:
            return "011.5"
        return "011.4" if self.diagnostic_profile == "qwen3-2048" else "011.3"
