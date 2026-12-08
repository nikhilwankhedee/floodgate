#!/usr/bin/env python3
"""Regenerate the derived P1 replay fixtures from the frozen CWC source.

Outputs:

* ``tests/fixtures/compound_replay.jsonl`` — hourly replay for the ADR-0007
  hero window (2024-09-17T00:00 .. 2024-09-21T00:00, +05:30), seven stations,
  one row per station-hour with ``value=null`` where the source has no reading.
* ``tests/fixtures/rajghat_1_stage.jsonl`` — the full verified Rajghat_1 stage
  series used by the ADR-0002 C-5 episode test.

Both are derived from the public source recorded in ``data/manifest.json``.  The
script never downloads; pass ``--source`` or populate ``data/cache/``.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.build_labels import IST, STAGE_COLUMN, STATION_COLUMN, TIME_COLUMN  # noqa: E402
from src.config import (  # noqa: E402
    HERO_STATIONS,
    HERO_WINDOW_END,
    HERO_WINDOW_START,
    STATION_DEVICE_IDS,
)


def _read_rows(source: Path) -> dict[tuple[str, datetime], float | None]:
    stage: dict[tuple[str, datetime], float | None] = {}
    with source.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            station = (row.get(STATION_COLUMN) or "").strip()
            if station not in STATION_DEVICE_IDS:
                continue
            raw = (row.get(STAGE_COLUMN) or "").strip()
            try:
                value: float | None = float(raw)
            except ValueError:
                value = None
            moment = datetime.strptime(row[TIME_COLUMN], "%d-%m-%Y %H:%M").replace(
                tzinfo=IST
            )
            stage[(station, moment)] = value
    return stage


def build_compound_replay(stage: dict[tuple[str, datetime], float | None], out: Path) -> int:
    # ADR-0007 half-open window; sample at :30, one row per station-hour.
    window_start = datetime.fromisoformat(HERO_WINDOW_START.replace("Z", "+00:00"))
    window_end = datetime.fromisoformat(HERO_WINDOW_END.replace("Z", "+00:00"))
    start = window_start + timedelta(minutes=30)
    end = window_end - timedelta(minutes=30)
    rows: list[dict[str, object]] = []
    for station in HERO_STATIONS:
        device_id = STATION_DEVICE_IDS[station]
        seq = 0
        moment = start
        while moment <= end:
            seq += 1
            value = stage.get((station, moment))
            arrival = (moment + timedelta(hours=1)).isoformat()
            rows.append(
                {
                    "seq_id": seq,
                    "device_id": device_id,
                    "source_version": "cwc-nwdp-2021-2025@2026-12-07",
                    "variable": "stage",
                    "unit": "m",
                    "value": value,
                    "event_time": moment.isoformat(),
                    "arrival_time": arrival,
                    "ingest_time": arrival,
                    "clock_quality": "GOOD",
                    "schema_version": "1.0",
                }
            )
            moment += timedelta(hours=1)
    rows.sort(key=lambda row: (str(row["device_id"]), str(row["event_time"])))
    with out.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, separators=(",", ":")) + "\n")
    return len(rows)


def build_rajghat_stage(
    stage: dict[tuple[str, datetime], float | None], out: Path
) -> int:
    rows = sorted(
        (moment, value)
        for (station, moment), value in stage.items()
        if station == "Rajghat_1"
    )
    with out.open("w", encoding="utf-8", newline="\n") as handle:
        for moment, value in rows:
            handle.write(
                json.dumps(
                    {"event_time": moment.isoformat(), "value": value},
                    separators=(",", ":"),
                )
                + "\n"
            )
    return len(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default=None)
    args = parser.parse_args(argv)

    from scripts.build_labels import resolve_source

    source, _meta = resolve_source(args.source)
    stage = _read_rows(source)
    fixtures = ROOT / "tests" / "fixtures"
    fixtures.mkdir(parents=True, exist_ok=True)

    count = build_compound_replay(stage, fixtures / "compound_replay.jsonl")
    rajghat = build_rajghat_stage(stage, fixtures / "rajghat_1_stage.jsonl")
    print(f"wrote {count} compound replay rows and {rajghat} Rajghat stage rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
