"""T-LEAK-01: no feature row may use data with event_time > issue_time.

The test exercises the real feature builder and then the standalone CI gate on
the serialized rows. The CI gate is also run directly by CI.

RED at P0: src.forecast.features is intentionally not implemented.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

pytestmark = pytest.mark.safety_spine

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "tests" / "fixtures" / "replay_nominal.jsonl"
MANIFEST = ROOT / "manifests" / "compound_001.json"
LEAK_CHECK = ROOT / "ci" / "leak_check.py"


def _get(row: object, key: str) -> object:
    if isinstance(row, dict):
        return row[key]
    return getattr(row, key)


def _iso(value: object) -> str:
    if hasattr(value, "isoformat"):
        return value.isoformat()  # type: ignore[no-any-return]
    return str(value)


def _parse(value: object) -> datetime:
    text = _iso(value).replace("Z", "+00:00")
    return datetime.fromisoformat(text)


def test_T_LEAK_01_feature_event_time_never_after_issue_time(tmp_path) -> None:
    from src.forecast.features import build_feature_rows

    rows = list(build_feature_rows(data_path=DATA, manifest_path=MANIFEST))
    assert rows, "feature builder produced no rows; T-LEAK-01 cannot be proven"

    serialized = tmp_path / "features.jsonl"
    with serialized.open("w", encoding="utf-8", newline="\n") as handle:
        for index, row in enumerate(rows):
            event_time = _get(row, "event_time")
            issue_time = _get(row, "issue_time")
            assert event_time is not None, f"row {index} has no event_time"
            assert issue_time is not None, f"row {index} has no issue_time"
            assert _parse(event_time) <= _parse(issue_time), (
                f"T-LEAK-01 violation at row {index}: "
                f"event_time={event_time!r} > issue_time={issue_time!r}"
            )
            handle.write(
                json.dumps(
                    {
                        "event_time": _iso(event_time),
                        "issue_time": _iso(issue_time),
                    },
                    separators=(",", ":"),
                )
                + "\n"
            )

    result = subprocess.run(
        [sys.executable, str(LEAK_CHECK), "--input", str(serialized)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, (
        "T-LEAK-01 violation: CI leak gate rejected pipeline feature rows\n"
        f"stdout: {result.stdout}\nstderr: {result.stderr}"
    )
