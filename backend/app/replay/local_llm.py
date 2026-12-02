"""Proposed residence convention for replay only; frozen grounded service intact."""

import time
from datetime import UTC, datetime, timedelta

import httpx

from app.agent.live.llm import GuardedClient, LiveLLM
from app.llm.errors import Failure, LLMError
from app.llm.resources import MemoryGuard


class ResidentGuard(MemoryGuard):
    def __init__(self, reader, client, **kwargs):
        super().__init__(reader, **kwargs)
        self.client = client
        self.request_deadline = None
        self.residencies = []
        self.load_samples_ready = False
        self.expecting_load = False

    def deadline_check(self, wait=0):
        if (
            self.request_deadline is not None
            and self.clock() + wait >= self.request_deadline
        ):
            raise LLMError(Failure.BUDGET)

    def load_preflight(self):
        self.load_samples_ready = False
        values = []
        for index in range(3):
            self.deadline_check()
            values.append(self.sample("new_load_preflight"))
            self.deadline_check()
            if index < 2:
                self.deadline_check(self.interval)
                self.wait(self.interval)
        if self.tripped.is_set() or min(values) < self.entry_bytes:
            self.tripped.set()
            raise LLMError(Failure.RESOURCE)
        self.load_samples_ready = True
        self.ready = True

    def resident(self):
        self.deadline_check()
        deadline = time.monotonic() + 10
        if self.request_deadline is not None:
            deadline = min(deadline, self.request_deadline)
        models = self.client.ps(deadline).get("models")
        self.deadline_check()
        if not isinstance(models, list):
            raise LLMError(Failure.RESOURCE)
        if not models:
            return False
        # A different/ambiguous resident does not qualify for reduced entry checks.
        if len(models) != 1 or not isinstance(models[0], dict):
            raise LLMError(Failure.MODEL)
        model = models[0]
        try:
            expires = datetime.fromisoformat(model["expires_at"].replace("Z", "+00:00"))
            valid = (
                model["name"] == self.client.config.model
                and model["digest"] == self.client.config.digest
                and type(model["context_length"]) is int
                and model["context_length"] == 2048
                and type(model["size_vram"]) is int
                and model["size_vram"] == 0
                and expires.utcoffset() is not None
                # Entire remaining budget plus safety margin; no residency assumption.
                and expires > datetime.now(UTC) + timedelta(seconds=190)
            )
        except (KeyError, ValueError, TypeError):
            valid = False
        if not valid:
            raise LLMError(Failure.MODEL)
        self.residencies.append(
            {
                key: model[key]
                for key in (
                    "name",
                    "digest",
                    "context_length",
                    "size_vram",
                    "expires_at",
                )
            }
            | {"verified_at": datetime.now(UTC).isoformat()}
        )
        return True

    def preflight(self):
        if not self.resident():
            return self.load_preflight()
        for index in range(3):
            if not self.resident():
                return self.load_preflight()
            self.check("verified_resident_preflight")
            if index < 2:
                self.deadline_check(self.interval)
                self.wait(self.interval)
        self.ready = True

    def before_load(self):
        self.deadline_check()
        if self.resident():
            self.load_samples_ready = False
            self.expecting_load = False
            if not self.ready:
                raise LLMError(Failure.RESOURCE)
            self.check("verified_resident_before_chat")
        else:
            # The model may have expired or been unloaded between requests.
            if not self.load_samples_ready:
                self.load_preflight()
            self.expecting_load = True
            super().before_load()
        self.deadline_check()

    def before_submission(self):
        self.deadline_check()
        if self.expecting_load:
            super().before_load()
        else:
            self.check("before_resident_submission")
        self.deadline_check()


class SubmissionTransport(httpx.BaseTransport):
    """Mark submission durably before delegating any proposal chat to HTTP."""

    def __init__(self, inner, client):
        self.inner, self.client = inner, client
        self.started = False
        self.sent = False
        self.callback = None

    def handle_request(self, request):
        if request.url.path == "/api/chat":
            self.client.guard.before_submission()
            if self.callback is not None:
                self.callback()
            self.sent = True  # Any later failure is conservatively uncertain.
        return self.inner.handle_request(request)

    def close(self):
        self.inner.close()


class ReplayClient(GuardedClient):
    def _request(self, method, endpoint, body=None, deadline=None):
        if endpoint == "/api/chat":
            if self.guard is None:
                raise LLMError(Failure.RESOURCE)
            self.guard.request_deadline = deadline
            self.guard.before_load()
            self.first_chat = False
        return super()._request(method, endpoint, body, deadline)


class ReplayLLM(LiveLLM):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.client.close()
        self.client = ReplayClient(self.config, transport=kwargs.get("transport"))
        self.submissions = SubmissionTransport(
            self.client._http._transport, self.client
        )
        self.client._http._transport = self.submissions
        self.service.client = self.client
        self.last_guard = None

    def begin_attempt(self, callback):
        self.submissions.started = True
        self.submissions.sent = False
        self.submissions.callback = callback

    def new_guard(self):
        self.last_guard = ResidentGuard(
            self.resource_reader,
            self.client,
            entry_bytes=self.config.memory_entry_bytes,
        )
        return self.last_guard

    def propose(self, context):
        result = super().propose(context)
        result.evidence["residency_checks"] = list(self.last_guard.residencies)
        result.evidence["transport"] = (
            "SIMULATED_HTTP"
            if isinstance(self.submissions.inner, httpx.MockTransport)
            else "LOCAL_HTTP"
        )
        return result

    def failure_evidence(self):
        return dict(
            chat_submission_tracking=dict(
                complete=self.submissions.started, sent=self.submissions.sent
            ),
            events=self.events,
            resources=[] if self.last_guard is None else self.last_guard.snapshot(),
            residency_checks=[]
            if self.last_guard is None
            else list(self.last_guard.residencies),
        )
