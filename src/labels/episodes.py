"""ADR-0002 C-5 episode definition and truth labels.

C-5 (frozen): an episode is a maximal run of consecutive hourly readings above a
threshold.  A single reading below the threshold closes the episode; a new run
starts only after a reading at or below the threshold.  A missing hour does not
by itself close an episode, and a missing hour is never counted as an
above-threshold hour.

Truth labels are generated per clock hour:

* valid reading >= warning threshold           -> ``flood``
* valid reading <  warning threshold           -> ``no_flood``
* no valid reading (missing / invalid / gap)   -> ``unknown``

The warning threshold is the operational flood truth for the EACM.  Danger-level
episodes are reported separately in the summary.  This choice is frozen in
``docs/adr/ADR-0004-labels-and-eacm.md``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Iterable

from src.ingest.sentinel import classify_stage


class Truth(str, Enum):
    FLOOD = "flood"
    NO_FLOOD = "no_flood"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Label:
    event_time: datetime
    truth: Truth


@dataclass(frozen=True)
class Episode:
    start: datetime
    end: datetime
    hours: int
    peak_m: float
    threshold_m: float

    def as_dict(self) -> dict[str, object]:
        return {
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "hours": self.hours,
            "peak_m": self.peak_m,
            "threshold_m": self.threshold_m,
        }


@dataclass(frozen=True)
class Reading:
    event_time: datetime
    value: float | None
    status: str


def normalize_readings(
    series: Iterable[tuple[datetime, object] | Reading | dict[str, object]],
) -> list[Reading]:
    """Accept tuples, ``Reading`` objects, or dicts and return sorted readings."""

    readings: list[Reading] = []
    for item in series:
        if isinstance(item, Reading):
            readings.append(item)
            continue
        if isinstance(item, dict):
            event_time = item["event_time"]
            raw_value = item.get("value")
            if isinstance(event_time, str):
                event_time = datetime.fromisoformat(event_time.replace("Z", "+00:00"))
            assert isinstance(event_time, datetime)
        else:
            event_time, raw_value = item  # type: ignore[misc]
        result = classify_stage(raw_value)
        readings.append(Reading(event_time, result.value, result.status))
    readings.sort(key=lambda reading: reading.event_time)
    return readings


def detect_episodes(
    series: Iterable[tuple[datetime, object] | Reading | dict[str, object]],
    threshold_m: float,
) -> list[Episode]:
    """Apply C-5: only an explicit sub-threshold reading closes an episode."""

    readings = normalize_readings(series)
    episodes: list[Episode] = []
    start: datetime | None = None
    end: datetime | None = None
    hours = 0
    peak = float("-inf")

    for reading in readings:
        if reading.value is None:
            # Missing/invalid does not close an episode and is not counted.
            continue
        if reading.value >= threshold_m:
            if start is None:
                start = reading.event_time
                hours = 0
                peak = float("-inf")
            end = reading.event_time
            hours += 1
            peak = max(peak, reading.value)
        else:
            if start is not None and end is not None:
                episodes.append(Episode(start, end, hours, peak, threshold_m))
            start = None
            end = None
            hours = 0
            peak = float("-inf")

    if start is not None and end is not None:
        episodes.append(Episode(start, end, hours, peak, threshold_m))
    return episodes


def _floor_hour(moment: datetime) -> datetime:
    return moment.replace(minute=0, second=0, microsecond=0)


def labels_for_hours(
    series: Iterable[tuple[datetime, object] | Reading | dict[str, object]],
    warning_m: float,
    *,
    start: datetime | None = None,
    end: datetime | None = None,
) -> list[Label]:
    """Emit one label per clock hour in ``[start, end]``.

    When ``start``/``end`` are omitted the observed range is used.  A reading at
    ``HH:30`` labels the clock hour ``HH:00`` in which it arrived.  Missing hours
    are explicitly emitted as ``unknown``.
    """

    readings = normalize_readings(series)
    if not readings:
        return []
    by_hour: dict[datetime, Reading] = {}
    for reading in readings:
        by_hour[_floor_hour(reading.event_time)] = reading

    first = _floor_hour(start or readings[0].event_time)
    last = _floor_hour(end or readings[-1].event_time)
    labels: list[Label] = []
    cursor = first
    while cursor <= last:
        reading = by_hour.get(cursor)
        if reading is None or reading.value is None:
            labels.append(Label(cursor, Truth.UNKNOWN))
        elif reading.value >= warning_m:
            labels.append(Label(cursor, Truth.FLOOD))
        else:
            labels.append(Label(cursor, Truth.NO_FLOOD))
        cursor += timedelta(hours=1)
    return labels


def unknown_periods(labels: Iterable[Label]) -> list[dict[str, str]]:
    """Collapse consecutive ``unknown`` hours into closed intervals."""

    periods: list[dict[str, str]] = []
    start: datetime | None = None
    last: datetime | None = None
    for label in labels:
        if label.truth == Truth.UNKNOWN:
            if start is None:
                start = label.event_time
            last = label.event_time
        elif start is not None and last is not None:
            periods.append({"start": start.isoformat(), "end": last.isoformat()})
            start = None
            last = None
    if start is not None and last is not None:
        periods.append({"start": start.isoformat(), "end": last.isoformat()})
    return periods


def summarize(
    series: Iterable[tuple[datetime, object] | Reading | dict[str, object]],
    warning_m: float,
    danger_m: float,
    *,
    start: datetime | None = None,
    end: datetime | None = None,
) -> dict[str, object]:
    """Episode counts, windows and unknown periods for a stage series."""

    readings = normalize_readings(series)
    warning_episodes = detect_episodes(readings, warning_m)
    danger_episodes = detect_episodes(readings, danger_m)
    labels = labels_for_hours(readings, warning_m, start=start, end=end)
    counts = {truth.value: 0 for truth in Truth}
    for label in labels:
        counts[label.truth.value] += 1
    return {
        "warning_episodes": [episode.as_dict() for episode in warning_episodes],
        "danger_episodes": [episode.as_dict() for episode in danger_episodes],
        "warning_episode_count": len(warning_episodes),
        "danger_episode_count": len(danger_episodes),
        "label_counts": counts,
        "unknown_periods": unknown_periods(labels),
        "first_label": labels[0].event_time.isoformat() if labels else None,
        "last_label": labels[-1].event_time.isoformat() if labels else None,
    }


__all__ = [
    "Episode",
    "Label",
    "Reading",
    "Truth",
    "detect_episodes",
    "labels_for_hours",
    "normalize_readings",
    "summarize",
    "unknown_periods",
]
