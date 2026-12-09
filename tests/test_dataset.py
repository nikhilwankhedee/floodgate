"""S3/S4: leak-free lagged dataset builder.

Covers the three properties the model contract depends on: window shapes, the
mask/age separation of missing hours, and the leak guard that no feature may
come from the decision hour ``t`` or later.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import numpy as np

from src.forecast.dataset import FEATURE_NAMES, build_dataset

START = datetime.fromisoformat("2024-09-01T00:00:00+05:30")
# Push every sample into ``train`` so a short fixture yields one array.
FUTURE = "2030-01-01T00:00:00+05:30"
LATER = "2031-01-01T00:00:00+05:30"
LAGS = 6


def _write_fixture(tmp_path, values):
    path = tmp_path / "stage.jsonl"
    moment = START
    with path.open("w", encoding="utf-8") as handle:
        for value in values:
            handle.write(
                json.dumps({"event_time": moment.isoformat(), "value": value}) + "\n"
            )
            moment += timedelta(hours=1)
    return path


def _build(tmp_path, values):
    return build_dataset(
        stage_path=_write_fixture(tmp_path, values),
        lags=LAGS,
        train_end=FUTURE,
        val_end=LATER,
    )


def test_window_and_label_shapes(tmp_path):
    values = [5.0 + 0.1 * hour for hour in range(24)]
    dataset = _build(tmp_path, values)

    assert len(FEATURE_NAMES) == 5
    # N hours -> N - LAGS labelled samples; one [LAGS, 5] window each.
    assert dataset.x_train.shape == (24 - LAGS, LAGS, 5)
    assert dataset.y_train.shape == (24 - LAGS,)
    assert dataset.x_val.shape == (0, LAGS, 5)
    assert dataset.x_test.shape == (0, LAGS, 5)


def test_missing_hour_is_zero_filled_and_masked(tmp_path):
    values = [5.0 + 0.1 * hour for hour in range(24)]
    values[10] = float("nan")
    dataset = _build(tmp_path, values)

    hours = [moment.hour for moment in dataset.times_train]
    assert 10 not in hours  # a missing label hour is never a sample
    sample = hours.index(11)  # window for t=11 covers hours 5..10
    missing_row = LAGS - 1  # hour 10 is one step before t=11

    assert dataset.x_train[sample, missing_row, 1] == 0.0  # mask says absent
    assert dataset.x_train[sample, missing_row, 0] == 0.0  # stage zero-filled
    assert dataset.x_train[sample, missing_row, 2] > 0.0  # age is non-zero
    # The five observed hours in the same window stay masked-in.
    assert dataset.x_train[sample, :missing_row, 1].tolist() == [1.0] * 5


def test_label_at_t_sees_only_hours_before_t(tmp_path):
    values = [20.0 + hour for hour in range(24)]  # strictly increasing, unique
    dataset = _build(tmp_path, values)

    by_hour = {
        START + timedelta(hours=hour): float(value)
        for hour, value in enumerate(values)
    }
    mean = dataset.scaler.stage_mean
    std = dataset.scaler.stage_std

    for index, moment in enumerate(dataset.times_train):
        decoded = dataset.x_train[index, :, 0] * std + mean
        expected = [by_hour[moment - timedelta(hours=step)] for step in range(6, 0, -1)]
        np.testing.assert_allclose(decoded, expected)

        # Leak guard: the label at hour t is not present in any feature row.
        assert dataset.y_train[index] == by_hour[moment]
        assert dataset.y_train[index] > decoded.max()
