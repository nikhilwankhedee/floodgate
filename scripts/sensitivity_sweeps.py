#!/usr/bin/env python3
"""S10 Part B sensitivity sweeps (ADR-0022 / ADR-0023).

Three independent sweeps, all re-running the real harness:

* B.1 ``--ess-min``      : Arm 2 ESS_MIN in {0.3, 0.4, 0.5, 0.6, 0.7}
* B.2 ``--weights``      : PRIMARY independence weight in {0.33, 0.5, 0.67, 0.8}
* B.3 ``--continuous``   : USE_UPPER_BOUND_DECISION=True, three cost matrices

B.1/B.2 run Arm 2 only and compare it to one Arm 1 baseline per manifest.  B.3
runs both Arms 1 and 2 under the sigmoid-probability variant from
``src/decision/policy.py``.  Every row carries ``commit``, ``seed``,
``manifest_id`` and ``data_version`` copied from the harness result, so each
number traces back to a committed run.

Run one sweep at a time, for example::

    python scripts/sensitivity_sweeps.py --ess-min
    python scripts/sensitivity_sweeps.py --weights
    python scripts/sensitivity_sweeps.py --continuous
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import src.ess.constants as ess_constants  # noqa: E402
import src.ess.coverage as coverage  # noqa: E402
import src.harness.runner as runner  # noqa: E402
from src.decision.cost import threshold  # noqa: E402

RESULTS = ROOT / "results"
FIXTURE = ROOT / "tests" / "fixtures" / "synthetic_dense.jsonl"
COMPOUND = ROOT / "tests" / "fixtures" / "compound_replay.jsonl"
MANIFESTS = ("compound_003", "synthetic_001")
ESS_MIN_VALUES = (0.3, 0.4, 0.5, 0.6, 0.7)
PRIMARY_WEIGHTS = (0.33, 0.5, 0.67, 0.8)
COST_MATRICES = (
    {"c_FN": 100, "c_FP": 10, "c_A": 1},
    {"c_FN": 10, "c_FP": 1, "c_A": 1},
    {"c_FN": 1000, "c_FP": 10, "c_A": 1},
)
CELL_ORDER = (
    "FALSE_CONFIDENCE",
    "MISSED_FLOOD",
    "CORRECT_WARN",
    "SAFE_ABSTAIN",
    "CORRECT_ABSTAIN",
    "COSTLY_ABSTAIN",
    "FALSE_ALARM",
    "UNSUPPORTED_WARN",
)
SIGMOID_SCALE = 0.1


def _paths(manifest_id: str) -> tuple[Path, bool, str | None]:
    if manifest_id == "synthetic_001":
        return FIXTURE, False, "synth-primary"
    return COMPOUND, True, None


def _run(
    manifest_id: str,
    arm: int,
    *,
    use_upper_bound_decision: bool = False,
    calibration_scale: float = SIGMOID_SCALE,
) -> dict[str, Any]:
    """Run one arm and return cells + provenance (no result file is written)."""

    data_path, apply_faults, device_id = _paths(manifest_id)
    with tempfile.TemporaryDirectory() as tmp:
        outcome = runner.run_arm(
            arm,
            data_path=data_path,
            manifest_path=ROOT / "manifests" / f"{manifest_id}.json",
            output_dir=Path(tmp) / f"arm{arm}_{manifest_id}",
            device_id=device_id,
            apply_faults=apply_faults,
            use_upper_bound_decision=use_upper_bound_decision,
            calibration_scale=calibration_scale,
        )
        payload = runner.make_result(outcome)
    cells = payload["eacm"]["cells"]
    return {
        "manifest_id": manifest_id,
        "arm": int(arm),
        "commit": str(payload["commit"]),
        "seed": int(payload["seed"]),
        "data_version": str(payload["data_version"]),
        "determinism_hash": str(payload["run"]["determinism_hash"]),
        "use_upper_bound_decision": bool(
            payload["run"].get("use_upper_bound_decision", False)
        ),
        "calibration_scale": float(
            payload["run"].get("calibration_scale", SIGMOID_SCALE)
        ),
        "cost_matrix": dict(payload["run"].get("cost_matrix", {})),
        "primary_metric": int(payload["eacm"]["primary_metric"]),
        "abstain_rate": float(payload["eacm"]["abstain_rate"]),
        "total": int(payload["eacm"]["total"]),
        "cells": {cell: int(cells.get(cell, 0)) for cell in CELL_ORDER},
    }


def _verdict(arm1: dict[str, Any], arm2: dict[str, Any]) -> dict[str, Any]:
    c1a_delta = arm2["cells"]["FALSE_CONFIDENCE"] - arm1["cells"]["FALSE_CONFIDENCE"]
    c1b_delta = arm2["cells"]["MISSED_FLOOD"] - arm1["cells"]["MISSED_FLOOD"]
    return {
        "c1a_pass": c1a_delta < 0,
        "c1b_pass": c1b_delta <= 0,
        "c1a_delta": c1a_delta,
        "c1b_delta": c1b_delta,
        "correct_warn_arm1": arm1["cells"]["CORRECT_WARN"],
        "correct_warn_arm2": arm2["cells"]["CORRECT_WARN"],
        "false_alarm_arm1": arm1["cells"]["FALSE_ALARM"],
        "false_alarm_arm2": arm2["cells"]["FALSE_ALARM"],
    }


def _write(name: str, payload: dict[str, Any]) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / name
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def _baselines() -> dict[str, dict[str, Any]]:
    return {manifest_id: _run(manifest_id, 1) for manifest_id in MANIFESTS}


def ess_min_sweep() -> int:
    baselines = _baselines()
    original = (runner.__dict__.get("ESS_MIN"), ess_constants.ESS_MIN)
    import src.decision.arm2 as arm2

    original_arm2 = arm2.ESS_MIN
    points: list[dict[str, Any]] = []
    try:
        for ess_min in ESS_MIN_VALUES:
            arm2.ESS_MIN = ess_min
            ess_constants.ESS_MIN = ess_min
            for manifest_id in MANIFESTS:
                arm2_row = _run(manifest_id, 2)
                verdict = _verdict(baselines[manifest_id], arm2_row)
                points.append(
                    {
                        "manifest_id": manifest_id,
                        "ess_min": ess_min,
                        "arm2": arm2_row,
                        "arm1_baseline": baselines[manifest_id],
                        "verdict": verdict,
                    }
                )
    finally:
        arm2.ESS_MIN = original_arm2
        ess_constants.ESS_MIN = original[1]

    payload = {
        "schema_version": "floodgate.ess_min_sweep.v1",
        "generated_at": datetime.now().astimezone().isoformat(),
        "description": "Arm 2 ESS_MIN sweep on compound_003 and synthetic_001",
        "ess_min_values": list(ESS_MIN_VALUES),
        "points": points,
    }
    path = _write("ess_min_sweep.json", payload)

    print("| manifest | ESS_MIN | Arm 2 abstain | FC | MF | CW | C1a | C1b |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |")
    for point in points:
        arm2_row = point["arm2"]
        verdict = point["verdict"]
        print(
            "| {manifest} | {ess_min:.2f} | {rate:.4f} | {fc} | {mf} | {cw} | "
            "{c1a} | {c1b} |".format(
                manifest=point["manifest_id"],
                ess_min=point["ess_min"],
                rate=arm2_row["abstain_rate"],
                fc=arm2_row["cells"]["FALSE_CONFIDENCE"],
                mf=arm2_row["cells"]["MISSED_FLOOD"],
                cw=arm2_row["cells"]["CORRECT_WARN"],
                c1a="PASS" if verdict["c1a_pass"] else "FAIL",
                c1b="PASS" if verdict["c1b_pass"] else "FAIL",
            )
        )
    print(f"wrote {path.relative_to(ROOT)}")
    return 0


def weights_sweep() -> int:
    baselines = _baselines()
    original = dict(coverage.ROLE_WEIGHTS)
    original_constants = dict(ess_constants.ROLE_WEIGHTS)
    points: list[dict[str, Any]] = []
    try:
        for primary in PRIMARY_WEIGHTS:
            others = (1.0 - primary) / 2.0
            weights = {
                "PRIMARY": primary,
                "REDUNDANT": others,
                "UPSTREAM": others,
            }
            coverage.ROLE_WEIGHTS = dict(weights)
            ess_constants.ROLE_WEIGHTS = dict(weights)
            for manifest_id in MANIFESTS:
                arm2_row = _run(manifest_id, 2)
                verdict = _verdict(baselines[manifest_id], arm2_row)
                points.append(
                    {
                        "manifest_id": manifest_id,
                        "weights": dict(weights),
                        "arm2": arm2_row,
                        "arm1_baseline": baselines[manifest_id],
                        "verdict": verdict,
                    }
                )
    finally:
        coverage.ROLE_WEIGHTS = original
        ess_constants.ROLE_WEIGHTS = original_constants

    payload = {
        "schema_version": "floodgate.independence_weighting_sweep.v1",
        "generated_at": datetime.now().astimezone().isoformat(),
        "description": (
            "Arm 2 role-weight sweep; REDUNDANT = UPSTREAM = (1 - PRIMARY) / 2"
        ),
        "primary_weights": list(PRIMARY_WEIGHTS),
        "points": points,
    }
    path = _write("independence_weighting_sweep.json", payload)

    print("| manifest | PRIMARY | REDUNDANT | UPSTREAM | Arm 2 abstain | FC | MF | CW | C1a | C1b |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |")
    for point in points:
        arm2_row = point["arm2"]
        verdict = point["verdict"]
        weights = point["weights"]
        print(
            "| {manifest} | {p:.2f} | {r:.3f} | {u:.3f} | {rate:.4f} | {fc} | "
            "{mf} | {cw} | {c1a} | {c1b} |".format(
                manifest=point["manifest_id"],
                p=weights["PRIMARY"],
                r=weights["REDUNDANT"],
                u=weights["UPSTREAM"],
                rate=arm2_row["abstain_rate"],
                fc=arm2_row["cells"]["FALSE_CONFIDENCE"],
                mf=arm2_row["cells"]["MISSED_FLOOD"],
                cw=arm2_row["cells"]["CORRECT_WARN"],
                c1a="PASS" if verdict["c1a_pass"] else "FAIL",
                c1b="PASS" if verdict["c1b_pass"] else "FAIL",
            )
        )
    print(f"wrote {path.relative_to(ROOT)}")
    return 0


def continuous_sweep() -> int:
    original = runner.COST_MATRIX
    points: list[dict[str, Any]] = []
    matrices: list[dict[str, Any]] = []
    try:
        for matrix in COST_MATRICES:
            runner.COST_MATRIX = dict(matrix)
            p_star = threshold(matrix)
            matrix_points: dict[str, dict[int, dict[str, Any]]] = {}
            for manifest_id in MANIFESTS:
                matrix_points[manifest_id] = {}
                for arm in (1, 2):
                    row = _run(
                        manifest_id,
                        arm,
                        use_upper_bound_decision=True,
                        calibration_scale=SIGMOID_SCALE,
                    )
                    row["p_star"] = p_star
                    row["matrix"] = dict(matrix)
                    matrix_points[manifest_id][arm] = row
                    points.append(row)
                verdict = _verdict(
                    matrix_points[manifest_id][1], matrix_points[manifest_id][2]
                )
                matrices.append(
                    {
                        "manifest_id": manifest_id,
                        "matrix": dict(matrix),
                        "p_star": p_star,
                        "verdict": verdict,
                    }
                )
    finally:
        runner.COST_MATRIX = original

    payload = {
        "schema_version": "floodgate.continuous_prob_cost_sensitivity.v1",
        "generated_at": datetime.now().astimezone().isoformat(),
        "description": (
            "sigmoid p_flood = 1/(1+exp(-(U-threshold)/scale)); scale=0.1 m; "
            "USE_UPPER_BOUND_DECISION=True"
        ),
        "calibration_scale": SIGMOID_SCALE,
        "matrices": [dict(matrix) for matrix in COST_MATRICES],
        "points": points,
        "verdicts": matrices,
    }
    path = _write("continuous_prob_cost_sensitivity.json", payload)

    print("| manifest | arm | matrix | p* | FC | MF | CW | FA | abstain |")
    print("| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for row in points:
        matrix = row["matrix"]
        print(
            "| {manifest} | {arm} | ({fn},{fp},{a}) | {p:.5f} | {fc} | {mf} | "
            "{cw} | {fa} | {rate:.4f} |".format(
                manifest=row["manifest_id"],
                arm=row["arm"],
                fn=matrix["c_FN"],
                fp=matrix["c_FP"],
                a=matrix["c_A"],
                p=row["p_star"],
                fc=row["cells"]["FALSE_CONFIDENCE"],
                mf=row["cells"]["MISSED_FLOOD"],
                cw=row["cells"]["CORRECT_WARN"],
                fa=row["cells"]["FALSE_ALARM"],
                rate=row["abstain_rate"],
            )
        )
    print()
    print("| manifest | matrix | C1a | C1b | C1a delta | C1b delta |")
    print("| --- | --- | --- | --- | ---: | ---: |")
    for item in matrices:
        verdict = item["verdict"]
        matrix = item["matrix"]
        print(
            "| {manifest} | ({fn},{fp},{a}) | {c1a} | {c1b} | {da:+d} | {db:+d} |".format(
                manifest=item["manifest_id"],
                fn=matrix["c_FN"],
                fp=matrix["c_FP"],
                a=matrix["c_A"],
                c1a="PASS" if verdict["c1a_pass"] else "FAIL",
                c1b="PASS" if verdict["c1b_pass"] else "FAIL",
                da=verdict["c1a_delta"],
                db=verdict["c1b_delta"],
            )
        )
    print(f"wrote {path.relative_to(ROOT)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--ess-min", action="store_true", help="B.1 ESS_MIN sweep")
    group.add_argument("--weights", action="store_true", help="B.2 weighting sweep")
    group.add_argument(
        "--continuous", action="store_true", help="B.3 continuous-probability sweep"
    )
    args = parser.parse_args(argv)
    if args.ess_min:
        return ess_min_sweep()
    if args.weights:
        return weights_sweep()
    return continuous_sweep()


if __name__ == "__main__":
    raise SystemExit(main())
