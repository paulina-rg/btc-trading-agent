import threading
import time

import httpx

from app.llm.errors import Failure, LLMError
from app.llm.validation import strict_json


class OllamaClient:
    def __init__(self, config, *, transport=None, clock=time.monotonic):
        self.config = config
        self.clock = clock
        self._lock = threading.Lock()
        self._http = httpx.Client(
            base_url=config.base_url,
            transport=transport,
            trust_env=False,
            follow_redirects=False,
        )

    def close(self):
        self._http.close()

    def _request(self, method, endpoint, body=None, deadline=None):
        if (method, endpoint) not in {
            ("GET", "/api/version"),
            ("GET", "/api/tags"),
            ("GET", "/api/ps"),
            ("POST", "/api/show"),
            ("POST", "/api/chat"),
        }:
            raise LLMError(Failure.CONFIG)
        if not self._lock.acquire(blocking=False):
            raise LLMError(Failure.BUSY)
        try:
            remaining = (
                self.config.read_seconds
                if deadline is None
                else deadline - self.clock()
            )
            if remaining <= 0:
                raise LLMError(Failure.BUDGET)
            timeout = httpx.Timeout(
                min(self.config.read_seconds, remaining),
                connect=min(self.config.connect_seconds, remaining),
            )
            with self._http.stream(
                method, endpoint, json=body, timeout=timeout
            ) as response:
                if response.status_code != 200:
                    raise LLMError(Failure.HTTP)
                data = bytearray()
                for chunk in response.iter_bytes():
                    if deadline is not None and self.clock() >= deadline:
                        raise LLMError(Failure.BUDGET)
                    data.extend(chunk)
                    if len(data) > self.config.max_response_bytes:
                        raise LLMError(Failure.SIZE)
                result = strict_json(data.decode("utf-8"))
                if deadline is not None and self.clock() >= deadline:
                    raise LLMError(Failure.BUDGET)
                return result
        except httpx.TimeoutException:
            raise LLMError(Failure.TIMEOUT) from None
        except httpx.RequestError:
            raise LLMError(Failure.UNAVAILABLE) from None
        except (UnicodeError, ValueError):
            raise LLMError(Failure.OUTER) from None
        finally:
            self._lock.release()

    def version(self, deadline=None):
        return self._request("GET", "/api/version", deadline=deadline)

    def tags(self, deadline=None):
        return self._request("GET", "/api/tags", deadline=deadline)

    def ps(self, deadline=None):
        return self._request("GET", "/api/ps", deadline=deadline)

    def show(self, deadline=None):
        return self._request(
            "POST", "/api/show", {"model": self.config.model}, deadline
        )

    def verify(self, deadline=None):
        if self.version(deadline).get("version") != self.config.ollama_version:
            raise LLMError(Failure.MODEL)
        models = self.tags(deadline).get("models")
        if not isinstance(models, list) or any(not isinstance(m, dict) for m in models):
            raise LLMError(Failure.OUTER)
        found = [m for m in models if m.get("name") == self.config.model]
        if not found:
            raise LLMError(Failure.MISSING)
        if (
            len(found) != 1
            or found[0].get("model", self.config.model) != self.config.model
        ):
            raise LLMError(Failure.MODEL)
        if found[0].get("digest") != self.config.digest:
            raise LLMError(Failure.DIGEST)
        info = self.show(deadline)
        details = info.get("details", {})
        if not isinstance(details, dict) or details.get("family") != self.config.family:
            raise LLMError(Failure.MODEL)
        if details.get("quantization_level") != self.config.quantization:
            raise LLMError(Failure.MODEL)
        capabilities = info.get("capabilities")
        if (
            not isinstance(capabilities, list)
            or any(not isinstance(c, str) for c in capabilities)
            or not set(self.config.required_capabilities) <= set(capabilities)
        ):
            raise LLMError(Failure.MODEL)
        return found[0], info

    def chat(self, messages, *, tools=None, schema=None, deadline=None):
        import json

        if (
            len(json.dumps(messages, ensure_ascii=False).encode())
            > self.config.max_context_bytes
        ):
            raise LLMError(Failure.SIZE)
        body = {
            "model": self.config.model,
            "messages": messages,
            "stream": False,
            "options": self.config.options,
            "keep_alive": "5m",
        }
        if tools is not None:
            body["tools"] = tools
        if schema is not None:
            body["format"] = schema
        start = self.clock()
        data = self._request("POST", "/api/chat", body, deadline)
        if data.get("model") != self.config.model:
            raise LLMError(Failure.MODEL)
        if data.get("done") is not True or data.get("done_reason") != "stop":
            raise LLMError(Failure.TRUNCATED)
        message = data.get("message")
        if (
            not isinstance(message, dict)
            or message.get("role") != "assistant"
            or not isinstance(message.get("content"), str)
            or not isinstance(message.get("tool_calls", []), list)
        ):
            raise LLMError(Failure.OUTER)
        # Nunca conservar thinking ni campos arbitrarios del servidor.
        clean = {"role": "assistant", "content": message["content"]}
        if message.get("tool_calls"):
            clean["tool_calls"] = message["tool_calls"]
        metrics = {"wall_seconds": self.clock() - start}
        for name in (
            "total_duration",
            "load_duration",
            "prompt_eval_duration",
            "eval_duration",
            "prompt_eval_count",
            "eval_count",
        ):
            if name in data:
                value = data[name]
                if type(value) is not int or not 0 <= value <= 2**63 - 1:
                    raise LLMError(Failure.OUTER)
                metrics[name + "_seconds" if name.endswith("duration") else name] = (
                    value / 1e9 if name.endswith("duration") else value
                )
        return clean, metrics
