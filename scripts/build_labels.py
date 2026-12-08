#!/usr/bin/env python3
"""Regenerate truth labels from the frozen CWC source.

Outputs (committed, timestamps + truth enum only):

* ``data/derived/labels/rajghat_1_hourly.jsonl``
* ``data/derived/labels/rajghat_1_summary.json``

Usage:
    python scripts/build_labels.py --source data/cache/rwl_tel_hr_cwc_003_2021_2025.csv

If ``--source`` is omitted the script checks ``data/cache/<filename>`` from
``data/manifest.json`` and then ``FLOODGATE_CWC_CSV``.  It never downloads.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import STATION_DEVICE_IDS  # noqa: E402
from src.labels.episodes import (  # noqa: E402
    labels_for_hours,
    normalize_readings,
    summarize,
)

IST = timezone(timedelta(hours=5, minutes=30))
STAGE_COLUMN = "River Water Level Telemetry Hourly (meter)"
TIME_COLUMN = "Data Acquisition Time"
STATION_COLUMN = "Station"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_source(explicit: str | None) -> tuple[Path, dict[str, object]]:
    manifest_path = ROOT / "data" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source_meta = manifest["sources"]["cwc_subernarekha_2021_2025"]

    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    cache_dir = ROOT / source_meta.get("cache_dir", "data/cache")
    candidates.append(cache_dir / str(source_meta["filename"]))
    env = os.environ.get("FLOODGATE_CWC_CSV")
    if env:
        candidates.append(Path(env))

    for candidate in candidates:
        if candidate.exists():
            return candidate, source_meta
    raise SystemExit(
        "CWC source not found. Expected one of:\n  "
        + "\n  ".join(str(item) for item in candidates)
        + f"\nSource URL: {source_meta['url']}\nSHA-256: {source_meta['sha256']}"
    )


def read_station(path: Path, station: str) -> list[tuple[datetime, float | None]]:
    readings: list[tuple[datetime, float | None]] = []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if STAGE_COLUMN not in (reader.fieldnames or []):
            raise SystemExit(f"missing stage column {STAGE_COLUMN!r} in {path}")
        for row in reader:
            if (row.get(STATION_COLUMN) or "").strip() != station:
                continue
            raw = (row.get(STAGE_COLUMN) or "").strip()
            try:
                value: float | None = float(raw)
            except ValueError:
                value = None
            moment = datetime.strptime(
                row[TIME_COLUMN], "%d-%m-%Y %H:%M"
            ).replace(tzinfo=IST)
            readings.append((moment, value))
    readings.sort(key=lambda item: item[0])
    return readings


def _public_summary(summary: dict[str, object]) -> dict[str, object]:
    """Strip raw peak values; labels and their summary carry no CWC readings."""

    def strip(episodes: object) -> list[dict[str, object]]:
        output: list[dict[str, object]] = []
        for episode in episodes or []:  # type: ignore[union-attr]
            item = dict(episode)
            item.pop("peak_m", None)
            output.append(item)
        return output

    public = dict(summary)
    public["warning_episodes"] = strip(public.get("warning_episodes"))
    public["danger_episodes"] = strip(public.get("danger_episodes"))
    public["contains_raw_values"] = False
    return public


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default=None)
    parser.add_argument("--station", default="Rajghat_1")
    parser.add_argument("--out-dir", default=str(ROOT / "data" / "derived" / "labels"))
    parser.add_argument("--warning-m", type=float, default=9.45)
    parser.add_argument("--danger-m", type=float, default=10.36)
    parser.add_argument("--start", default="2021-01-01T00:00:00+05:30")
    parser.add_argument("--end", default="2025-12-31T23:30:00+05:30")
    args = parser.parse_args(argv)

    source, meta = resolve_source(args.source)
    actual_sha = _sha256(source)
    if actual_sha != meta["sha256"]:
        raise SystemExit(
            f"source SHA-256 mismatch: expected {meta['sha256']}, got {actual_sha}"
        )

    station = args.station
    slug = station.lower().replace("_", "-")
    readings = read_station(source, station)
    if not readings:
        raise SystemExit(f"no rows for station {station!r}")

    start = datetime.fromisoformat(args.start.replace("Z", "+00:00"))
    end = datetime.fromisoformat(args.end.replace("Z", "+00:00"))
    labels = labels_for_hours(
        readings, args.warning_m, start=start, end=end
    )
    summary = summarize(
        normalize_readings(readings),
        args.warning_m,
        args.danger_m,
        start=start,
        end=end,
    )
    summary.update(
        {
            "schema_version": "floodgate.labels.v1",
            "station": station,
            "device_id": STATION_DEVICE_IDS.get(
                station, f"cwc-subarnarekha-{slug}"
            ),
            "data_version": meta["data_version"],
            "source_sha256": actual_sha,
            "warning_m": args.warning_m,
            "danger_m": args.danger_m,
            "rule": "ADR-0002 C-5; missing hour -> unknown",
        }
    )

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    hourly_path = out_dir / f"{slug}_hourly.jsonl"
    with hourly_path.open("w", encoding="utf-8", newline="\n") as handle:
        for label in labels:
            handle.write(
                json.dumps(
                    {
                        "event_time": label.event_time.isoformat(),
                        "truth": label.truth.value,
                    },
                    separators=(",", ":"),
                    sort_keys=True,
                )
                + "\n"
            )
    summary_path = out_dir / f"{slug}_summary.json"
    summary_path.write_text(
        json.dumps(_public_summary(summary), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    print(
        f"labels: {len(labels)} hours -> {hourly_path}\n"
        f"summary: warning episodes={summary['warning_episode_count']}, "
        f"danger episodes={summary['danger_episode_count']} -> {summary_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
