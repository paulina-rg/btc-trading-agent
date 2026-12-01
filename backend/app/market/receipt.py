"""Request-local transport receipts; diagnostic history has no binding authority."""

import json
import math
from dataclasses import asdict, dataclass
from decimal import Decimal
from hashlib import sha256


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


@dataclass(frozen=True)
class RequestReceipt:
    request_id: str
    endpoint: str
    parameters_json: str
    response_json: str
    response_sha256: str
    attempts: tuple
    wire_json: str | None = None
    admission_wait_seconds: float = 0
    normalization_finished_monotonic: float | None = None

    def audit(self):
        return json.loads(json.dumps(asdict(self), default=str))

    def verify(self, endpoint, parameters, payload=None):
        if (
            self.endpoint != endpoint
            or self.parameters_json != canonical(parameters)
            or not 1 <= len(self.attempts) <= 3
            or sha256(self.response_json.encode()).hexdigest() != self.response_sha256
            or (payload is not None and canonical(payload) != self.response_json)
            or (
                self.wire_json is not None
                and canonical(json.loads(self.wire_json, parse_float=Decimal))
                != self.response_json
            )
        ):
            raise ValueError("Request receipt mismatch")
        for ordinal, attempt in enumerate(self.attempts, 1):
            if (
                attempt.logical_request_id != self.request_id
                or attempt.endpoint != endpoint
                or canonical(attempt.parameters) != self.parameters_json
                or attempt.attempt != ordinal
                or (ordinal < len(self.attempts) and attempt.failure is None)
            ):
                raise ValueError("Request attempt mismatch")
        last = self.attempts[-1]
        if last.failure is not None or last.status != 200:
            raise ValueError("Successful request required")
        processing = last.processing_finished_monotonic
        if (
            last.reception_reading is not None
            and last.finished_monotonic < last.reception_reading.after
        ):
            raise ValueError("Attempt ended before reception")
        if processing is not None and (
            not math.isfinite(processing) or processing < last.finished_monotonic
        ):
            raise ValueError("Processing clock reversed")
        if self.normalization_finished_monotonic is not None and (
            not math.isfinite(self.normalization_finished_monotonic)
            or self.normalization_finished_monotonic
            < (processing if processing is not None else last.finished_monotonic)
        ):
            raise ValueError("Normalization clock reversed")
        return last


class RequestResult(tuple):
    def __new__(cls, payload, observed, receipt):
        result = super().__new__(cls, (payload, observed))
        result.receipt = receipt
        return result
