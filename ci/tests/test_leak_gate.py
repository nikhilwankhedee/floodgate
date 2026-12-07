"""T4 acceptance tests for the T-LEAK-01 gate.

These are intentionally GREEN. They prove the gate is red-on-leak before any
model or feature pipeline exists.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GATE = ROOT / "ci" / "leak_check.py"
FIXTURES = ROOT / "ci" / "fixtures"


def run_gate(path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(GATE), "--input", str(path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_clean_features_pass() -> None:
    result = run_gate(FIXTURES / "features_clean.jsonl")
    assert result.returncode == 0, result.stderr
    assert "T-LEAK-01 PASS" in result.stdout


def test_equal_event_and_issue_time_is_allowed() -> None:
    result = run_gate(FIXTURES / "features_boundary.jsonl")
    assert result.returncode == 0, result.stderr


def test_leaky_features_fail_with_nonzero_exit() -> None:
    result = run_gate(FIXTURES / "features_leaky.jsonl")
    assert result.returncode == 1
    assert "T-LEAK-01 FAILED" in result.stderr
    assert "LEAK" in result.stderr


def test_missing_issue_time_fails_closed() -> None:
    result = run_gate(FIXTURES / "features_missing_issue.jsonl")
    assert result.returncode == 1
    assert "no issue_time" in result.stderr


def test_clean_directory_scan_passes() -> None:
    result = run_gate(FIXTURES / "scan_clean")
    assert result.returncode == 0, result.stderr
    assert "T-LEAK-01 PASS" in result.stdout
