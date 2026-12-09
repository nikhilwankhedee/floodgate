"""S8 B.2: fault injection must not fabricate anchor values on missing hours."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.contracts import FaultManifest
from src.config import load_manifest

IST = timezone(timedelta(hours=5, minutes=30))
START = datetime(2024, 9, 17, 0, 0, tzinfo=IST)
ANCHOR = "cwc-subarnarekha-rajghat"
MANIFEST = "manifests/compound_003.json"


def _records() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for hour in range(96):
        rows.append(
            {
                "seq_id": hour + 1,
                "device_id": ANCHOR,
                "gateway_id": "gw-primary-01",
                "variable": "stage",
                "unit": "m",
                "value": 5.0 if hour < 20 else None,
                "event_time": (START + timedelta(hours=hour)).isoformat(),
                "arrival_time": (START + timedelta(hours=hour + 1)).isoformat(),
                "ingest_time": (START + timedelta(hours=hour + 1)).isoformat(),
                "clock_quality": "GOOD",
            }
        )
    return rows


def test_injector_drift_on_present_hours_only() -> None:
    from src.faults.injector import apply_manifest

    manifest = FaultManifest.model_validate(load_manifest(MANIFEST))
    rows = _records()
    after, _events = apply_manifest(rows, manifest)

    assert len(after) == len(rows)
    for original, injected in zip(rows, after):
        moment = datetime.fromisoformat(str(original["event_time"]))
        hours = (moment - START).total_seconds() / 3600.0
        if original["value"] is None:
            assert injected["value"] is None
        else:
            expected = float(original["value"]) - 0.03 * hours
            assert abs(float(injected["value"]) - expected) < 1e-9


def test_injector_does_not_fabricate_anchor_on_unknown_hours() -> None:
    from src.faults.injector import MISSING_POLICY, apply_manifest

    assert MISSING_POLICY == "PRESERVE_FOR_VALUE_FAULTS"
    manifest = FaultManifest.model_validate(load_manifest(MANIFEST))
    after, _events = apply_manifest(_records(), manifest)

    missing = [
        row for row in after if row["value"] is None
    ]
    assert len(missing) == 76
    assert all("imputed" not in row for row in missing)
