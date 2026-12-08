#!/usr/bin/env python3
"""Investigate the P1 hero window and rank candidate 4-7 day windows.

This script answers ADR-0007's evidence questions against the frozen CWC
source (``data/manifest.json`` SHA-256 pinned):

1. For the retired P0 window (2024-09-16T00:00 .. 2024-09-20T00:00, +05:30)
   count every missing Rajghat_1 hour by reason:

   * ``sentinel_zero``            - exact ``0.0`` (ADR-0001 missing sentinel)
   * ``sentinel_below_minus10``   - ``< -10.0 m`` (ADR-0001 invalid sentinel)
   * ``blank_cell``               - empty or non-numeric stage cell
   * ``timestamp_absent``         - no CSV row for that clock hour at all

2. Scan every 4-, 5-, 6- and 7-day day-aligned window in 2021-2025 and rank
   flood-bearing windows by ``flood_hours * anchor_coverage``.  Coverage is
   ``(flood_hours + no_flood_hours) / window_hours``; every absent or invalid
   hour is ``unknown`` and is counted, never dropped or zero-filled.

3. Report the best achievable coverage when no window reaches the 80% target.

The script is read-only with respect to the source and never downloads.  It
writes a small machine-readable evidence file (default
``docs/hero_window_scan.json``) so ADR-0007 can cite exact numbers.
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
from src.config import (  # noqa: E402
    HERO_WINDOW_END,
    HERO_WINDOW_START,
    RETIRED_HERO_WINDOW_END,
    RETIRED_HERO_WINDOW_START,
)

ANCHOR = "Rajghat_1"
WARNING_M = 9.45
COVERAGE_TARGET = 0.80
WINDOW_DAYS = (4, 5, 6, 7)
MISSING_REASONS = (
    "sentinel_zero",
    "sentinel_below_minus10",
    "blank_cell",
    "timestamp_absent",
)


def _sha256(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _floor_hour(moment: datetime) -> datetime:
    return moment.replace(minute=0, second=0, microsecond=0)


def classify_stage_cell(raw: object) -> tuple[str, float | None]:
    """Return ``(reason, value)`` for one raw Rajghat_1 stage cell.

    Mirrors ADR-0001 exactly: blank/non-numeric/``0.0``/``< -10.0`` are missing;
    every other finite number is valid, including ``0.02`` and ``-0.01``.
    """

    text = "" if raw is None else str(raw).strip()
    if text == "":
        return "blank_cell", None
    try:
        value = float(text)
    except ValueError:
        return "blank_cell", None
    if value == 0.0:
        return "sentinel_zero", None
    if value < -10.0:
        return "sentinel_below_minus10", None
    return "valid", value


def read_anchor_rows(source: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with source.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {STATION_COLUMN, TIME_COLUMN, STAGE_COLUMN}
        if not required.issubset(set(reader.fieldnames or [])):
            raise SystemExit(
                f"{source}: missing required columns {sorted(required)}"
            )
        for row in reader:
            if (row.get(STATION_COLUMN) or "").strip() != ANCHOR:
                continue
            moment = datetime.strptime(row[TIME_COLUMN], "%d-%m-%Y %H:%M").replace(
                tzinfo=IST
            )
            reason, value = classify_stage_cell(row.get(STAGE_COLUMN))
            rows.append(
                {
                    "event_time": moment,
                    "reason": reason,
                    "value": value,
                    "raw": {
                        STATION_COLUMN: row.get(STATION_COLUMN),
                        TIME_COLUMN: row.get(TIME_COLUMN),
                        STAGE_COLUMN: row.get(STAGE_COLUMN),
                    },
                }
            )
    rows.sort(key=lambda item: item["event_time"])
    return rows


def index_by_hour(rows: list[dict[str, Any]]) -> dict[datetime, dict[str, Any]]:
    """One representative row per clock hour (last row wins, matching labels)."""

    by_hour: dict[datetime, dict[str, Any]] = {}
    for row in rows:
        by_hour[_floor_hour(row["event_time"])] = row
    return by_hour


def audit_window(
    by_hour: dict[datetime, dict[str, Any]], start: datetime, end: datetime
) -> dict[str, Any]:
    """Count missing reasons and truth counts for a half-open window."""

    expected = int((end - start).total_seconds() // 3600)
    counts = {reason: 0 for reason in MISSING_REASONS}
    samples: dict[str, dict[str, Any] | None] = {
        reason: None for reason in MISSING_REASONS
    }
    flood = 0
    no_flood = 0
    valid = 0

    cursor = start
    while cursor < end:
        row = by_hour.get(cursor)
        if row is None:
            reason = "timestamp_absent"
            counts[reason] += 1
            if samples[reason] is None:
                samples[reason] = {
                    "event_time": cursor.isoformat(),
                    "reason": reason,
                    "raw": None,
                    "note": "no CSV row for this clock hour",
                }
        else:
            reason = str(row["reason"])
            if reason == "valid":
                valid += 1
                if float(row["value"]) >= WARNING_M:
                    flood += 1
                else:
                    no_flood += 1
            else:
                counts[reason] += 1
                if samples[reason] is None:
                    samples[reason] = {
                        "event_time": cursor.isoformat(),
                        "reason": reason,
                        "raw": row["raw"],
                        "value": row["value"],
                    }
        cursor += timedelta(hours=1)

    coverage = (flood + no_flood) / expected if expected else 0.0
    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "expected_hours": expected,
        "valid_hours": valid,
        "flood_hours": flood,
        "no_flood_hours": no_flood,
        "unknown_hours": expected - valid,
        "coverage": round(coverage, 6),
        "coverage_pct": round(coverage * 100.0, 1),
        "missing_reasons": counts,
        "missing_total": sum(counts.values()),
        "samples": samples,
    }


def _count_window(
    by_hour: dict[datetime, dict[str, Any]], start: datetime, end: datetime
) -> dict[str, Any]:
    flood = 0
    no_flood = 0
    unknown = 0
    cursor = start
    while cursor < end:
        row = by_hour.get(cursor)
        if row is None or row["reason"] != "valid":
            unknown += 1
        elif float(row["value"]) >= WARNING_M:
            flood += 1
        else:
            no_flood += 1
        cursor += timedelta(hours=1)
    expected = int((end - start).total_seconds() // 3600)
    coverage = (flood + no_flood) / expected if expected else 0.0
    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "days": (end - start).days,
        "flood_hours": flood,
        "no_flood_hours": no_flood,
        "unknown_hours": unknown,
        "expected_hours": expected,
        "coverage": round(coverage, 6),
        "coverage_pct": round(coverage * 100.0, 1),
        "score": round(flood * coverage, 6),
    }


def scan_windows(
    by_hour: dict[datetime, dict[str, Any]],
    *,
    first_day: datetime,
    last_day: datetime,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return ``(top5_flood_bearing, distinct_non_overlapping)``."""

    candidates: list[dict[str, Any]] = []
    all_windows: list[dict[str, Any]] = []
    day = first_day
    while day <= last_day:
        for days in WINDOW_DAYS:
            end = day + timedelta(days=days)
            if end > last_day + timedelta(days=1):
                continue
            window = _count_window(by_hour, day, end)
            all_windows.append(window)
            if window["flood_hours"] > 0:
                candidates.append(window)
        day += timedelta(days=1)

    candidates.sort(
        key=lambda item: (
            -item["score"],
            -item["coverage"],
            -item["flood_hours"],
            item["start"],
        )
    )
    top5 = candidates[:5]

    distinct: list[dict[str, Any]] = []
    for candidate in candidates:
        start = _parse(candidate["start"])
        end = _parse(candidate["end"])
        if any(
            not (end <= _parse(item["start"]) or start >= _parse(item["end"]))
            for item in distinct
        ):
            continue
        distinct.append(candidate)
        if len(distinct) >= 5:
            break

    return top5, distinct


def _best(windows: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not windows:
        return None
    return max(
        windows,
        key=lambda item: (item["coverage"], item["flood_hours"]),
    )


def build_payload(
    *,
    source: Path,
    source_meta: dict[str, Any],
    by_hour: dict[datetime, dict[str, Any]],
    top5: list[dict[str, Any]],
    distinct: list[dict[str, Any]],
    all_windows: list[dict[str, Any]],
) -> dict[str, Any]:
    retired = audit_window(
        by_hour,
        _parse(RETIRED_HERO_WINDOW_START),
        _parse(RETIRED_HERO_WINDOW_END),
    )
    adr = audit_window(by_hour, _parse(HERO_WINDOW_START), _parse(HERO_WINDOW_END))
    flood_windows = [item for item in all_windows if item["flood_hours"] > 0]
    best_flood = _best(flood_windows)
    best_any = _best(all_windows)
    return {
        "schema_version": "floodgate.hero_window_scan.v1",
        "generated_by": "scripts/investigate_hero_window.py",
        "source_file": source.name,
        "source_sha256": _sha256(source),
        "source_sha256_pinned": source_meta.get("sha256"),
        "data_version": source_meta.get("data_version"),
        "anchor": ANCHOR,
        "warning_m": WARNING_M,
        "coverage_target": COVERAGE_TARGET,
        "retired_window": retired,
        "adr0007_window": adr,
        "top5_flood_bearing": top5,
        "distinct_flood_events": distinct,
        "best_flood_bearing": best_flood,
        "best_coverage_any_window": best_any,
        "target_80pct_achievable": bool(
            best_flood is not None and best_flood["coverage"] >= COVERAGE_TARGET
        ),
    }


def _print_report(payload: dict[str, Any]) -> None:
    retired = payload["retired_window"]
    adr = payload["adr0007_window"]
    print("=== Hero-window missing-reason audit ===")
    for label, window in (("retired", retired), ("ADR-0007", adr)):
        print(
            f"{label}: {window['start']} .. {window['end']} "
            f"expected={window['expected_hours']} valid={window['valid_hours']} "
            f"flood={window['flood_hours']} no_flood={window['no_flood_hours']} "
            f"unknown={window['unknown_hours']} coverage={window['coverage_pct']}%"
        )
        for reason in MISSING_REASONS:
            sample = window["samples"][reason]
            print(
                f"  {reason}: {window['missing_reasons'][reason]}"
                + (f"  sample={json.dumps(sample, sort_keys=True)}" if sample else "")
            )

    print("\n=== Top 5 flood-bearing windows (ranked by flood * coverage) ===")
    header = (
        f"{'rank':>4}  {'start':<10}  {'end':<10}  {'days':>4}  "
        f"{'flood':>5}  {'no_flood':>8}  {'unknown':>7}  {'coverage':>8}"
    )
    print(header)
    for rank, window in enumerate(payload["top5_flood_bearing"], start=1):
        print(
            f"{rank:>4}  {window['start'][:10]:<10}  {window['end'][:10]:<10}  "
            f"{window['days']:>4}  {window['flood_hours']:>5}  "
            f"{window['no_flood_hours']:>8}  {window['unknown_hours']:>7}  "
            f"{window['coverage_pct']:>7}%"
        )

    print("\n=== Distinct non-overlapping flood events ===")
    for window in payload["distinct_flood_events"]:
        print(
            f"{window['start'][:10]} .. {window['end'][:10]}  "
            f"days={window['days']} flood={window['flood_hours']} "
            f"no_flood={window['no_flood_hours']} unknown={window['unknown_hours']} "
            f"coverage={window['coverage_pct']}%"
        )

    best_flood = payload["best_flood_bearing"]
    best_any = payload["best_coverage_any_window"]
    print("\n=== Best achievable ===")
    if best_flood is not None:
        print(
            "max coverage with >=1 flood hour: "
            f"{best_flood['coverage_pct']}% "
            f"({best_flood['start'][:10]} .. {best_flood['end'][:10]}, "
            f"{best_flood['flood_hours']} flood hours)"
        )
    if best_any is not None:
        print(
            "max coverage over any window (including flood-free): "
            f"{best_any['coverage_pct']}% "
            f"({best_any['start'][:10]} .. {best_any['end'][:10]}, "
            f"{best_any['flood_hours']} flood hours)"
        )
    if not payload["target_80pct_achievable"]:
        print(
            "80% coverage is NOT achievable for any flood-bearing 4-7 day "
            "window.  The compromise is the best flood-bearing window above; "
            "missing hours stay `unknown` and are never zero-filled."
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=None, help="explicit CWC CSV path")
    parser.add_argument(
        "--json-out",
        default=str(ROOT / "docs" / "hero_window_scan.json"),
        help="machine-readable evidence file (use '' to disable)",
    )
    args = parser.parse_args(argv)

    source, source_meta = resolve_source(args.source)
    actual_sha = _sha256(source)
    expected_sha = source_meta.get("sha256")
    if expected_sha and actual_sha != expected_sha:
        raise SystemExit(
            f"source SHA-256 mismatch: expected {expected_sha}, got {actual_sha}"
        )

    rows = read_anchor_rows(source)
    if not rows:
        raise SystemExit(f"no {ANCHOR!r} rows found in {source}")
    by_hour = index_by_hour(rows)

    first_day = datetime(2021, 1, 1, tzinfo=IST)
    last_day = datetime(2025, 12, 27, tzinfo=IST)
    top5, distinct = scan_windows(by_hour, first_day=first_day, last_day=last_day)

    # Rebuild the full window list for the best-achievable calculation.
    all_windows: list[dict[str, Any]] = []
    day = first_day
    while day <= last_day:
        for days in WINDOW_DAYS:
            end = day + timedelta(days=days)
            if end > last_day + timedelta(days=1):
                continue
            all_windows.append(_count_window(by_hour, day, end))
        day += timedelta(days=1)

    payload = build_payload(
        source=source,
        source_meta=source_meta,
        by_hour=by_hour,
        top5=top5,
        distinct=distinct,
        all_windows=all_windows,
    )
    _print_report(payload)

    if args.json_out:
        target = Path(args.json_out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        print(f"\nevidence -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
