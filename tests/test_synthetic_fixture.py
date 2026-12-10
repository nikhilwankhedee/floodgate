"""ADR-0022: the synthetic non-degenerate fixture.

The fixture is fully faulted at generation time.  ``value`` is the observed
stream; ``truth_value`` is the clean base series used for labels (null on the
declared primary dropout window).
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "synthetic_dense.jsonl"

PRIMARY = "synth-primary"
UPSTREAM = ("synth-upstream-01", "synth-upstream-02")
WITNESSES = ("synth-redundant-01", "synth-redundant-02", "synth-upstream-03")


def _rows() -> list[dict]:
    return [
        json.loads(line)
        for line in FIXTURE.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _hour(row: dict) -> int:
    moment = datetime.fromisoformat(row["event_time"])
    start = datetime.fromisoformat("2025-06-01T00:00:00+05:30")
    return int((moment - start).total_seconds() // 3600)


def _by_device_hour() -> dict[tuple[str, int], dict]:
    return {(row["device_id"], _hour(row)): row for row in _rows()}


def test_row_count() -> None:
    rows = _rows()
    assert len(rows) == 576
    assert len({row["device_id"] for row in rows}) == 6
    assert {_hour(row) for row in rows} == set(range(96))


def test_primary_null_window() -> None:
    by_key = _by_device_hour()
    null_hours = {
        hour for hour in range(96) if by_key[(PRIMARY, hour)]["value"] is None
    }
    assert null_hours == set(range(30, 37))
    assert len(null_hours) == 7
    for hour in range(96):
        if hour in null_hours:
            continue
        assert by_key[(PRIMARY, hour)]["value"] is not None


def test_primary_drift_window() -> None:
    by_key = _by_device_hour()
    for hour in range(24, 30):
        row = by_key[(PRIMARY, hour)]
        # -1.5 m start offset then -0.15 m/h, exactly as declared in the manifest.
        expected = float(row["truth_value"]) - 1.5 - 0.15 * (hour - 24)
        assert abs(float(row["value"]) - expected) <= 0.01, (hour, row["value"], expected)
        # A.0: the drifted anchor reads roughly 1.5-2.5 m low.
        shortfall = float(row["truth_value"]) - float(row["value"])
        assert 1.5 <= shortfall <= 2.5, (hour, shortfall)


def test_upstream_gateway_outage_window() -> None:
    by_key = _by_device_hour()
    for device_id in UPSTREAM:
        null_hours = {
            hour for hour in range(96) if by_key[(device_id, hour)]["value"] is None
        }
        assert null_hours == set(range(28, 39)), (device_id, sorted(null_hours))
        for hour in range(96):
            if hour in null_hours:
                continue
            assert by_key[(device_id, hour)]["value"] is not None


def test_redundant_01_noise_window() -> None:
    by_key = _by_device_hour()
    device = "synth-redundant-01"
    # Outside the declared window the value is the clean base (+ ripple after
    # hour 50, but this window is before the recession tail).
    for hour in range(96):
        if 28 <= hour <= 32:
            continue
        if hour >= 50:
            continue
        assert by_key[(device, hour)]["value"] == by_key[(device, hour)]["truth_value"]
    differences = [
        abs(float(by_key[(device, hour)]["value"]) - float(by_key[(device, hour)]["truth_value"]))
        for hour in range(28, 33)
    ]
    assert max(differences) > 0.005, differences


def test_witnesses_present_in_null_window() -> None:
    by_key = _by_device_hour()
    for device_id in WITNESSES:
        for hour in range(30, 37):
            assert by_key[(device_id, hour)]["value"] is not None, (device_id, hour)


def test_gateway_mapping() -> None:
    gateways: dict[str, set[str]] = {}
    for row in _rows():
        gateways.setdefault(row["device_id"], set()).add(row["gateway_id"])

    assert gateways["synth-upstream-01"] == {"gw-up-01"}
    assert gateways["synth-upstream-02"] == {"gw-up-01"}

    others = [
        device for device in gateways if device not in {"synth-upstream-01", "synth-upstream-02"}
    ]
    other_gateways = [next(iter(gateways[device])) for device in others]
    assert len(set(other_gateways)) == len(others), gateways
    assert "gw-up-01" not in other_gateways
