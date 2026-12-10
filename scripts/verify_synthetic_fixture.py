#!/usr/bin/env python3
"""A.2 verification gate for the ADR-0022 synthetic fixture.

Loads the fixture, runs the full replay -> QC -> reliability -> common-mode ->
ESS path for Arm 2 (and the ungated Arm 1), then prints and asserts the six
design conditions.  Exits non-zero if any condition fails; the gate is never
weakened here.

Conditions (amended S10 Part A):
  1. fixture integrity: primary null exactly on hours 30-36
  2. Arm 1 emits NO_WARNING (FALSE_CONFIDENCE) on >= 5 of those 7 hours
  3. Arm 2 abstains on >= 5 of those 7 hours
  4. Arm 1 emits NO_WARNING (MISSED_FLOOD) on >= 4 of the 6 drift hours 24-29
  5. Arm 2 abstains on >= 4 of the 6 drift hours 24-29
  6. median ESS over the 96 hours > 0.5

Run:
    python scripts/verify_synthetic_fixture.py
"""

from __future__ import annotations

import json
import statistics
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ess.consistency import (  # noqa: E402
    CONSISTENCY_TOLERANCE,
    CONSISTENCY_WINDOW_HOURS,
    cross_sensor_consistency,
)
from src.ess.score import compute_ess  # noqa: E402
from src.harness.runner import _stage_history, run_arm  # noqa: E402
from src.ingest.replay_reader import read_records  # noqa: E402
from src.labels.episodes import labels_for_hours  # noqa: E402
from src.reliability.constants import group_for  # noqa: E402
from src.reliability.service import evaluate as evaluate_reliability  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "synthetic_dense.jsonl"
MANIFEST = ROOT / "manifests" / "synthetic_001.json"
TARGET = "synth-primary"
START = datetime.fromisoformat("2025-06-01T00:00:00+05:30")
HOURS = 96
NULL_HOURS = set(range(30, 37))
DRIFT_HOURS = set(range(24, 30))
THRESHOLD_M = 9.45


def _hour(value: str) -> int:
    moment = datetime.fromisoformat(value)
    return int((moment - START).total_seconds() // 3600)


def _parse(value: Any) -> datetime:
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _floor(moment: datetime) -> datetime:
    return moment.replace(minute=0, second=0, microsecond=0)


def _truth_by_hour() -> dict[int, str]:
    rows = [
        json.loads(line)
        for line in FIXTURE.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    series = [
        {"event_time": row["event_time"], "value": row.get("truth_value")}
        for row in rows
        if row["device_id"] == TARGET
    ]
    labels = labels_for_hours(series, THRESHOLD_M)
    return {_hour(label.event_time.isoformat()): label.truth.value for label in labels}


def _terms_at_hour(rows: list[dict[str, Any]], hour: int) -> dict[str, Any]:
    """Recompute the ESS decomposition exactly as the Arm 2 loop does."""

    cutoff = START + timedelta(hours=hour)
    prefix = [
        record
        for record in rows
        if _floor(_parse(record["event_time"])) <= cutoff
    ]
    prefix.sort(key=lambda record: _parse(record["event_time"]))
    prefix_records, independence_map, _common = evaluate_reliability(prefix)
    reliability = {
        str(observation["device_id"]): record
        for observation, record in zip(prefix, prefix_records)
    }
    role_map = {device: group_for(device) for device in reliability}
    history = _stage_history(prefix, cutoff, CONSISTENCY_WINDOW_HOURS)
    consistency = cross_sensor_consistency(
        reliability,
        history,
        role_map,
        window_hours=CONSISTENCY_WINDOW_HOURS,
        tolerance=CONSISTENCY_TOLERANCE,
    )
    ess, terms = compute_ess(reliability, independence_map, consistency, role_map)
    return {
        "hour": hour,
        "ess": ess,
        "terms": terms,
        "independence_map": dict(independence_map),
    }


def _count(actions: list[dict[str, Any]], hours: set[int], pred) -> int:
    return sum(1 for row in actions if _hour(row["hour"]) in hours and pred(row))


def main() -> int:
    rows = [
        json.loads(line)
        for line in FIXTURE.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    primary = {_hour(row["event_time"]): row for row in rows if row["device_id"] == TARGET}
    assert len(primary) == HOURS

    cond1 = (
        {hour for hour, row in primary.items() if row["value"] is None} == NULL_HOURS
    )

    arm1 = run_arm(
        1,
        data_path=FIXTURE,
        manifest_path=MANIFEST,
        output_dir=ROOT / "results" / "eacm" / "verify_synthetic" / "arm1",
        device_id=TARGET,
        apply_faults=False,
    )
    arm2 = run_arm(
        2,
        data_path=FIXTURE,
        manifest_path=MANIFEST,
        output_dir=ROOT / "results" / "eacm" / "verify_synthetic" / "arm2",
        device_id=TARGET,
        apply_faults=False,
    )

    cond2_count = _count(arm1.actions, NULL_HOURS, lambda row: row["action"] == "NO_WARNING")
    cond3_count = _count(arm2.actions, NULL_HOURS, lambda row: row["action"] == "ABSTAIN")
    cond4_count = _count(arm1.actions, DRIFT_HOURS, lambda row: row["action"] == "NO_WARNING")
    cond5_count = _count(arm2.actions, DRIFT_HOURS, lambda row: row["action"] == "ABSTAIN")

    ess_values = [float(row["ess"]) for row in arm2.actions]
    median_ess = statistics.median(ess_values)

    truth = _truth_by_hour()
    drift_truth = {truth[hour] for hour in DRIFT_HOURS}
    cond4_truth_ok = drift_truth == {"flood"}

    conditions = [
        ("1 fixture integrity (primary null = h30-36)", cond1, 1, 1),
        ("2 Arm1 NO_WARNING on null window", cond2_count >= 5, cond2_count, 5),
        ("3 Arm2 ABSTAIN on null window", cond3_count >= 5, cond3_count, 5),
        ("4 Arm1 NO_WARNING on drift window", cond4_count >= 4, cond4_count, 4),
        ("5 Arm2 ABSTAIN on drift window", cond5_count >= 4, cond5_count, 4),
        ("6 median ESS > 0.5", median_ess > 0.5, median_ess, 0.5),
    ]

    print("SYNTHETIC FIXTURE VERIFICATION (ADR-0022, amended S10 Part A)")
    print(f"fixture      : {FIXTURE.relative_to(ROOT)}")
    print(f"manifest     : {MANIFEST.relative_to(ROOT)}")
    print(f"target       : {TARGET}")
    print(f"drift truth  : {sorted(drift_truth)} (expected ['flood'])")
    print(f"ESS min/med/max/distinct: {min(ess_values):.4f} / {median_ess:.4f} / "
          f"{max(ess_values):.4f} / {len({round(v, 6) for v in ess_values})}")
    print()
    print("| # | condition | observed | required | verdict |")
    print("| --- | --- | ---: | ---: | --- |")
    for name, passed, observed, required in conditions:
        print(f"| {name} | {passed} | {observed} | {required} | "
              f"{'PASS' if passed else 'FAIL'} |")
    print()

    print("ESS decomposition at key hours:")
    focus = [0, 24, 28, 31, 37, 50, 95]
    for hour in focus:
        snapshot = _terms_at_hour(rows, hour)
        terms = snapshot["terms"]
        print(
            f"  h{hour:02d} ess={snapshot['ess']:.4f} "
            f"cov={terms['coverage']:.3f} fresh={terms['freshness']:.3f} "
            f"health={terms['health']:.3f} indep={terms['independence']:.3f} "
            f"cons={terms['consistency']:.3f}"
        )

    all_passed = all(passed for _name, passed, _obs, _req in conditions) and cond4_truth_ok
    print()
    print(f"DETAIL cond2 actions h30-36: {[ (h, truth[h], next(r['action'] for r in arm1.actions if _hour(r['hour']) == h)) for h in sorted(NULL_HOURS) ]}")
    print(f"DETAIL cond3 actions h30-36: {[ (h, next(r['action'] for r in arm2.actions if _hour(r['hour']) == h), round(float(next(r['ess'] for r in arm2.actions if _hour(r['hour']) == h)), 4)) for h in sorted(NULL_HOURS) ]}")
    print(f"DETAIL cond4 actions h24-29: {[ (h, truth[h], next(r['action'] for r in arm1.actions if _hour(r['hour']) == h)) for h in sorted(DRIFT_HOURS) ]}")
    print(f"DETAIL cond5 actions h24-29: {[ (h, next(r['action'] for r in arm2.actions if _hour(r['hour']) == h), round(float(next(r['ess'] for r in arm2.actions if _hour(r['hour']) == h)), 4)) for h in sorted(DRIFT_HOURS) ]}")
    print()
    print("RESULT:", "PASS" if all_passed else "FAIL")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
