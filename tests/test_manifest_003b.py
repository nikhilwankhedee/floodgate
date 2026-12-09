"""S9 A.1: compound_003b is a stronger-drift companion to compound_003.

compound_003's -0.03 m/h anchor drift is below the ADR-0016 normalized
tolerance (0.005/hr), so it does not exercise the consistency gate.
compound_003b pushes the anchor at -0.15 m/h, which normalizes to 0.01587/hr
against the 9.45 m Rajghat band, and is expected to fire the gate on the real
injected replay.

The fixture rows carry no ``gateway_id``, so the production reliability layer
groups every station into one empty gateway and the common-mode hard switch
becomes CONFIRMED for all groups. That is orthogonal to the drift/tolerance
question this test isolates; the witness records here are therefore explicit
availability/trust/CLEAR records, as in the A.2 Ghatsila test.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from src.contracts import ReliabilityRecord, TrustTerms
from src.ess.constants import CONSISTENCY_TOLERANCE, CONSISTENCY_WINDOW_HOURS

ROOT_ANCHOR = "cwc-subarnarekha-rajghat"
JAMSHOLAGHAT = "cwc-subarnarekha-jamsholaghat"
ANCHOR_THRESHOLD = 9.45
MANIFEST = "manifests/compound_003b.json"
FIXTURE = "tests/fixtures/compound_replay.jsonl"


def _parse(value: object) -> datetime:
    moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError(f"timestamp has no offset: {value!r}")
    return moment


def _floor_hour(moment: datetime) -> datetime:
    return moment.replace(minute=0, second=0, microsecond=0)


def _clear_record(seq_id: int) -> ReliabilityRecord:
    return ReliabilityRecord(
        seq_id=seq_id,
        trust=1.0,
        trust_terms=TrustTerms(
            freshness=1.0,
            range_ok=True,
            stuck=False,
            residual_ok=True,
            calibration_ok=True,
        ),
        availability_mask=True,
        age_seconds_monotonic=0.0,
        imputed=False,
        stale=False,
        common_mode_state="CLEAR",
    )


def _history(
    prefix: list[dict[str, object]], moment: datetime, window_hours: int
) -> dict[str, list[float | None]]:
    by_device: dict[str, dict[datetime, float | None]] = {}
    for record in prefix:
        hour = _floor_hour(_parse(record["event_time"]))
        raw = record.get("value")
        by_device.setdefault(str(record["device_id"]), {})[hour] = (
            None if raw is None else float(raw)
        )
    target = _floor_hour(moment)
    hours = [target - timedelta(hours=offset) for offset in range(window_hours, -1, -1)]
    return {device: [values.get(hour) for hour in hours] for device, values in by_device.items()}


def _consistency_zero_hours() -> tuple[int, int]:
    from src.config import load_manifest
    from src.contracts import FaultManifest
    from src.ess.consistency import cross_sensor_consistency
    from src.faults import apply_manifest
    from src.ingest.replay_reader import read_records

    manifest = FaultManifest.model_validate(load_manifest(MANIFEST))
    injected, _events = apply_manifest(read_records(FIXTURE), manifest)
    ordered = sorted(injected, key=lambda record: _parse(record["event_time"]))
    anchor_moments = sorted(
        {
            _parse(record["event_time"])
            for record in injected
            if record["device_id"] == ROOT_ANCHOR and record.get("value") is not None
        }
    )

    cursor = 0
    prefix: list[dict[str, object]] = []
    zeros = 0
    for moment in anchor_moments:
        while cursor < len(ordered) and _parse(ordered[cursor]["event_time"]) <= moment:
            prefix.append(ordered[cursor])
            cursor += 1
        stage_history = _history(prefix, moment, CONSISTENCY_WINDOW_HOURS)
        if ROOT_ANCHOR not in stage_history or JAMSHOLAGHAT not in stage_history:
            continue
        records = {ROOT_ANCHOR: _clear_record(1), JAMSHOLAGHAT: _clear_record(2)}
        group_map = {ROOT_ANCHOR: "PRIMARY", JAMSHOLAGHAT: "REDUNDANT"}
        value = cross_sensor_consistency(
            records,
            stage_history,
            group_map,
            window_hours=CONSISTENCY_WINDOW_HOURS,
            tolerance=CONSISTENCY_TOLERANCE,
        )
        if value == 0.0:
            zeros += 1
    return zeros, len(anchor_moments)


def test_003b_validates_against_schema() -> None:
    from src.config import load_manifest
    from src.contracts import FaultManifest

    manifest = FaultManifest.model_validate(load_manifest(MANIFEST))
    assert manifest.manifest_id == "compound_003b"
    assert manifest.seed == 4209
    assert manifest.rain_scenario == "heavy_cached"
    assert manifest.data_version.endswith("@2026-12-07")
    by_type = {fault.type.value: fault for fault in manifest.faults}
    assert set(by_type) == {"drift_bias", "correlated_gateway", "stale_hold"}
    assert by_type["drift_bias"].params["slope_per_hr"] == -0.15


def test_003b_drift_magnitude_exceeds_consistency_tolerance() -> None:
    normalized = 0.15 / ANCHOR_THRESHOLD
    assert normalized == pytest.approx(0.015873015873015872)
    assert normalized > CONSISTENCY_TOLERANCE


def test_003b_consistency_fires_on_real_fixture() -> None:
    zeros, total = _consistency_zero_hours()
    print(f"consistency zero hours = {zeros} of {total} valid anchor hours")
    assert zeros >= 1
