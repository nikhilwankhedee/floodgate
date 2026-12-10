#!/usr/bin/env python3
"""A.2 / commit B: per-hour ESS on the ADR-0022 synthetic fixture.

Runs the frozen pipeline one hour at a time:

    replay -> QC -> reliability -> common-mode -> consistency -> ESS

and writes ``results/synthetic_ess.json`` with every hour's ESS, its four
multiplicative terms, the consistency gate value, and the independence map.
Provenance (commit, seed, manifest_id, data_version) is embedded so every number
traces to a commit.

Run:
    python scripts/evaluate_fixture.py --fixture tests/fixtures/synthetic_dense.jsonl \
        --manifest manifests/synthetic_001.json --out results/synthetic_ess.json
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import git_commit, load_manifest  # noqa: E402
from src.ess.consistency import (  # noqa: E402
    CONSISTENCY_TOLERANCE,
    CONSISTENCY_WINDOW_HOURS,
    cross_sensor_consistency,
)
from src.ess.score import compute_ess  # noqa: E402
from src.harness.runner import _stage_history  # noqa: E402
from src.ingest.replay_reader import read_records  # noqa: E402
from src.reliability.constants import group_for  # noqa: E402
from src.reliability.service import evaluate as evaluate_reliability  # noqa: E402

TARGET = "synth-primary"
DEFAULT_FIXTURE = ROOT / "tests" / "fixtures" / "synthetic_dense.jsonl"
DEFAULT_MANIFEST = ROOT / "manifests" / "synthetic_001.json"
DEFAULT_OUT = ROOT / "results" / "synthetic_ess.json"


def _parse(value: Any) -> datetime:
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _floor(moment: datetime) -> datetime:
    return moment.replace(minute=0, second=0, microsecond=0)


def _hourly(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the ESS snapshot at every clock hour covered by the target."""

    target_hours = sorted(
        {
            _floor(_parse(record["event_time"]))
            for record in records
            if record.get("device_id") == TARGET
        }
    )
    snapshots: list[dict[str, Any]] = []
    for cutoff in target_hours:
        prefix = [
            record
            for record in records
            if _floor(_parse(record["event_time"])) <= cutoff
        ]
        prefix.sort(key=lambda record: _parse(record["event_time"]))
        prefix_records, independence_map, common_mode = evaluate_reliability(prefix)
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
        available = sorted(
            device for device, record in reliability.items() if record.availability_mask
        )
        snapshots.append(
            {
                "hour": cutoff.isoformat(),
                "ess": ess,
                "terms": terms,
                "consistency": consistency,
                "independence_map": dict(independence_map),
                "common_mode": common_mode,
                "available": available,
                "missing": sorted(set(reliability) - set(available)),
            }
        )
    return snapshots


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", default=str(DEFAULT_FIXTURE))
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args(argv)

    records = read_records(args.fixture)
    manifest = load_manifest(args.manifest)
    snapshots = _hourly(records)
    values = [float(snapshot["ess"]) for snapshot in snapshots]

    payload = {
        "schema_version": "floodgate.synthetic_ess.v1",
        "commit": git_commit(),
        "seed": int(manifest["seed"]),
        "manifest_id": str(manifest["manifest_id"]),
        "data_version": str(manifest["data_version"]),
        "fixture": str(Path(args.fixture).resolve().relative_to(ROOT)),
        "target": TARGET,
        "hours": len(snapshots),
        "ess_min": min(values),
        "ess_median": statistics.median(values),
        "ess_max": max(values),
        "n_distinct": len({round(value, 6) for value in values}),
        "n_below_ess_min": sum(1 for value in values if value < 0.5),
        "n_zero": sum(1 for value in values if value == 0.0),
        "snapshots": snapshots,
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(f"fixture            : {payload['fixture']}")
    print(f"commit             : {payload['commit']}")
    print(f"seed               : {payload['seed']}")
    print(f"manifest_id        : {payload['manifest_id']}")
    print(f"data_version       : {payload['data_version']}")
    print(f"hours              : {payload['hours']}")
    print(f"ESS min            : {payload['ess_min']:.6f}")
    print(f"ESS median         : {payload['ess_median']:.6f}")
    print(f"ESS max            : {payload['ess_max']:.6f}")
    print(f"n distinct         : {payload['n_distinct']}")
    print(f"n ESS < 0.5        : {payload['n_below_ess_min']}")
    print(f"n ESS == 0         : {payload['n_zero']}")
    print()
    focus = {24, 30, 36, 50}
    print("hour  ess     cov    fresh  health indep  cons   available")
    for snapshot in snapshots:
        moment = _parse(snapshot["hour"])
        hour = int((moment - _parse(snapshots[0]["hour"])).total_seconds() // 3600)
        if hour not in focus:
            continue
        terms = snapshot["terms"]
        print(
            f"h{hour:02d}  {snapshot['ess']:.4f}  {terms['coverage']:.3f}  "
            f"{terms['freshness']:.3f}  {terms['health']:.3f}  "
            f"{terms['independence']:.3f}  {terms['consistency']:.3f}  "
            f"{','.join(snapshot['available']) or '-'}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
