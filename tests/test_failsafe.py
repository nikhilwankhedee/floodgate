"""T-FAILSAFE-01: the hard rule must fire the buzzer with the forecast stack
unavailable.

The subprocess sets src.forecast to None, so any attempt by src.failsafe to
import the ML path raises immediately. This is the independence test.

RED at P0: src.failsafe is intentionally not implemented.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.safety_spine

ROOT = Path(__file__).resolve().parents[1]

PROBE = r"""
import sys

# Model load disabled / forecast module unavailable.
sys.modules["src.forecast"] = None

from src.failsafe import evaluate_hard_rule

assert sys.modules.get("src.forecast") is None, (
    "T-FAILSAFE-01 violation: src.failsafe imported src.forecast"
)

fired = evaluate_hard_rule(
    stage_m=2.4,
    rate_of_rise_m_per_h=0.8,
    stage_threshold_m=2.0,
    rise_threshold_m_per_h=0.3,
)
assert fired.triggered is True, "hard rule did not trigger"
assert fired.buzzer is True, "buzzer did not fire"
assert fired.reason == "HARD_RULE_TRIGGERED", f"unexpected reason: {fired.reason!r}"

idle = evaluate_hard_rule(
    stage_m=1.0,
    rate_of_rise_m_per_h=0.0,
    stage_threshold_m=2.0,
    rise_threshold_m_per_h=0.3,
)
assert idle.triggered is False, "hard rule triggered below threshold"
assert idle.buzzer is False, "buzzer fired below threshold"
"""


def test_T_FAILSAFE_01_buzzer_fires_with_forecast_disabled() -> None:
    result = subprocess.run(
        [sys.executable, "-c", PROBE],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, (
        "T-FAILSAFE-01 is RED:\n"
        f"stdout: {result.stdout}\n"
        f"stderr: {result.stderr}"
    )
