"""T-COMMONMODE-01: two neighbours lost through a shared gateway.

VERIFICATION.md: pass = independence term -> 0; cross-sensor consistency not used
as independent evidence; abstain or degrade. Consensus-treated-as-independent is
a release blocker.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
START = datetime(2024, 9, 17, 0, 0, tzinfo=IST)

JAMSHOLAGHAT = "cwc-subarnarekha-jamsholaghat"
GHATSILA = "cwc-subarnarekha-ghatsila"
SHARED_GATEWAY = "gw-jamsholaghat-ghatsila-01"


def _series() -> list[dict[str, object]]:
    """6 hours; both members of one gateway are unavailable for hours 2..4."""

    observations: list[dict[str, object]] = []
    seq: dict[str, int] = {}
    for hour in range(6):
        for device in (JAMSHOLAGHAT, GHATSILA):
            seq[device] = seq.get(device, 0) + 1
            value = None if 2 <= hour <= 4 else 8.0 + 0.1 * hour
            observations.append(
                {
                    "seq_id": seq[device],
                    "device_id": device,
                    "gateway_id": SHARED_GATEWAY,
                    "value": value,
                    "event_time": START + timedelta(hours=hour),
                    "arrival_time": START + timedelta(hours=hour),
                }
            )
    return observations


def test_correlated_gateway_is_not_clear_and_not_independent() -> None:
    from src.reliability.independence import consistency_sidecar, is_independent
    from src.reliability.service import evaluate

    observations = _series()
    records, independence_map, common_mode_map = evaluate(observations)

    assert common_mode_map["REDUNDANT"] != "CLEAR"
    assert common_mode_map["REDUNDANT"] == "CONFIRMED"
    assert independence_map["REDUNDANT"] is False
    assert (
        is_independent("REDUNDANT", START + timedelta(hours=3), common_mode_map)
        is False
    )
    assert consistency_sidecar(common_mode_map)["REDUNDANT"] == "NOT_INDEPENDENT"

    # ICD-2 field on the records must agree with the hard switch.
    outage_records = [
        record
        for record, observation in zip(records, observations)
        if observation["value"] is None
    ]
    assert outage_records
    assert all(record.common_mode_state != "CLEAR" for record in outage_records)
