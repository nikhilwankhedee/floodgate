"""Shared ICD-4 AlertRecord construction for Arm 1 and Arm 2.

The record shape is frozen by ``src/contracts.py``; this helper only fills it.
Alert IDs are seeded and deterministic so replay stays byte-identical.
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from src.contracts import (
    AlertReason,
    AlertRecord,
    EvidenceSnapshot,
    ForecastRecord,
)
from src.determinism import seeded_uuid4

MAP_VERSION = "map-stub-v1"
_ALERT_SEED = 20261208


def build_alert(
    *,
    forecast: ForecastRecord,
    action: str,
    reason: AlertReason,
    supporting_sensors: Sequence[str],
    ess: float,
    map_version: str = MAP_VERSION,
) -> AlertRecord:
    alert_id = seeded_uuid4(_ALERT_SEED, forecast.horizon_steps)
    return AlertRecord(
        alert_id=alert_id,
        seq_range=(0, 0),
        action=action,  # type: ignore[arg-type]
        reason=reason,
        supporting_sensors=list(supporting_sensors),
        map_version=map_version,
        issued_at=forecast.issue_time,
        evidence_snapshot=EvidenceSnapshot(
            ess=float(ess),
            ess_terms=forecast.ess_terms,
            U=forecast.upper_bound_U,
            y_hat=float(forecast.y_hat),
        ),
        hard_rule_fired=False,
        ack_state="PENDING" if action == "WARNING" else "NONE",
    )


__all__ = ["MAP_VERSION", "build_alert"]
