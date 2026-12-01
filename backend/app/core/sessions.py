"""Bounded, per-application authentication state for a single local process."""

import hashlib
import secrets
import threading
import time
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from math import ceil
from uuid import uuid4

IDLE = 1800
ABSOLUTE = 28800
CAPACITY = 16


def digest(token: str) -> bytes:
    return hashlib.sha256(token.encode("utf-8")).digest()


@dataclass
class Session:
    identifier: str
    created_at: datetime
    last_activity: datetime
    started: float
    touched: float
    csrf: str = field(repr=False)
    role: str = "admin"


class Sessions:
    def __init__(self, clock=time.monotonic, wall_clock=lambda: datetime.now(UTC)):
        self.clock = clock
        self.wall_clock = wall_clock
        self.lock = threading.RLock()
        self.active = {}
        self.retired = OrderedDict()

    def _retire(self, key, reason):
        self.active.pop(key, None)
        self.retired[key] = reason
        while len(self.retired) > 64:
            self.retired.popitem(last=False)

    def _clean(self, now):
        for key, session in list(self.active.items()):
            if now - session.touched >= IDLE or now - session.started >= ABSOLUTE:
                self._retire(key, "session_expired")

    def create(self, old=None):
        with self.lock:
            now = self.clock()
            self._clean(now)
            old_key = digest(old) if old else None
            if len(self.active) >= CAPACITY and old_key not in self.active:
                return None
            if old_key in self.active:
                self._retire(old_key, "session_revoked")
            token = secrets.token_urlsafe(32)
            wall = self.wall_clock()
            session = Session(
                str(uuid4()), wall, wall, now, now, secrets.token_urlsafe(32)
            )
            self.active[digest(token)] = session
            return token, session

    def resolve(self, token):
        """Read validity without extending idle lifetime."""
        with self.lock:
            return self._resolve_locked(token, self.clock())

    def _resolve_locked(self, token, now):
        self._clean(now)
        key = digest(token)
        session = self.active.get(key)
        if session is None:
            return None, self.retired.get(key, "session_invalid")
        return session, "session_valid"

    def touch(self, token, expected):
        """Commit accepted activity only if this exact session is still valid."""
        with self.lock:
            now = self.clock()
            session, reason = self._resolve_locked(token, now)
            if session is None or session is not expected:
                return None, reason if session is None else "session_invalid"
            session.touched = now
            session.last_activity = self.wall_clock()
            return session, "session_valid"

    def revoke_valid(self, token, expected):
        """Recheck validity at logout's effect, without renewing activity."""
        with self.lock:
            session, reason = self._resolve_locked(token, self.clock())
            if session is None or session is not expected:
                return False, reason if session is None else "session_invalid"
            self._retire(digest(token), "session_revoked")
            return True, "session_revoked"

    def revoke(self, token):
        with self.lock:
            self._retire(digest(token), "session_revoked")

    def describe(self, session):
        with self.lock:
            return dict(
                authenticated=True,
                role="admin",
                csrf_token=session.csrf,
                created_at=session.created_at,
                last_activity=session.last_activity,
                absolute_expires_at=session.created_at + timedelta(seconds=ABSOLUTE),
                idle_timeout_seconds=IDLE,
                expires_in_seconds=max(
                    0,
                    min(
                        IDLE - (self.clock() - session.touched),
                        ABSOLUTE - (self.clock() - session.started),
                    ),
                ),
            )


class FailureLimiter:
    """One bounded bucket per responsibility, shared by loopback clients."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = threading.Lock()
        self.failures = deque(maxlen=5)

    def _remaining(self):
        now = self.clock()
        while self.failures and now - self.failures[0] >= 60:
            self.failures.popleft()
        return (
            max(1, ceil(60 - (now - self.failures[0])))
            if len(self.failures) == 5
            else 0
        )

    def check(self, failed=False):
        with self.lock:
            remaining = self._remaining()
            if not remaining and failed:
                self.failures.append(self.clock())
            return remaining
