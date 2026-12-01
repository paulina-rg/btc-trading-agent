"""An existing PID record alone must never authorize stopping another process."""

from datetime import UTC, datetime, timedelta

import pytest

from app.agent.live.processes import owned_record, parent_pid


def record():
    return {
        "pid": 1234,
        "executable": r"D:\AI-Dev\ollama\app\ollama.exe",
        "started_utc": datetime.now(UTC).isoformat(),
    }


def test_ownership_requires_matching_launcher_and_time():
    before = datetime.now(UTC) - timedelta(seconds=1)
    data = record()
    assert owned_record(data, 42, before, reader=lambda pid: 42)
    assert not owned_record(data, 42, before, reader=lambda pid: 99)
    after = datetime.fromisoformat(data["started_utc"]) + timedelta(seconds=1)
    assert not owned_record(data, 42, after, reader=lambda pid: 42)


@pytest.mark.parametrize(
    "change",
    [
        {"pid": True},
        {"pid": -1},
        {"executable": "foreign.exe"},
        {"started_utc": "invalid"},
        {"started_utc": "2026-12-01T00:00:00"},
    ],
)
def test_invalid_record_is_not_ownership(change):
    assert not owned_record(
        record() | change,
        42,
        datetime.now(UTC) - timedelta(days=1),
        reader=lambda pid: 42,
    )


def test_actual_reader_identifies_this_test_process_parent():
    import os

    assert parent_pid(os.getpid()) == os.getppid()
