"""M0a: ADR-0002 C-5 truth labels (Rajghat_1 7 warning / 6 danger)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "tests" / "fixtures" / "rajghat_1_stage.jsonl"
IST = timezone(timedelta(hours=5, minutes=30))


def _readings() -> list[dict[str, object]]:
    rows = []
    with STAGE.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def test_rajghat_episode_counts_match_adr_0002() -> None:
    from src.labels import summarize

    summary = summarize(_readings(), warning_m=9.45, danger_m=10.36)
    assert summary["warning_episode_count"] == 7
    assert summary["danger_episode_count"] == 6
    assert summary["first_label"].startswith("2021-01-01")
    assert summary["unknown_periods"], "gap hours must be enumerated as unknown"
    assert summary["label_counts"]["flood"] > 0
    assert summary["label_counts"]["unknown"] > 0


def test_hero_window_truth_counts_are_sparse_and_never_zero_filled() -> None:
    from src.labels import summarize

    summary = summarize(
        _readings(),
        warning_m=9.45,
        danger_m=10.36,
        start=datetime(2024, 9, 16, tzinfo=IST),
        end=datetime(2024, 9, 19, 23, 0, tzinfo=IST),
    )
    # 20 valid Rajghat readings in the hero window: 16 at/above warning, 4 below.
    assert summary["label_counts"] == {"flood": 16, "no_flood": 4, "unknown": 76}
    assert summary["unknown_periods"], "missing hero-window hours are unknown"


def test_missing_hour_does_not_close_an_episode() -> None:
    from src.labels import detect_episodes

    base = datetime(2024, 9, 16, tzinfo=IST)
    series = [
        (base, 9.50),
        (base + timedelta(hours=1), None),
        (base + timedelta(hours=2), 9.60),
        (base + timedelta(hours=3), 9.40),  # explicit below-threshold closes
        (base + timedelta(hours=4), 9.70),
    ]
    episodes = detect_episodes(series, 9.45)
    assert len(episodes) == 2
    assert episodes[0].hours == 2, "missing hour must not count as above-threshold"
    assert episodes[1].hours == 1
