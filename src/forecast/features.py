"""Arm 0 feature pipeline with an explicit event/issue-time cut-off.

Every row carries ``event_time`` (when the observation happened) and
``issue_time`` (when the value became available).  T-LEAK-01 requires
``event_time <= issue_time`` for every row; this module clamps the cut-off to
``event_time`` if a source ever supplies an arrival time before the event time,
so a leak cannot be introduced by a malformed arrival column.

Features (Arm 0 only):

* current stage
* previous stage
* delta
* rate-of-rise over the configured window
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from src.config import ANCHOR, load_manifest
from src.ingest.replay_reader import read_records
from src.ingest.sentinel import classify_stage

WINDOW_HOURS = ANCHOR.window_hours


def _parse_time(value: Any) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    else:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"timestamp has no offset: {value!r}")
    return parsed


@dataclass(frozen=True)
class FeatureRow:
    device_id: str
    event_time: datetime
    issue_time: datetime
    current_stage: float | None
    previous_stage: float | None
    delta: float | None
    rate_of_rise_m_per_h: float | None
    window_hours: float
    seq_id: int | None
    missing: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "device_id": self.device_id,
            "event_time": self.event_time.isoformat(),
            "issue_time": self.issue_time.isoformat(),
            "current_stage": self.current_stage,
            "previous_stage": self.previous_stage,
            "delta": self.delta,
            "rate_of_rise_m_per_h": self.rate_of_rise_m_per_h,
            "window_hours": self.window_hours,
            "seq_id": self.seq_id,
            "missing": self.missing,
        }


def resolve_target_device(
    records: Iterable[dict[str, Any]],
    *,
    device_id: str | None = None,
) -> str:
    """Pick the decision node: explicit id, then anchor, then most frequent."""

    counts: dict[str, int] = {}
    for record in records:
        key = record.get("device_id")
        if isinstance(key, str):
            counts[key] = counts.get(key, 0) + 1
    if device_id is not None:
        if device_id not in counts:
            raise ValueError(f"device_id {device_id!r} not present in replay")
        return device_id
    if ANCHOR.device_id in counts:
        return ANCHOR.device_id
    if not counts:
        raise ValueError("replay contains no sensor records")
    return max(sorted(counts), key=lambda key: counts[key])


def build_feature_rows(
    *,
    data_path: str | Path | None = None,
    manifest_path: str | Path | None = None,
    device_id: str | None = None,
    window_hours: float = WINDOW_HOURS,
    records: Iterable[dict[str, Any]] | None = None,
) -> list[FeatureRow]:
    """Build leak-free Arm 0 feature rows for one decision node."""

    if records is None:
        if data_path is None:
            raise ValueError("data_path or records is required")
        records = read_records(data_path)
    materialized = [dict(record) for record in records]

    # The manifest is read so a run records which data version it used; the
    # feature cut-off itself is derived per row and never from the window end.
    if manifest_path is not None:
        load_manifest(manifest_path)

    target = resolve_target_device(materialized, device_id=device_id)
    selected = [record for record in materialized if record.get("device_id") == target]
    selected.sort(key=lambda record: _parse_time(record["event_time"]))

    rows: list[FeatureRow] = []
    previous_value: float | None = None
    previous_time: datetime | None = None

    for record in selected:
        event_time = _parse_time(record["event_time"])
        arrival_raw = record.get("arrival_time") or record.get("ingest_time")
        issue_time = _parse_time(arrival_raw) if arrival_raw is not None else event_time
        if issue_time < event_time:
            issue_time = event_time

        sentinel = classify_stage(record.get("value"))
        current = sentinel.value
        missing = current is None

        delta: float | None = None
        rate: float | None = None
        if current is not None and previous_value is not None and previous_time is not None:
            hours = (event_time - previous_time).total_seconds() / 3600.0
            if hours > 0:
                delta = current - previous_value
                rate = delta / hours

        rows.append(
            FeatureRow(
                device_id=target,
                event_time=event_time,
                issue_time=issue_time,
                current_stage=current,
                previous_stage=previous_value,
                delta=delta,
                rate_of_rise_m_per_h=rate,
                window_hours=window_hours,
                seq_id=record.get("seq_id")
                if isinstance(record.get("seq_id"), int)
                else None,
                missing=missing,
            )
        )

        if current is not None:
            previous_value = current
            previous_time = event_time

    return rows


def rows_as_dicts(rows: Iterable[FeatureRow]) -> list[dict[str, Any]]:
    return [row.as_dict() for row in rows]


def write_feature_rows(path: str | Path, rows: Iterable[FeatureRow]) -> int:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(
                json.dumps(row.as_dict(), separators=(",", ":"), sort_keys=True) + "\n"
            )
            count += 1
    return count


__all__ = [
    "FeatureRow",
    "build_feature_rows",
    "resolve_target_device",
    "rows_as_dicts",
    "write_feature_rows",
]
