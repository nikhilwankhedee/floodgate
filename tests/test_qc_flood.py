"""T-QC-FLOOD-01: QC must not flag a clean, real flood rise.

VERIFICATION.md: clean synthetic flood rise (no faults). Pass = zero QC
false-flags on the rise. Flagging the real flood as a fault is a release blocker.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
START = datetime(2024, 9, 17, 0, 0, tzinfo=IST)

ANCHOR = "cwc-subarnarekha-rajghat"


def _series() -> list[dict[str, object]]:
    """24 hours, monotone +0.15 m/h, no gaps, no faults, fresh arrivals."""

    observations: list[dict[str, object]] = []
    for hour in range(24):
        observations.append(
            {
                "seq_id": hour + 1,
                "device_id": ANCHOR,
                "gateway_id": "gw-primary-01",
                "value": 6.0 + 0.15 * hour,
                "event_time": START + timedelta(hours=hour),
                "arrival_time": START + timedelta(hours=hour),
            }
        )
    return observations


def test_clean_flood_rise_has_no_false_qc_flags() -> None:
    from src.reliability.qc import qc_series

    rows = qc_series(_series())
    assert len(rows) == 24
    for row in rows:
        assert row["range_ok"] is True
        assert row["stuck"] is False
        assert row["spike"] is False
        assert row["drift"] is False
        assert row["stale"] is False


def test_clean_flood_rise_trust_above_min() -> None:
    from src.reliability.constants import DEFAULT_CONSTANTS
    from src.reliability.service import evaluate

    records, _independence_map, _common_mode_map = evaluate(_series())
    assert all(record.trust >= DEFAULT_CONSTANTS.TRUST_MIN for record in records)
    assert all(record.availability_mask for record in records)
