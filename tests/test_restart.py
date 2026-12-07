"""T-RESTART-01: kill -9 during an active alert, then restart.

The crash harness writes a READY boot state, begins an alert, drops a marker,
and blocks. The test kills the process without cleanup. The supervisor must
refuse to trust the prior READY state and report UNCERTAIN.

RED at P0: src.startup.crash_harness and src.startup.supervisor are intentionally
not implemented.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.safety_spine

ROOT = Path(__file__).resolve().parents[1]


def _wait_for(path: Path, process: subprocess.Popen[str], timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.exists():
            return
        if process.poll() is not None:
            stderr = process.stderr.read() if process.stderr else ""
            raise AssertionError(
                f"crash harness exited before marker (rc={process.returncode}):\n{stderr}"
            )
        time.sleep(0.05)
    raise AssertionError(f"timed out waiting for crash marker: {path}")


def test_T_RESTART_01_kill9_mid_alert_boots_uncertain(tmp_path) -> None:
    state_dir = tmp_path / "state"
    marker = state_dir / "alert_in_progress.marker"

    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "src.startup.crash_harness",
            "--state-dir",
            str(state_dir),
            "--crash-at",
            "mid-alert",
        ],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        _wait_for(marker, process)
    finally:
        if process.poll() is None:
            process.kill()  # SIGKILL on POSIX; TerminateProcess on Windows
        process.wait(timeout=15)

    from src.startup.supervisor import read_boot_state

    state = read_boot_state(state_dir)
    value = getattr(state, "value", state)
    assert str(value) == "UNCERTAIN", (
        "T-RESTART-01 violation: boot after kill -9 returned "
        f"{value!r}, expected 'UNCERTAIN'"
    )
