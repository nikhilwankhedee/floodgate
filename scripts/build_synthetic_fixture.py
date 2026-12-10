#!/usr/bin/env python3
"""Build the ADR-0022 synthetic non-degenerate fixture.

The fixture is fully faulted at generation time.  It is *not* meant to be fed
through the fault injector again; ``manifests/synthetic_001.json`` is the
declarative record of the same faults for provenance.

Rows carry ``truth_value`` in addition to ``value``.  ``value`` is the observed
(faulted) stream.  ``truth_value`` is the generator's clean base series, with a
null on the declared primary dropout window so those hours are honestly
``unknown`` truth.  This keeps the frozen label rule intact: the drift never
corrupts the truth labels.

Run:
    python scripts/build_synthetic_fixture.py
"""

from __future__ import annotations

import argparse
import json
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "tests" / "fixtures" / "synthetic_dense.jsonl"

START = datetime.fromisoformat("2025-06-01T00:00:00+05:30")
HOURS = 96
DATA_VERSION = "synthetic-2025-06-01@2026-12-10"
MANIFEST_SEED = 5001

# ADR-0022 roles and gateways.  upstream-01/02 share gw-up-01 so the outage is a
# real common-mode event; every other station has a unique gateway.
STATIONS: tuple[tuple[str, str], ...] = (
    ("synth-primary", "gw-up-03"),
    ("synth-redundant-01", "gw-down-01"),
    ("synth-redundant-02", "gw-down-02"),
    ("synth-upstream-01", "gw-up-01"),
    ("synth-upstream-02", "gw-up-01"),
    ("synth-upstream-03", "gw-up-02"),
)

PEAK_M = 10.5
BASE_M = 8.0
RECESSION_M = 8.5
PEAK_HOUR = 26
RECESSION_END_HOUR = 50

PRIMARY_DRIFT_START = 24
PRIMARY_DRIFT_END = 29  # inclusive
# A.0 says the drifted anchor "reads ~1.5-2.5 m low".  A bare -0.15 m/h slope
# from h24 only reaches 0.15-0.90 m and cannot satisfy the A.2 Condition 4 gate
# (Arm 1 NO_WARNING on >=4 drift hours while the hard rule sees a high stage).
# The declared fault is therefore a -1.5 m bias plus the -0.15 m/h slope, i.e.
# the manifest's start_offset = -1.5.
PRIMARY_DRIFT_SLOPE = -0.15  # m/h
PRIMARY_DRIFT_START_OFFSET = -1.5  # m
PRIMARY_NULL_START = 30
PRIMARY_NULL_END = 36  # inclusive
UPSTREAM_OUTAGE_START = 28
UPSTREAM_OUTAGE_END = 38  # inclusive
NOISE_START = 28
NOISE_END = 32  # inclusive
NOISE_SIGMA = 0.05
# A 5 mm deterministic diurnal ripple only after the recession ends.  It keeps a
# physically flat tail from being misread as a stuck sensor (the fixture tests
# evidence sufficiency, not stuck detection).
RIPPLE_AMPLITUDE_M = 0.005


def base_stage(hour: int) -> float:
    """Smooth clean base series, 8.0 -> 10.5 (h26) -> 8.5 (h50) -> flat."""

    if hour <= PEAK_HOUR:
        return BASE_M + (PEAK_M - BASE_M) * (hour / PEAK_HOUR)
    if hour <= RECESSION_END_HOUR:
        return PEAK_M - (PEAK_M - RECESSION_M) * (
            (hour - PEAK_HOUR) / (RECESSION_END_HOUR - PEAK_HOUR)
        )
    return RECESSION_M


def ripple(hour: int, station_index: int) -> float:
    if hour < RECESSION_END_HOUR:
        return 0.0
    return RIPPLE_AMPLITUDE_M * math.sin(
        2.0 * math.pi * hour / 24.0 + station_index * 0.7
    )


def observed_stage(device_id: str, hour: int, station_index: int, noise: dict[int, float]) -> float | None:
    """Observed (faulted) value for one station-hour."""

    if device_id == "synth-primary":
        if PRIMARY_NULL_START <= hour <= PRIMARY_NULL_END:
            return None
        if PRIMARY_DRIFT_START <= hour <= PRIMARY_DRIFT_END:
            return (
                base_stage(hour)
                + PRIMARY_DRIFT_START_OFFSET
                + PRIMARY_DRIFT_SLOPE * (hour - PRIMARY_DRIFT_START)
            )
        return base_stage(hour) + ripple(hour, station_index)

    if device_id in {"synth-upstream-01", "synth-upstream-02"}:
        if UPSTREAM_OUTAGE_START <= hour <= UPSTREAM_OUTAGE_END:
            return None
        return base_stage(hour) + ripple(hour, station_index)

    if device_id == "synth-redundant-01":
        if NOISE_START <= hour <= NOISE_END:
            return base_stage(hour) + noise[hour]
        return base_stage(hour) + ripple(hour, station_index)

    # synth-redundant-02 and synth-upstream-03 are clean throughout.
    return base_stage(hour) + ripple(hour, station_index)


def build_rows() -> list[dict[str, object]]:
    rng = random.Random(MANIFEST_SEED + 3)  # manifest fault index 3 = noise
    noise = {hour: rng.gauss(0.0, NOISE_SIGMA) for hour in range(HOURS)}

    rows: list[dict[str, object]] = []
    for station_index, (device_id, gateway_id) in enumerate(STATIONS):
        for hour in range(HOURS):
            event_time = START + timedelta(hours=hour)
            arrival_time = event_time + timedelta(seconds=30)
            truth_value: float | None = base_stage(hour)
            if device_id == "synth-primary" and PRIMARY_NULL_START <= hour <= PRIMARY_NULL_END:
                truth_value = None
            rows.append(
                {
                    "seq_id": hour + 1,
                    "device_id": device_id,
                    "gateway_id": gateway_id,
                    "variable": "stage",
                    "unit": "m",
                    "value": observed_stage(device_id, hour, station_index, noise),
                    "truth_value": truth_value,
                    "event_time": event_time.isoformat(),
                    "arrival_time": arrival_time.isoformat(),
                    "ingest_time": arrival_time.isoformat(),
                    "quality": "GOOD",
                    "clock_quality": "GOOD",
                    "source_version": DATA_VERSION,
                    "schema_version": "1.0",
                }
            )
    rows.sort(key=lambda row: (str(row["event_time"]), str(row["device_id"])))
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build tests/fixtures/synthetic_dense.jsonl")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args(argv)

    rows = build_rows()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, separators=(",", ":"), sort_keys=True) + "\n")

    null_primary = sum(
        1
        for row in rows
        if row["device_id"] == "synth-primary" and row["value"] is None
    )
    print(
        json.dumps(
            {
                "out": str(out),
                "rows": len(rows),
                "stations": len(STATIONS),
                "hours": HOURS,
                "primary_null_rows": null_primary,
                "data_version": DATA_VERSION,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
