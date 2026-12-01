"""A retained child output handle must not block an exited launcher."""

import os
import runpy
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from app.db.session import ROOT


def test_launcher_returns_while_grandchild_holds_inherited_output(tmp_path):
    launch = runpy.run_path(str(ROOT / "scripts/real-agent-015b1.py"))["launch_logged"]
    ready, release = tmp_path / "ready", tmp_path / "release"
    grandchild = (
        "import sys,time; from pathlib import Path; "
        "Path(sys.argv[1]).write_text('ready'); "
        "deadline=time.monotonic()+10; "
        "\nwhile not Path(sys.argv[2]).exists() and time.monotonic()<deadline:"
        " time.sleep(.01)"
    )
    parent = (
        "import subprocess,sys; subprocess.Popen("
        "[sys.executable,'-c',sys.argv[1],sys.argv[2],sys.argv[3]])"
    )
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(
            launch,
            [sys.executable, "-c", parent, grandchild, str(ready), str(release)],
            tmp_path / "launcher.log",
            os.environ.copy(),
            timeout=5,
        )
        try:
            deadline = time.monotonic() + 5
            while not ready.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            assert ready.exists()
            # The grandchild cannot exit before this barrier is released.
            process = future.result(timeout=2)
            assert process.returncode == 0
        finally:
            release.write_text("release")
