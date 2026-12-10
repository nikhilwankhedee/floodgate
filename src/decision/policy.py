"""Arm 0 action and reason mapping.

No cost policy, no abstain, no hysteresis.  Arm 0 emits one action per cycle:

* hard rule triggered and stage >= danger -> ``EMERGENCY``
* hard rule triggered otherwise          -> ``WARNING``
* no trigger                             -> ``NO_WARNING``

A missing stage is reported as ``EVIDENCE_INSUFFICIENT`` but still maps to
``NO_WARNING`` in Arm 0: that is exactly the ungated behaviour the P1 EACM is
meant to expose.  Arm 2 will add the abstain gate.
"""

from __future__ import annotations

import math

from src.contracts import AlertReason
from src.failsafe.rule import HardRuleResult

# ADR-0023: the continuous-probability variant of the decision rule.  It is off
# by default, so the frozen binary rule (ADR-0018) is unchanged unless a caller
# explicitly opts in.  ``CALIBRATION_SCALE`` is the sigmoid width in metres; 0.1
# is the conservative default declared in S10 Part B.3.
USE_UPPER_BOUND_DECISION = False
CALIBRATION_SCALE = 0.1


def flood_probability(
    upper_bound_u: float | None,
    threshold_m: float,
    calibration_scale: float = CALIBRATION_SCALE,
) -> float | None:
    """Map the calibrated upper bound ``U`` to a continuous flood probability.

    ``p_flood = 1 / (1 + exp(-(U - threshold) / scale))``.  Returns ``None`` when
    ``U`` is undefined (UNDERSAMPLED regime) so the caller can fall back to the
    frozen binary rule instead of inventing a probability.
    """

    if upper_bound_u is None:
        return None
    scale = float(calibration_scale)
    if scale <= 0.0:
        raise ValueError("calibration_scale must be positive")
    z = (float(upper_bound_u) - float(threshold_m)) / scale
    return 1.0 / (1.0 + math.exp(-z))


def arm0_action(*, result: HardRuleResult, stage_m: float | None, danger_m: float) -> str:
    if not result.triggered:
        return "NO_WARNING"
    if stage_m is not None and stage_m >= danger_m:
        return "EMERGENCY"
    return "WARNING"


def arm0_reason(*, result: HardRuleResult) -> AlertReason:
    if result.triggered:
        return AlertReason.HARD_RULE_TRIGGERED
    if result.missing:
        return AlertReason.EVIDENCE_INSUFFICIENT
    return AlertReason.NOMINAL


__all__ = [
    "CALIBRATION_SCALE",
    "USE_UPPER_BOUND_DECISION",
    "arm0_action",
    "arm0_reason",
    "flood_probability",
]
