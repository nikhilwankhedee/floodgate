#!/usr/bin/env python3
"""Acceptance self-test for the T-LEAK-01 gate.

Runs the real CLI as a subprocess:
  - clean fixture          -> exit 0
  - boundary (==) fixture  -> exit 0
  - leaky fixture          -> exit 1
  - missing issue_time     -> exit 1
  - clean directory scan   -> exit 0

This is the T4 acceptance in executable form: the deliberately leaky fixture
fails the gate; removing it (scanning only the clean directory) passes.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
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


def expect(name: str, path: Path, expected: int) -> None:
    result = run_gate(path)
    if result.returncode != expected:
        raise SystemExit(
            f"FAIL {name}: expected exit {expected}, got {result.returncode}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    print(f"PASS {name}: exit {result.returncode}")


def main() -> int:
    expect("clean fixture", FIXTURES / "features_clean.jsonl", 0)
    expect("boundary event_time == issue_time", FIXTURES / "features_boundary.jsonl", 0)
    expect("leaky fixture must fail", FIXTURES / "features_leaky.jsonl", 1)
    expect(
        "missing issue_time must fail",
        FIXTURES / "features_missing_issue.jsonl",
        1,
    )
    expect("clean directory scan", FIXTURES / "scan_clean", 0)
    print("T-LEAK-01 self-test PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
