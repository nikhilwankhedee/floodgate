"""Per-observation QC rules: range, stuck, spike, drift, stale, delay.

No learned detector (frozen architecture [3]). Each rule is a transparent
boolean; the trust layer consumes them. A missing value is never treated as
zero (ADR-0001), and a plausible clean rise must never be flagged
(T-QC-FLOOD-01).

Evaluation is streaming: unless a global ``now`` is passed, each reading is
QC'd at its own ``arrival_time``. A held-last packet whose ``event_time`` lags
its ``arrival_time`` therefore ages and is flagged stale.
"""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, Iterable

import numpy as np

from src.reliability.constants import (
    DEFAULT_CONSTANTS,
    ReliabilityConstants,
    group_for,
)


def _parse(value: Any) -> datetime:
    if isinstance(value, datetime):
        moment = value
    else:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError(f"timestamp has no offset: {value!r}")
    return moment


def _hours_between(later: datetime, earlier: datetime) -> float:
    return (later - earlier).total_seconds() / 3600.0


def range_ok(value: float | None) -> bool:
    """ADR-0001: None, 0.0, non-finite, or below -10.0 m is a range violation.

    The boundary is strict: exactly -10.0 m is a plausible reading.
    """

    if value is None:
        return False
    try:
        number = float(value)
    except (TypeError, ValueError):
        return False
    if not math.isfinite(number):
        return False
    return number != 0.0 and number >= -10.0


def _stuck(value: float | None, prior_values: list[float], constants: ReliabilityConstants) -> bool:
    if value is None or not prior_values or value != prior_values[-1]:
        return False
    run = 1
    for previous in reversed(prior_values):
        if previous == value:
            run += 1
        else:
            break
    return run >= constants.STUCK_WINDOW_HOURS


def _spike(
    value: float | None, prior_values: list[float], constants: ReliabilityConstants
) -> bool:
    if value is None or not prior_values:
        return False
    window = prior_values[-int(constants.DRIFT_WINDOW_HOURS) :]
    std = float(np.std(window)) if len(window) >= 2 else 0.0
    threshold = constants.SPIKE_K * max(std, 0.05)
    return abs(value - prior_values[-1]) > threshold


def _drift(prior_values: list[float], constants: ReliabilityConstants) -> bool:
    """Sustained slope of the rolling mean above DRIFT_THRESHOLD (m/h).

    Two full windows are required before the rule can fire. This cannot flag a
    smooth +0.15 m/h flood rise, which is exactly T-QC-FLOOD-01's requirement.
    """

    width = int(constants.DRIFT_WINDOW_HOURS)
    if len(prior_values) < 2 * width:
        return False
    recent = prior_values[-width:]
    earlier = prior_values[-2 * width : -width]
    slope = abs(sum(recent) / width - sum(earlier) / width) / width
    return slope > constants.DRIFT_THRESHOLD


def qc_series(
    observations: Iterable[dict[str, Any]],
    constants: ReliabilityConstants | None = None,
    now: Any | None = None,
) -> list[dict[str, Any]]:
    """Return one QC row per observation, in input order."""

    settings = constants or DEFAULT_CONSTANTS
    global_now = _parse(now) if now is not None else None
    rows: list[dict[str, Any]] = []
    history: dict[str, list[float]] = {}

    for observation in observations:
        device_id = str(observation["device_id"])
        gateway_id = str(observation.get("gateway_id", ""))
        raw_value = observation.get("value")
        value = None if raw_value is None else float(raw_value)
        event_time = _parse(observation["event_time"])
        arrival_time = _parse(observation.get("arrival_time", observation["event_time"]))
        evaluated_at = global_now if global_now is not None else arrival_time
        age_hours = max(0.0, _hours_between(evaluated_at, event_time))

        prior_values = history.setdefault(device_id, [])
        rows.append(
            {
                "seq_id": observation["seq_id"],
                "device_id": device_id,
                "gateway_id": gateway_id,
                "group": group_for(device_id),
                "value": value,
                "event_time": event_time,
                "arrival_time": arrival_time,
                "age_hours": age_hours,
                "range_ok": range_ok(value),
                "stuck": _stuck(value, prior_values, settings),
                "spike": _spike(value, prior_values, settings),
                "drift": _drift(prior_values, settings),
                "stale": age_hours > settings.STALE_HOURS,
                "delay": _hours_between(arrival_time, event_time) > settings.DELAY_HOURS,
                "imputed": bool(observation.get("imputed", False)),
                "residual_ok": bool(observation.get("residual_ok", True)),
                "calibration_ok": bool(observation.get("calibration_ok", True)),
            }
        )
        if value is not None:
            prior_values.append(value)

    return rows


__all__ = ["qc_series", "range_ok"]
