"""Threshold + rate-of-rise hard rule (Arm 0).

The rule is independent of the ML/forecast stack by construction: this module
imports only the standard library.  It is the safety spine that can fire the
buzzer when the model is disabled.
"""

from __future__ import annotations

from dataclasses import dataclass

HARD_RULE_TRIGGERED = "HARD_RULE_TRIGGERED"
HARD_RULE_IDLE = "HARD_RULE_IDLE"
HARD_RULE_NO_EVIDENCE = "HARD_RULE_NO_EVIDENCE"


@dataclass(frozen=True)
class HardRuleResult:
    triggered: bool
    buzzer: bool
    reason: str
    stage_m: float | None
    rate_of_rise_m_per_h: float | None
    stage_threshold_m: float
    rise_threshold_m_per_h: float
    stage_hit: bool
    rise_hit: bool
    missing: bool

    def as_dict(self) -> dict[str, object]:
        return {
            "triggered": self.triggered,
            "buzzer": self.buzzer,
            "reason": self.reason,
            "stage_m": self.stage_m,
            "rate_of_rise_m_per_h": self.rate_of_rise_m_per_h,
            "stage_threshold_m": self.stage_threshold_m,
            "rise_threshold_m_per_h": self.rise_threshold_m_per_h,
            "stage_hit": self.stage_hit,
            "rise_hit": self.rise_hit,
            "missing": self.missing,
        }


def evaluate_hard_rule(
    *,
    stage_m: float | None,
    rate_of_rise_m_per_h: float | None,
    stage_threshold_m: float,
    rise_threshold_m_per_h: float,
) -> HardRuleResult:
    """Fire when the stage threshold OR the rate-of-rise threshold is met.

    A missing stage/rate can never fire the rule.  A missing stage is reported
    as ``HARD_RULE_NO_EVIDENCE`` so the caller can distinguish "no evidence"
    from "evidence of no flood"; the rule never converts missing to zero.
    """

    missing = stage_m is None
    stage_hit = stage_m is not None and stage_m >= stage_threshold_m
    rise_hit = (
        rate_of_rise_m_per_h is not None
        and rate_of_rise_m_per_h >= rise_threshold_m_per_h
    )
    triggered = bool(stage_hit or rise_hit)

    if triggered:
        reason = HARD_RULE_TRIGGERED
    elif missing:
        reason = HARD_RULE_NO_EVIDENCE
    else:
        reason = HARD_RULE_IDLE

    return HardRuleResult(
        triggered=triggered,
        buzzer=triggered,
        reason=reason,
        stage_m=stage_m,
        rate_of_rise_m_per_h=rate_of_rise_m_per_h,
        stage_threshold_m=stage_threshold_m,
        rise_threshold_m_per_h=rise_threshold_m_per_h,
        stage_hit=stage_hit,
        rise_hit=rise_hit,
        missing=missing,
    )


__all__ = [
    "HARD_RULE_IDLE",
    "HARD_RULE_NO_EVIDENCE",
    "HARD_RULE_TRIGGERED",
    "HardRuleResult",
    "evaluate_hard_rule",
]
