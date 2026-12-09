"""ESS constants (ADR-0015/ADR-0016).

ESS_MIN and the consistency gate values are engineering assumptions. Any change
requires a new ADR and a re-run of the ESS/Arm 2 tests.
"""

from __future__ import annotations

ESS_MIN = 0.5
COVERAGE_MODE = "risk_weighted"  # weights follow the ADR-0008 station role
CONSISTENCY_WINDOW_HOURS = 6
CONSISTENCY_TOLERANCE = 0.005  # normalized rate difference, per hour

ROLE_WEIGHTS: dict[str, float] = {
    "PRIMARY": 1.0,
    "REDUNDANT": 0.5,
    "UPSTREAM": 0.3,
}

__all__ = [
    "CONSISTENCY_TOLERANCE",
    "CONSISTENCY_WINDOW_HOURS",
    "COVERAGE_MODE",
    "ESS_MIN",
    "ROLE_WEIGHTS",
]
