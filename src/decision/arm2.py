"""Arm 2: ESS-gated, abstaining, asymmetric policy (ADR-0015).

The asymmetry is deliberate and is the safety argument:

* **WARNING** may rest on the primary anchor alone, provided it is fresh and
  healthy. Acting on a possible flood does not require redundant corroboration.
* **NO_WARNING** requires ESS >= ``ESS_MIN`` *and* at least one fresh,
  independent witness. A high-confidence silence during a real flood is the
  catastrophic cell, so the policy abstains rather than claim calm on thin
  evidence.

This is why a stuck anchor with no independent witness yields ABSTAIN, never
NO_WARNING.
"""

from __future__ import annotations

from typing import Any, Mapping

from src.contracts import AlertReason, AlertRecord, ForecastRecord, ReliabilityRecord
from src.decision._alert import build_alert
from src.decision.cost import threshold
from src.decision.policy import CALIBRATION_SCALE, flood_probability
from src.ess.constants import ESS_MIN
from src.reliability.constants import DEFAULT_CONSTANTS, group_for

_TRUST_MIN = DEFAULT_CONSTANTS.TRUST_MIN
_EVIDENCE_GROUPS = ("REDUNDANT", "UPSTREAM")


def _ess_value(ess_record: Any) -> float:
    if isinstance(ess_record, tuple):
        return float(ess_record[0])
    return float(getattr(ess_record, "ess"))


def _fresh_healthy(record: ReliabilityRecord) -> bool:
    return bool(
        record.availability_mask
        and record.trust >= _TRUST_MIN
        and not record.stale
        and not record.trust_terms.stuck
    )


def decide(
    forecast_record: ForecastRecord,
    ess_record: Any,
    reliability_records: Mapping[str, ReliabilityRecord],
    independence_map: Mapping[str, bool],
    cost_matrix: Mapping[str, float],
    thresholds: Mapping[str, float],
    constants: Any | None = None,
    *,
    use_upper_bound_decision: bool = False,
    calibration_scale: float = CALIBRATION_SCALE,
) -> AlertRecord:
    ess = _ess_value(ess_record)
    limit = float(thresholds[forecast_record.target_node])
    p_star = threshold(cost_matrix)
    if use_upper_bound_decision:
        continuous = flood_probability(
            forecast_record.upper_bound_U, limit, calibration_scale
        )
    else:
        continuous = None
    p_flood = (
        continuous
        if continuous is not None
        else (1.0 if forecast_record.y_hat >= limit else 0.0)
    )

    primary = [
        record
        for device_id, record in reliability_records.items()
        if group_for(device_id) == "PRIMARY"
    ]
    anchor_fresh_healthy = any(_fresh_healthy(record) for record in primary)

    has_independent_anchor = any(
        bool(independence_map.get(group_for(device_id), False)) and _fresh_healthy(record)
        for device_id, record in reliability_records.items()
        if group_for(device_id) in _EVIDENCE_GROUPS
    )

    supporting = [
        device_id
        for device_id, record in reliability_records.items()
        if _fresh_healthy(record)
    ]

    if p_flood > p_star:
        if anchor_fresh_healthy or ess >= ESS_MIN:
            return build_alert(
                forecast=forecast_record,
                action="WARNING",
                reason=AlertReason.THRESHOLD,
                supporting_sensors=supporting,
                ess=ess,
            )
        return build_alert(
            forecast=forecast_record,
            action="ABSTAIN",
            reason=AlertReason.EVIDENCE_INSUFFICIENT,
            supporting_sensors=supporting,
            ess=ess,
        )

    if ess >= ESS_MIN and has_independent_anchor:
        return build_alert(
            forecast=forecast_record,
            action="NO_WARNING",
            reason=AlertReason.NOMINAL,
            supporting_sensors=supporting,
            ess=ess,
        )
    return build_alert(
        forecast=forecast_record,
        action="ABSTAIN",
        reason=AlertReason.EVIDENCE_INSUFFICIENT,
        supporting_sensors=supporting,
        ess=ess,
    )


__all__ = ["decide"]
