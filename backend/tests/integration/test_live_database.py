"""Operational identity and lease exercised exclusively on isolated test files."""

import os
import subprocess
import sys
from types import SimpleNamespace

import pytest

from app.agent.errors import AgentError
from app.agent.live import database
from app.trading.boundary import _CONSTRUCTION


@pytest.fixture
def isolated_live(monkeypatch, tmp_path):
    monkeypatch.setattr(database, "RUNTIME_PATH", tmp_path / "agent.sqlite3")
    monkeypatch.setattr(database, "storage_guard", lambda: 5 * 1024**3)
    return SimpleNamespace(auth_enabled=True)


def test_internal_construction_and_auth_required(isolated_live):
    with pytest.raises(AgentError, match="LIVE_ASSEMBLY_REQUIRED"):
        database.LiveDatabase(None, isolated_live)
    with pytest.raises(AgentError, match="LIVE_ASSEMBLY_REQUIRED"):
        database.LiveDatabase(database._ASSEMBLY, SimpleNamespace(auth_enabled=False))
    assert not database.RUNTIME_PATH.exists()


def test_new_database_reopens_without_resetting_or_duplicate_initialization(
    isolated_live,
):
    first = database.LiveDatabase(database._ASSEMBLY, isolated_live)
    try:
        initial = database.Initializer(_CONSTRUCTION, first, first.engine).inspect(
            first.identity
        )
        identity = first.identity
        assert initial["portfolio"]["cash"] == "50000"
        assert initial["portfolio"]["quantity_btc"] == "0"
        assert initial["reconciliation"]["ok"], initial["reconciliation"]
    finally:
        first.close()
    second = database.LiveDatabase(database._ASSEMBLY, isolated_live)
    try:
        assert second.identity == identity
        assert (
            database.Initializer(_CONSTRUCTION, second, second.engine).inspect(identity)
            == initial
        )
    finally:
        second.close()


def test_two_runtimes_cannot_acquire_same_file(isolated_live):
    first = database.LiveDatabase(database._ASSEMBLY, isolated_live)
    try:
        with pytest.raises(AgentError, match="LIVE_DATABASE_IN_USE"):
            database.LiveDatabase(database._ASSEMBLY, isolated_live)
    finally:
        first.close()


def test_foreign_database_is_not_adopted_or_overwritten(isolated_live):
    database.RUNTIME_PATH.write_bytes(b"foreign data must remain unchanged")
    with pytest.raises(AgentError, match="LIVE_DATABASE_PROVENANCE_MISSING"):
        database.LiveDatabase(database._ASSEMBLY, isolated_live)
    assert database.RUNTIME_PATH.read_bytes() == b"foreign data must remain unchanged"


def test_manifest_tampering_blocks_reopen(isolated_live):
    first = database.LiveDatabase(database._ASSEMBLY, isolated_live)
    first.close()
    manifest = database.RUNTIME_PATH.parent / "live-paper-v1.json"
    original = manifest.read_text()
    manifest.write_text(original.replace("LIVE_PAPER_015B", "CONTROLLED_015A"))
    with pytest.raises(AgentError, match="LIVE_DATABASE_INCOMPATIBLE"):
        database.LiveDatabase(database._ASSEMBLY, isolated_live)


def test_separate_process_cannot_acquire_operational_wallet(isolated_live):
    code = (
        "import sys; from pathlib import Path; from types import SimpleNamespace; "
        "from app.agent.live import database; "
        "database.RUNTIME_PATH=Path(sys.argv[1]); "
        "database.storage_guard=lambda:6*1024**3; "
        "b=database.LiveDatabase(database._ASSEMBLY,"
        "SimpleNamespace(auth_enabled=True)); "
        "b.close()"
    )
    first = database.LiveDatabase(database._ASSEMBLY, isolated_live)
    try:
        blocked = subprocess.run(
            [sys.executable, "-c", code, str(database.RUNTIME_PATH)],
            capture_output=True,
            text=True,
            env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"},
            timeout=20,
        )
        assert blocked.returncode != 0
        assert "LIVE_DATABASE_IN_USE" in blocked.stderr
    finally:
        first.close()
    reopened = subprocess.run(
        [sys.executable, "-c", code, str(database.RUNTIME_PATH)],
        capture_output=True,
        text=True,
        env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"},
        timeout=20,
    )
    assert reopened.returncode == 0, reopened.stderr
