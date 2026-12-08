"""M3: hard rule independence, alarm honesty, and log-first ordering."""

from __future__ import annotations

from datetime import datetime, timezone

from src.contracts import AlertReason, AlertRecord, ESSTerms, EvidenceSnapshot
from src.failsafe import evaluate_hard_rule


def test_missing_stage_cannot_fire() -> None:
    result = evaluate_hard_rule(
        stage_m=None,
        rate_of_rise_m_per_h=None,
        stage_threshold_m=9.45,
        rise_threshold_m_per_h=0.30,
    )
    assert result.triggered is False
    assert result.buzzer is False
    assert result.reason == "HARD_RULE_NO_EVIDENCE"


def test_rate_of_rise_alone_fires() -> None:
    result = evaluate_hard_rule(
        stage_m=9.0,
        rate_of_rise_m_per_h=0.31,
        stage_threshold_m=9.45,
        rise_threshold_m_per_h=0.30,
    )
    assert result.triggered is True and result.rise_hit is True


def test_usb_alarm_reports_failure_not_success() -> None:
    from src.alarm import ALARM_FAILED, UsbAlarm

    result = UsbAlarm().trigger({"alert_id": "x"})
    assert result.status == ALARM_FAILED
    assert result.ok is False


def test_alert_is_logged_before_alarm_fires() -> None:
    from src.alarm import NullAlarm
    from src.failsafe.service import log_first_then_alarm

    class Recorder:
        def __init__(self) -> None:
            self.records: list[object] = []

        def append_alert(self, record: object) -> None:
            self.records.append(record)

    class OrderCheckingAlarm(NullAlarm):
        def trigger(self, alert):  # type: ignore[no-untyped-def]
            assert store.records, "alarm fired before the alert was durable"
            return super().trigger(alert)

    store = Recorder()
    alert = AlertRecord(
        alert_id="00000000-0000-4000-8000-000000000002",
        seq_range=(1, 1),
        action="WARNING",
        reason=AlertReason.HARD_RULE_TRIGGERED,
        supporting_sensors=["cwc-subarnarekha-rajghat"],
        map_version="map-stub-v1",
        issued_at=datetime(2026, 6, 15, tzinfo=timezone.utc),
        evidence_snapshot=EvidenceSnapshot(
            ess=0.0,
            ess_terms=ESSTerms(coverage=0.0, freshness=0.0, health=0.0, independence=0.0),
            U=None,
            y_hat=9.6,
        ),
        hard_rule_fired=True,
        ack_state="PENDING",
    )
    result = log_first_then_alarm(store=store, alarm=OrderCheckingAlarm(), alert=alert)
    assert result.ok
    assert len(store.records) == 1
