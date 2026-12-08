"""Fail-safe alerting service: log-first, alarm-second.

The hard-rule evaluation itself lives in :mod:`src.failsafe.rule` and has no
forecast dependency.  This service is the side-effecting half used by the alert
path; it still does not import ``src.forecast``.
"""

from __future__ import annotations

import uuid
from typing import Any

from src.alarm.base import Alarm, AlarmResult
from src.contracts import AlertReason, AlertRecord, ESSTerms, EvidenceSnapshot
from src.failsafe.rule import HardRuleResult

MAP_VERSION = "map-stub-v1"


def build_alert_record(
    *,
    result: HardRuleResult,
    alert_id: uuid.UUID,
    device_id: str,
    seq_start: int,
    seq_end: int,
    issued_at: Any,
    action: str | None = None,
    reason: AlertReason = AlertReason.HARD_RULE_TRIGGERED,
    supporting_sensors: list[str] | None = None,
) -> AlertRecord:
    """Build an ICD-4 record for the current Arm 0 cycle."""

    if action is None:
        action = "EMERGENCY" if result.stage_hit and not result.rise_hit else "WARNING"
    return AlertRecord(
        alert_id=alert_id,
        seq_range=(int(seq_start), int(seq_end)),
        action=action,  # type: ignore[arg-type]
        reason=reason,
        supporting_sensors=(
            [device_id] if supporting_sensors is None else list(supporting_sensors)
        ),
        map_version=MAP_VERSION,
        issued_at=issued_at,
        evidence_snapshot=EvidenceSnapshot(
            ess=0.0,
            ess_terms=ESSTerms(coverage=0.0, freshness=0.0, health=0.0, independence=0.0),
            U=None,
            y_hat=float(result.stage_m) if result.stage_m is not None else 0.0,
        ),
        hard_rule_fired=bool(result.triggered),
        ack_state="PENDING" if result.triggered else "NONE",
    )


def log_first_then_alarm(
    *,
    store: Any,
    alarm: Alarm,
    alert: AlertRecord,
    alarm_log: Any | None = None,
) -> AlarmResult:
    """Append the alert to the store, then trigger the alarm (never the reverse)."""

    store.append_alert(alert)
    result = alarm.trigger(alert)
    if alarm_log is not None:
        alarm_log.append(
            {
                "event": "ALARM_RESULT",
                "alert_id": str(alert.alert_id),
                "status": result.status,
                "alarm": result.alarm,
                "detail": result.detail,
                "issued_at": alert.issued_at.isoformat(),
            }
        )
    return result


__all__ = ["MAP_VERSION", "build_alert_record", "log_first_then_alarm"]
