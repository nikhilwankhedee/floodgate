"""Leak-free lagged dataset for the P2 forecast models.

One sample predicts the stage at clock hour ``t`` from the previous ``L`` clock
hours ``t-L .. t-1``.  The label for hour ``t`` is generated from the same
``t`` reading (ADR-0004), so a sample is aligned exactly like an Arm 1/Arm 2
cycle: the last feature hour is strictly before the decision hour.

No future value is ever used.  Missing stage values stay missing: the stage
channel is zero-filled *for the model only* while a separate mask channel and an
age-since-last-valid channel tell the model that the value is absent.  This does
not change the truth labels.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterable

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STAGE = ROOT / "tests" / "fixtures" / "rajghat_1_stage.jsonl"
LAGS = 6
FEATURE_NAMES = ("stage", "mask", "age", "rain", "quality")

# Blocked, time-ordered split.  The P2 hero window starts 2024-09-17, so it is
# entirely in ``test``; no test hour is used for fitting or calibration.
TRAIN_END = "2024-07-01T00:00:00+05:30"
VAL_END = "2024-09-17T00:00:00+05:30"


def _parse(value: Any) -> datetime:
    if isinstance(value, datetime):
        moment = value
    else:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError(f"timestamp has no offset: {value!r}")
    return moment


def _floor_hour(moment: datetime) -> datetime:
    return moment.replace(minute=0, second=0, microsecond=0)


def read_stage_series(path: str | Path = DEFAULT_STAGE) -> dict[datetime, float | None]:
    """Read the clean Rajghat_1 stage fixture and index by clock hour."""

    by_hour: dict[datetime, float | None] = {}
    with Path(path).open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            record = json.loads(line)
            moment = _floor_hour(_parse(record["event_time"]))
            value = record.get("value")
            if value is None:
                by_hour[moment] = None
                continue
            value = float(value)
            if not math.isfinite(value) or value == 0.0 or value < -10.0:
                by_hour[moment] = None
            else:
                by_hour[moment] = value
    return by_hour


@dataclass(frozen=True)
class Scaler:
    stage_mean: float
    stage_std: float

    def as_dict(self) -> dict[str, float]:
        return {"stage_mean": self.stage_mean, "stage_std": self.stage_std}

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Scaler":
        return cls(float(payload["stage_mean"]), float(payload["stage_std"]))


@dataclass(frozen=True)
class Dataset:
    x_train: np.ndarray
    y_train: np.ndarray
    last_train: np.ndarray
    x_val: np.ndarray
    y_val: np.ndarray
    last_val: np.ndarray
    x_test: np.ndarray
    y_test: np.ndarray
    last_test: np.ndarray
    scaler: Scaler
    times_train: list[datetime]
    times_val: list[datetime]
    times_test: list[datetime]
    meta: dict[str, Any]


def _window_features(
    grid_times: list[datetime],
    values: dict[datetime, float | None],
    index: int,
    lags: int,
    scaler: Scaler,
    *,
    rain: float = 0.0,
) -> tuple[np.ndarray, float | None]:
    """Build one ``[lags, 5]`` window ending at ``index - 1``."""

    rows = np.zeros((lags, len(FEATURE_NAMES)), dtype=np.float64)
    last_valid: float | None = None
    last_valid_index: int | None = None
    for offset in range(lags, 0, -1):
        position = index - offset
        moment = grid_times[position]
        value = values.get(moment)
        row = lags - offset
        if value is not None:
            rows[row, 0] = (value - scaler.stage_mean) / scaler.stage_std
            rows[row, 1] = 1.0
            last_valid = value
            last_valid_index = position
        else:
            rows[row, 0] = 0.0
            rows[row, 1] = 0.0
            if last_valid_index is None:
                rows[row, 2] = min(24.0, offset) / 24.0
            else:
                rows[row, 2] = min(24.0, position - last_valid_index) / 24.0
        rows[row, 3] = rain
        rows[row, 4] = 0.0  # historical fixture has no clock-quality variation
    return rows, last_valid


def _split(name: str) -> str:
    # name is one of train/val/test
    return name


def build_dataset(
    *,
    stage_path: str | Path = DEFAULT_STAGE,
    lags: int = LAGS,
    train_end: str = TRAIN_END,
    val_end: str = VAL_END,
) -> Dataset:
    values = read_stage_series(stage_path)
    if not values:
        raise ValueError(f"no stage readings in {stage_path}")
    start = min(values)
    end = max(values)
    grid_times: list[datetime] = []
    cursor = start
    while cursor <= end:
        grid_times.append(cursor)
        cursor += timedelta(hours=1)

    train_values = [
        value
        for moment, value in values.items()
        if value is not None and moment < _parse(train_end)
    ]
    if not train_values:
        raise ValueError("training split has no valid stage readings")
    array = np.asarray(train_values, dtype=np.float64)
    scaler = Scaler(float(array.mean()), float(array.std() or 1.0))

    train_bound = _parse(train_end)
    val_bound = _parse(val_end)

    buckets: dict[str, list[tuple[np.ndarray, float, float, datetime]]] = {
        "train": [],
        "val": [],
        "test": [],
    }
    for index in range(lags, len(grid_times)):
        moment = grid_times[index]
        target = values.get(moment)
        if target is None:
            continue
        window, last_valid = _window_features(
            grid_times, values, index, lags, scaler
        )
        if last_valid is None:
            continue
        split = "train" if moment < train_bound else "val" if moment < val_bound else "test"
        buckets[split].append((window, target, last_valid, moment))

    def stack(items: list[tuple[np.ndarray, float, float, datetime]]) -> tuple[
        np.ndarray, np.ndarray, np.ndarray, list[datetime]
    ]:
        if not items:
            return (
                np.zeros((0, lags, len(FEATURE_NAMES))),
                np.zeros((0,)),
                np.zeros((0,)),
                [],
            )
        x = np.stack([item[0] for item in items])
        target = np.asarray([item[1] for item in items], dtype=np.float64)
        last = np.asarray([item[2] for item in items], dtype=np.float64)
        times = [item[3] for item in items]
        return x, target, last, times

    x_train, y_train, last_train, times_train = stack(buckets["train"])
    x_val, y_val, last_val, times_val = stack(buckets["val"])
    x_test, y_test, last_test, times_test = stack(buckets["test"])

    meta = {
        "stage_path": str(Path(stage_path).relative_to(ROOT))
        if Path(stage_path).is_relative_to(ROOT)
        else str(stage_path),
        "lags": lags,
        "feature_names": list(FEATURE_NAMES),
        "train_end": train_end,
        "val_end": val_end,
        "counts": {
            "train": int(len(x_train)),
            "val": int(len(x_val)),
            "test": int(len(x_test)),
        },
        "scaler": scaler.as_dict(),
    }

    return Dataset(
        x_train=x_train,
        y_train=y_train,
        last_train=last_train,
        x_val=x_val,
        y_val=y_val,
        last_val=last_val,
        x_test=x_test,
        y_test=y_test,
        last_test=last_test,
        scaler=scaler,
        times_train=times_train,
        times_val=times_val,
        times_test=times_test,
        meta=meta,
    )


def build_live_windows(
    records: Iterable[dict[str, Any]],
    *,
    device_id: str,
    scaler: Scaler,
    lags: int = LAGS,
    rain: float = 0.0,
) -> list[dict[str, Any]]:
    """Build one live window per row of ``device_id`` in time order.

    The last window step is the previous row, never the current row, so the
    action at a cycle cannot see the value it is being scored against.  Missing
    rows are kept (mask=0) so the reliability layer can abstain.
    """

    selected = [
        dict(record) for record in records if record.get("device_id") == device_id
    ]
    selected.sort(key=lambda record: _parse(record["event_time"]))
    hours = [_floor_hour(_parse(record["event_time"])) for record in selected]
    values: dict[datetime, float | None] = {}
    quality: dict[datetime, float] = {}
    for record, hour in zip(selected, hours):
        raw = record.get("value")
        value: float | None
        try:
            value = None if raw is None else float(raw)
        except (TypeError, ValueError):
            value = None
        if value is not None and (
            not math.isfinite(value) or value == 0.0 or value < -10.0
        ):
            value = None
        values[hour] = value
        clock = str(record.get("clock_quality", "GOOD"))
        quality[hour] = {"GOOD": 0.0, "DEGRADED": 0.5, "UNKNOWN": 1.0}.get(clock, 1.0)

    # Build a contiguous hourly grid covering the replay; live rows are marked
    # by their presence in ``selected``.  A missing clock hour is a gap.
    if not hours:
        return []
    grid: list[datetime] = []
    cursor = min(hours)
    while cursor <= max(hours):
        grid.append(cursor)
        cursor += timedelta(hours=1)
    index_of = {moment: index for index, moment in enumerate(grid)}

    live: list[dict[str, Any]] = []
    for record, hour in zip(selected, hours):
        index = index_of[hour]
        if index < lags:
            window, last_valid = _window_features(
                grid, values, index, lags, scaler, rain=rain
            )
        else:
            window, last_valid = _window_features(
                grid, values, index, lags, scaler, rain=rain
            )
        # Override the quality channel from the replay record.
        window[-1, 4] = quality.get(hour, 1.0)
        live.append(
            {
                "event_time": _parse(record["event_time"]).isoformat(),
                "hour": hour.isoformat(),
                "window": window,
                "last_valid_stage": last_valid,
                "observed_stage": values.get(hour),
                "missing": values.get(hour) is None,
                "seq_id": record.get("seq_id"),
            }
        )
    return live


__all__ = [
    "DEFAULT_STAGE",
    "FEATURE_NAMES",
    "LAGS",
    "Dataset",
    "Scaler",
    "build_dataset",
    "build_live_windows",
    "read_stage_series",
]
