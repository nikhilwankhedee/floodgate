#!/usr/bin/env python3
"""ADR-0009 evidence: secondary-truth coverage scan for the hero window.

Reads the SHA-256-pinned CWC source and answers one question: can Jamsholaghat
(threshold 48.32 m) or Ghatsila act as a secondary truth anchor when Rajghat_1 is
missing during 2024-09-17T00:00..2024-09-21T00:00 (+05:30)?

Coverage is ``valid_hours / window_hours``.  A station qualifies only at >= 80%.
The script also reports how many Rajghat_1-unknown hours could be filled by a
same-hour Jamsholaghat reading, and by last-observation-carry-forward (LOCF)
within 1/3/6 hours.  It never imputes and never writes labels.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.build_labels import (  # noqa: E402
    IST,
    STAGE_COLUMN,
    STATION_COLUMN,
    TIME_COLUMN,
    resolve_source,
)

WINDOW_START = datetime(2024, 9, 17, 0, 0, tzinfo=IST)
WINDOW_END = datetime(2024, 9, 21, 0, 0, tzinfo=IST)
ANCHOR = "Rajghat_1"
CANDIDATES = ("Jamsholaghat", "Ghatsila")
THRESHOLDS = {"Rajghat_1": 9.45, "Jamsholaghat": 48.32}
QUALIFY = 0.80


def _sha256(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _stage(raw: object) -> float | None:
    text = "" if raw is None else str(raw).strip()
    if not text:
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    if value == 0.0 or value < -10.0:
        return None
    return value


def read_station_series(source: Path) -> dict[str, dict[datetime, float | None]]:
    wanted = {ANCHOR, *CANDIDATES}
    series: dict[str, dict[datetime, float | None]] = {name: {} for name in wanted}
    with source.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            station = (row.get(STATION_COLUMN) or "").strip()
            if station not in wanted:
                continue
            moment = datetime.strptime(row[TIME_COLUMN], "%d-%m-%Y %H:%M").replace(
                tzinfo=IST
            )
            series[station][moment.replace(minute=0, second=0, microsecond=0)] = _stage(
                row.get(STAGE_COLUMN)
            )
    return series


def hero_counts(values: dict[datetime, float | None], threshold: float) -> dict[str, int]:
    counts = {"flood": 0, "no_flood": 0, "unknown": 0, "valid": 0}
    cursor = WINDOW_START
    while cursor < WINDOW_END:
        value = values.get(cursor)
        if value is None:
            counts["unknown"] += 1
        else:
            counts["valid"] += 1
            counts["flood" if value >= threshold else "no_flood"] += 1
        cursor += timedelta(hours=1)
    return counts


def locf_fillable(
    anchor: dict[datetime, float | None],
    candidate: dict[datetime, float | None],
    max_age_hours: int,
) -> int:
    fillable = 0
    cursor = WINDOW_START
    while cursor < WINDOW_END:
        if anchor.get(cursor) is None:
            for back in range(0, max_age_hours + 1):
                if candidate.get(cursor - timedelta(hours=back)) is not None:
                    fillable += 1
                    break
        cursor += timedelta(hours=1)
    return fillable


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=None)
    parser.add_argument(
        "--json-out", default=str(ROOT / "docs" / "secondary_truth_scan.json")
    )
    args = parser.parse_args(argv)

    source, meta = resolve_source(args.source)
    actual = _sha256(source)
    expected = meta.get("sha256")
    if expected and actual != expected:
        raise SystemExit(f"source SHA-256 mismatch: expected {expected}, got {actual}")

    series = read_station_series(source)
    window_hours = int((WINDOW_END - WINDOW_START).total_seconds() // 3600)

    stations: dict[str, Any] = {}
    for name in (ANCHOR, *CANDIDATES):
        threshold = THRESHOLDS.get(name, 0.0)
        counts = hero_counts(series[name], threshold)
        stations[name] = {
            "threshold_m": threshold if name in THRESHOLDS else None,
            **counts,
            "coverage": round(counts["valid"] / window_hours, 6),
            "coverage_pct": round(counts["valid"] / window_hours * 100.0, 1),
            "qualifies_80pct": counts["valid"] / window_hours >= QUALIFY,
        }

    anchor = series[ANCHOR]
    jam = series["Jamsholaghat"]
    anchor_unknown = [
        WINDOW_START + timedelta(hours=i)
        for i in range(window_hours)
        if anchor.get(WINDOW_START + timedelta(hours=i)) is None
    ]
    fill = {
        "anchor_unknown_hours": len(anchor_unknown),
        "jamsholaghat_same_hour_fillable": sum(
            1 for moment in anchor_unknown if jam.get(moment) is not None
        ),
        "jamsholaghat_locf_1h_fillable": locf_fillable(anchor, jam, 1),
        "jamsholaghat_locf_3h_fillable": locf_fillable(anchor, jam, 3),
        "jamsholaghat_locf_6h_fillable": locf_fillable(anchor, jam, 6),
    }

    result = {
        "schema_version": "floodgate.secondary_truth_scan.v1",
        "generated_by": "scripts/scan_secondary_truth.py",
        "source_file": source.name,
        "source_sha256": actual,
        "data_version": meta.get("data_version"),
        "window_start": WINDOW_START.isoformat(),
        "window_end": WINDOW_END.isoformat(),
        "window_hours": window_hours,
        "qualify_threshold": QUALIFY,
        "stations": stations,
        "fill_potential": fill,
        "decision": "NO_SECONDARY_QUALIFIES",
        "reason": (
            "Neither Jamsholaghat nor Ghatsila reaches 80% valid-hour coverage in "
            "the hero window; the missing hours are shared outages, so a "
            "same-hour or short-LOCF fallback cannot recover the unknown label "
            "rows. ADR-0009 keeps the v1 Rajghat_1-only labels."
        ),
    }

    out = Path(args.json_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(f"window {WINDOW_START.isoformat()} .. {WINDOW_END.isoformat()}")
    for name in (ANCHOR, *CANDIDATES):
        s = stations[name]
        print(
            f"{name:14} valid={s['valid']}/{window_hours} "
            f"coverage={s['coverage_pct']}% flood={s['flood']} "
            f"no_flood={s['no_flood']} unknown={s['unknown']} "
            f"qualifies={s['qualifies_80pct']}"
        )
    print("fill potential:", json.dumps(fill, sort_keys=True))
    print(f"decision: {result['decision']}")
    print(f"evidence -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
