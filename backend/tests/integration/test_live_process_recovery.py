"""Exercise the exact recovery checker in a separate, isolated Python process."""

import json
import subprocess
import sys

from app.db.session import ROOT
from tests.live_fixtures import assembly


def test_recovery_checker_authenticates_and_preserves_wallet_in_another_process(
    monkeypatch, tmp_path
):
    first = assembly(monkeypatch, tmp_path)
    prior = tmp_path / "prior.json"
    prior.write_text(
        json.dumps(
            {"final_financial": first.agent.broker.inspect(first.agent.identity)}
        )
    )
    first.agent.close()
    code = """
import json,runpy,sys
from pathlib import Path
from pytest import MonkeyPatch
from tests.live_fixtures import assembly
from app.agent.live import assembly as live_assembly
from app.core.security_config import SecuritySettings
from app.main import create_app
directory=Path(sys.argv[1])
patch=MonkeyPatch()
env=assembly(patch,directory)
def factory():
    return create_app(security=SecuritySettings(),controlled_agent=env.agent)
patch.setattr(live_assembly,'create_live_app',factory)
checker=runpy.run_path(sys.argv[2])
checker['main'].__globals__['ROOT']=directory
(directory/'docs/evidence').mkdir(parents=True)
sys.argv=['recovery',str(directory/'prior.json')]
try:
    raise SystemExit(checker['main']())
finally:
    if env.boundary._active:
        env.agent.close()
    patch.undo()
"""
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            code,
            str(tmp_path),
            str(ROOT / "scripts/recover-agent-015b1.py"),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode == 0, completed.stderr
    report = json.loads(next((tmp_path / "docs/evidence").glob("*.json")).read_text())
    assert report["verified"]
    assert report["same_financial_state"]
    assert not report["new_cycle_started"]
