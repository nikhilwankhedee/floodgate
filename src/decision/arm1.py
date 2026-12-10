"""Arm 1: cost-sensitive threshold policy with no ESS gate (ADR-0015).

Arm 1 is the ungated baseline. It maps a forecast to a binary probability and
compares it against the cost-sensitive threshold ``p*``. It never abstains: that
is the point of the Arm 1 / Arm 2 contrast in the EACM.
"""

from __future__ import annotations

from typing import Mapping

from src.contracts import AlertReason, AlertRecord, ForecastRecord
from src.decision._alert import build_alert
from src.decision.cost import threshold
from src.decision.policy import CALIBRATION_SCALE, flood_probability


def decide(
    forecast_record: ForecastRecord,
    cost_matrix: Mapping[str, float],
    thresholds: Mapping[str, float],
    *,
    use_upper_bound_decision: bool = False,
    calibration_scale: float = CALIBRATION_SCALE,
) -> AlertRecord:
    p_star = threshold(cost_matrix)
    limit = float(thresholds[forecast_record.target_node])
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

    if p_flood > p_star:
        return build_alert(
            forecast=forecast_record,
            action="WARNING",
            reason=AlertReason.THRESHOLD,
            supporting_sensors=[forecast_record.target_node],
            ess=forecast_record.ess,
        )
    return build_alert(
        forecast=forecast_record,
        action="NO_WARNING",
        reason=AlertReason.NOMINAL,
        supporting_sensors=[forecast_record.target_node],
        ess=forecast_record.ess,
    )


__all__ = ["decide"]
