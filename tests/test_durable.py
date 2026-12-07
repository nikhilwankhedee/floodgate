"""T-DURABLE-01: kill -9 mid-write must not leave a partial record accepted.

A test-support worker writes one complete NDJSON record, fsyncs, then writes a
partial second record (no newline), fsyncs, drops a marker, and blocks. The test
kills it. The event store must recover the complete record, reject/ignore the
partial tail, and report the partial-tail recovery.

RED at P0: src.store.event_store is intentionally not implemented.
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.safety_spine

ROOT = Path(__file__).resolve().parents[1]
CRASH_WRITER = ROOT / "tests" / "faults" / "crash_writer.py"


def _wait_for(path: Path, process: subprocess.Popen[str], timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.exists():
            return
        if process.poll() is not None:
            stderr = process.stderr.read() if process.stderr else ""
            raise AssertionError(
                f"crash writer exited before marker (rc={process.returncode}):\n{stderr}"
            )
        time.sleep(0.05)
    raise AssertionError(f"timed out waiting for crash marker: {path}")


def _seq_id(record: object) -> object:
    if isinstance(record, dict):
        return record.get("seq_id")
    return getattr(record, "seq_id", None)


def test_T_DURABLE_01_no_partial_record_after_kill9(tmp_path) -> None:
    store_path = tmp_path / "events.jsonl"
    marker = tmp_path / "writer.marker"

    process = subprocess.Popen(
        [
            sys.executable,
            str(CRASH_WRITER),
            "--store",
            str(store_path),
            "--marker",
            str(marker),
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

    from src.store.event_store import EventStore

    store = EventStore(store_path)
    records = list(store.read_all())

    assert len(records) == 1, (
        "T-DURABLE-01 violation: partial tail was accepted as a record "
        f"(records={len(records)})"
    )
    assert _seq_id(records[0]) == 1, f"unexpected recovered record: {records[0]!r}"

    recovery = store.recovery
    partial_tail_bytes = (
        recovery.get("partial_tail_bytes")
        if isinstance(recovery, dict)
        else getattr(recovery, "partial_tail_bytes", None)
    )
    assert partial_tail_bytes is not None, "store did not expose a recovery report"
    assert partial_tail_bytes > 0, (
        "T-DURABLE-01 violation: store did not detect the partial tail "
        f"(partial_tail_bytes={partial_tail_bytes!r})"
    )
