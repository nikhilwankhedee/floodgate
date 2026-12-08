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

from src.contracts import AlertReason
from src.failsafe.rule import HardRuleResult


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


__all__ = ["arm0_action", "arm0_reason"]
