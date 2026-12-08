"""M2: Arm 0 features never leak future data and never turn missing into zero."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

ROOT_TIME = datetime(2026, 6, 15, tzinfo=timezone.utc)


def _row(seq: int, value: float | None, offset_minutes: int = 0) -> dict:
    event = ROOT_TIME + timedelta(minutes=5 * seq)
    arrival = event + timedelta(minutes=offset_minutes)
    return {
        "seq_id": seq,
        "device_id": "cwc-subarnarekha-rajghat",
        "source_version": "test-v1",
        "variable": "stage",
        "unit": "m",
        "value": value,
        "event_time": event.isoformat(),
        "arrival_time": arrival.isoformat(),
        "ingest_time": arrival.isoformat(),
        "clock_quality": "GOOD",
        "schema_version": "1.0",
    }


def test_feature_rows_are_ordered_and_leak_free() -> None:
    from src.forecast.features import build_feature_rows

    records = [
        _row(1, 9.0),
        _row(2, 9.2),
        _row(3, None),
        _row(4, 9.5),
    ]
    rows = build_feature_rows(records=records)
    assert len(rows) == 4
    assert all(row.event_time <= row.issue_time for row in rows)
    assert rows[2].current_stage is None and rows[2].missing is True
    assert rows[3].previous_stage == 9.2, "missing row is skipped, not zero-filled"
    assert rows[3].delta is not None and rows[3].delta > 0


def test_malformed_arrival_is_clamped_to_event_time() -> None:
    from src.forecast.features import build_feature_rows

    rows = build_feature_rows(records=[_row(1, 9.0, offset_minutes=-10)])
    assert rows[0].event_time == rows[0].issue_time


def test_missing_values_never_become_zero() -> None:
    from src.forecast.features import build_feature_rows

    rows = build_feature_rows(records=[_row(1, None), _row(2, 0.0)])
    assert rows[0].current_stage is None
    assert rows[1].current_stage is None, "0.0 is the ADR-0001 sentinel, not stage 0"
