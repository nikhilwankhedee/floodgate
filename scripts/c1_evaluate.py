#!/usr/bin/env python3
"""S9 formal C1 evaluation: 4 manifests x 3 arms.

Reads the newest harness result for every (arm, manifest) pair, builds the
EACM table, the C1a/C1b verdicts and the Arm 1/Arm 2 Pareto points, and writes:

* results/c1_table.json
* results/c1_table.md
* results/pareto.json

With ``--cost-sweep`` it also re-runs Arm 1 and Arm 2 on compound_003 and
compound_003b under three cost matrices and writes results/cost_sensitivity.json.
Every point in that file carries commit, seed, manifest_id and data_version.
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
RESULTS = ROOT / "results"
MANIFESTS = ("compound_001", "compound_002", "compound_003", "compound_003b")
SYNTHETIC_MANIFESTS = ("synthetic_001",)
ARMS = (0, 1, 2)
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
COST_MATRICES = (
    {"c_FN": 100, "c_FP": 10, "c_A": 1},
    {"c_FN": 10, "c_FP": 1, "c_A": 1},
    {"c_FN": 1000, "c_FP": 10, "c_A": 1},
)


def _newest_result(arm: int, manifest_id: str) -> Path:
    candidates = sorted(
        (RESULTS / "eacm").glob(f"arm{arm}_{manifest_id}_*.json")
    )
    if not candidates:
        raise FileNotFoundError(
            f"no result for arm={arm} manifest={manifest_id}"
        )
    return max(candidates, key=lambda path: (path.stat().st_mtime_ns, path.name))


def _load_rows(manifests: tuple[str, ...] = MANIFESTS) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for manifest_id in manifests:
        for arm in ARMS:
            path = _newest_result(arm, manifest_id)
            payload = json.loads(path.read_text(encoding="utf-8"))
            eacm = payload["eacm"]
            cells = eacm["cells"]
            primary = int(cells["FALSE_CONFIDENCE"]) + int(cells["MISSED_FLOOD"])
            assert primary == int(eacm["primary_metric"])
            row: dict[str, Any] = {
                "manifest_id": manifest_id,
                "arm": int(arm),
                "commit": str(payload["commit"]),
                "seed": int(payload["seed"]),
                "data_version": str(payload["data_version"]),
                "result_path": str(path.relative_to(ROOT)),
                "primary_metric": primary,
                "abstain_rate": float(eacm["abstain_rate"]),
                "total": int(eacm["total"]),
            }
            for cell in CELL_ORDER:
                row[cell] = int(cells.get(cell, 0))
            rows.append(row)
    return rows


def _verdicts(
    rows: list[dict[str, Any]], manifests: tuple[str, ...] = MANIFESTS
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    by_key = {(row["manifest_id"], row["arm"]): row for row in rows}
    verdicts: list[dict[str, Any]] = []
    for manifest_id in manifests:
        arm1 = by_key[(manifest_id, 1)]
        arm2 = by_key[(manifest_id, 2)]
        delta_correct_warn = 0.10 * arm1["total"]
        verdict: dict[str, Any] = {
            "manifest_id": manifest_id,
            "c1a_pass": arm2["FALSE_CONFIDENCE"] < arm1["FALSE_CONFIDENCE"],
            "c1b_pass": arm2["MISSED_FLOOD"] <= arm1["MISSED_FLOOD"],
            "c1a_delta": arm2["FALSE_CONFIDENCE"] - arm1["FALSE_CONFIDENCE"],
            "c1b_delta": arm2["MISSED_FLOOD"] - arm1["MISSED_FLOOD"],
            "primary_arm1": arm1["primary_metric"],
            "primary_arm2": arm2["primary_metric"],
            "primary_improvement": arm1["primary_metric"] - arm2["primary_metric"],
            "correct_warn_arm1": arm1["CORRECT_WARN"],
            "correct_warn_arm2": arm2["CORRECT_WARN"],
            "correct_warn_delta_allowed": delta_correct_warn,
            "correct_warn_non_inferior": (
                arm2["CORRECT_WARN"] >= arm1["CORRECT_WARN"] - delta_correct_warn
            ),
            "false_alarm_arm1": arm1["FALSE_ALARM"],
            "false_alarm_arm2": arm2["FALSE_ALARM"],
            "false_alarm_non_inferior": (
                arm2["FALSE_ALARM"] <= arm1["FALSE_ALARM"]
            ),
        }
        verdicts.append(verdict)

    c1a_wins = sum(1 for verdict in verdicts if verdict["c1a_pass"])
    c1a_regressions = [
        verdict["manifest_id"]
        for verdict in verdicts
        if verdict["c1a_delta"] > 0
    ]
    aggregate = {
        "c1a_wins": c1a_wins,
        "c1a_regressions": c1a_regressions,
        "c1a_overall_pass": c1a_wins >= 3 and not c1a_regressions,
        "c1b_overall_pass": all(verdict["c1b_pass"] for verdict in verdicts),
        "correct_warn_all_non_inferior": all(
            verdict["correct_warn_non_inferior"] for verdict in verdicts
        ),
        "false_alarm_all_non_inferior": all(
            verdict["false_alarm_non_inferior"] for verdict in verdicts
        ),
    }
    return verdicts, aggregate


def _markdown_table(rows: list[dict[str, Any]]) -> str:
    header = (
        "| manifest | arm | FALSE_CONFIDENCE | MISSED_FLOOD | CORRECT_WARN | "
        "SAFE_ABSTAIN | CORRECT_ABSTAIN | COSTLY_ABSTAIN | FALSE_ALARM | "
        "UNSUPPORTED_WARN | primary_metric | abstain_rate |"
    )
    separator = (
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
    )
    lines = [header, separator]
    for row in rows:
        lines.append(
            "| {manifest_id} | {arm} | {FALSE_CONFIDENCE} | {MISSED_FLOOD} | "
            "{CORRECT_WARN} | {SAFE_ABSTAIN} | {CORRECT_ABSTAIN} | "
            "{COSTLY_ABSTAIN} | {FALSE_ALARM} | {UNSUPPORTED_WARN} | "
            "{primary_metric} | {abstain_rate:.4f} |".format(**row)
        )
    return "\n".join(lines)


def _verdict_markdown(
    verdicts: list[dict[str, Any]], aggregate: dict[str, Any]
) -> str:
    header = (
        "| manifest | C1a | C1b | C1a delta | C1b delta | "
        "primary Arm 1 | primary Arm 2 | primary improvement |"
    )
    separator = "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |"
    lines = [header, separator]
    for verdict in verdicts:
        lines.append(
            "| {manifest_id} | {c1a} | {c1b} | {c1a_delta:+d} | {c1b_delta:+d} | "
            "{primary_arm1} | {primary_arm2} | {primary_improvement:+d} |".format(
                c1a="PASS" if verdict["c1a_pass"] else "FAIL",
                c1b="PASS" if verdict["c1b_pass"] else "FAIL",
                **verdict,
            )
        )
    lines.append("")
    total = len(verdicts)
    lines.append(
        "Aggregate C1a: {status} ({wins}/{total} manifests, regressions: {regressions})".format(
            status="PASS" if aggregate["c1a_overall_pass"] else "FAIL",
            wins=aggregate["c1a_wins"],
            total=total,
            regressions=", ".join(aggregate["c1a_regressions"]) or "none",
        )
    )
    lines.append(
        "Aggregate C1b: {status} (Arm 2 MISSED_FLOOD <= Arm 1 on all {total} manifests)".format(
            status="PASS" if aggregate["c1b_overall_pass"] else "FAIL",
            total=total,
        )
    )
    lines.append(
        "Secondary CORRECT_WARN non-inferior: {status}; FALSE_ALARM non-inferior: {status2}".format(
            status="PASS" if aggregate["correct_warn_all_non_inferior"] else "FAIL",
            status2="PASS" if aggregate["false_alarm_all_non_inferior"] else "FAIL",
        )
    )
    return "\n".join(lines)


def _pareto(rows: list[dict[str, Any]]) -> dict[str, Any]:
    points = [
        {
            "manifest_id": row["manifest_id"],
            "arm": row["arm"],
            "abstain_rate": row["abstain_rate"],
            "false_confidence": row["FALSE_CONFIDENCE"],
        }
        for row in rows
        if row["arm"] in (1, 2)
    ]
    return {"schema_version": "floodgate.pareto.v1", "points": points}


def _pareto_markdown(points: list[dict[str, Any]]) -> str:
    lines = ["| manifest | arm | abstain_rate | FALSE_CONFIDENCE |", "| --- | ---: | ---: | ---: |"]
    for point in points:
        lines.append(
            "| {manifest_id} | {arm} | {abstain_rate:.4f} | {false_confidence} |".format(
                **point
            )
        )
    return "\n".join(lines)


def _cost_sweep() -> dict[str, Any]:
    import src.harness.runner as runner
    from src.decision.cost import threshold

    original = runner.COST_MATRIX
    points: list[dict[str, Any]] = []
    try:
        for matrix in COST_MATRICES:
            tag = "fn{fp}a{a}".format(
                fn=matrix["c_FN"], fp=matrix["c_FP"], a=matrix["c_A"]
            )
            p_star = threshold(matrix)
            runner.COST_MATRIX = dict(matrix)
            for manifest_id in ("compound_003", "compound_003b"):
                manifest_path = ROOT / "manifests" / f"{manifest_id}.json"
                for arm in (1, 2):
                    with tempfile.TemporaryDirectory() as tmp:
                        outcome = runner.run_arm(
                            arm,
                            data_path=ROOT / "tests" / "fixtures" / "compound_replay.jsonl",
                            manifest_path=manifest_path,
                            output_dir=Path(tmp) / f"arm{arm}_{manifest_id}_{tag}",
                        )
                        payload = runner.make_result(outcome)
                        cells = payload["cells"]
                        points.append(
                            {
                                "matrix": dict(matrix),
                                "matrix_tag": tag,
                                "p_star": p_star,
                                "manifest_id": manifest_id,
                                "arm": arm,
                                "commit": payload["commit"],
                                "seed": payload["seed"],
                                "data_version": payload["data_version"],
                                "primary_metric": int(cells["FALSE_CONFIDENCE"])
                                + int(cells["MISSED_FLOOD"]),
                                "abstain_rate": float(payload["eacm"]["abstain_rate"]),
                                "cells": {
                                    cell: int(cells.get(cell, 0))
                                    for cell in CELL_ORDER
                                },
                            }
                        )
    finally:
        runner.COST_MATRIX = original

    return {
        "schema_version": "floodgate.cost_sensitivity.v1",
        "generated_at": datetime.now().astimezone().isoformat(),
        "matrices": [dict(matrix) for matrix in COST_MATRICES],
        "points": points,
    }


def _cost_markdown(points: list[dict[str, Any]]) -> str:
    header = (
        "| matrix | p* | manifest | arm | CORRECT_WARN | FALSE_CONFIDENCE | "
        "MISSED_FLOOD | FALSE_ALARM | abstain_rate |"
    )
    separator = "| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |"
    lines = [header, separator]
    for point in points:
        matrix = point["matrix"]
        cells = point["cells"]
        lines.append(
            "| ({c_FN},{c_FP},{c_A}) | {p_star:.5f} | {manifest_id} | {arm} | "
            "{cw} | {fc} | {mf} | {fa} | {rate:.4f} |".format(
                c_FN=matrix["c_FN"],
                c_FP=matrix["c_FP"],
                c_A=matrix["c_A"],
                p_star=point["p_star"],
                manifest_id=point["manifest_id"],
                arm=point["arm"],
                cw=cells["CORRECT_WARN"],
                fc=cells["FALSE_CONFIDENCE"],
                mf=cells["MISSED_FLOOD"],
                fa=cells["FALSE_ALARM"],
                rate=point["abstain_rate"],
            )
        )
    return "\n".join(lines)


def _synthetic_gate(
    rows: list[dict[str, Any]], verdicts: list[dict[str, Any]]
) -> dict[str, Any]:
    """A.4 non-degeneracy gate on the ADR-0022 synthetic fixture."""

    ess_path = RESULTS / "synthetic_ess.json"
    ess = json.loads(ess_path.read_text(encoding="utf-8"))
    by_arm = {row["arm"]: row for row in rows}
    arm2 = by_arm[2]
    arm2_payload = json.loads(
        (ROOT / arm2["result_path"]).read_text(encoding="utf-8")
    )
    start = datetime.fromisoformat("2025-06-01T00:00:00+05:30")

    def _hour(row: dict[str, Any]) -> int:
        return int(
            (datetime.fromisoformat(str(row["hour"])) - start).total_seconds() // 3600
        )

    abstain_window = sum(
        1
        for row in arm2_payload["actions"]
        if 24 <= _hour(row) <= 36 and str(row["action"]) == "ABSTAIN"
    )
    verdict = verdicts[0]
    gate = {
        "ng1_median_ess_gt_0_5": {
            "pass": float(ess["ess_median"]) > 0.5,
            "observed": float(ess["ess_median"]),
        },
        "ng2_arm2_abstain_rate_lt_0_5": {
            "pass": float(arm2["abstain_rate"]) < 0.5,
            "observed": float(arm2["abstain_rate"]),
        },
        "ng3_arm2_correct_warn_ge_1": {
            "pass": int(arm2["CORRECT_WARN"]) >= 1,
            "observed": int(arm2["CORRECT_WARN"]),
        },
        "ng4_arm2_correct_silence_ge_1": {
            "pass": int(arm2_payload["cells"].get("CORRECT_SILENCE", 0)) >= 1,
            "observed": int(arm2_payload["cells"].get("CORRECT_SILENCE", 0)),
        },
        "ng5_arm2_abstain_h24_36_ge_1": {
            "pass": abstain_window >= 1,
            "observed": abstain_window,
        },
        "c1a_arm2_fc_lt_arm1_fc": {
            "pass": bool(verdict["c1a_pass"]),
            "observed": int(verdict["c1a_delta"]),
        },
        "c1b_arm2_mf_le_arm1_mf": {
            "pass": bool(verdict["c1b_pass"]),
            "observed": int(verdict["c1b_delta"]),
        },
    }
    return {
        "gate": gate,
        "all_pass": all(item["pass"] for item in gate.values()),
        "ess": {
            "min": float(ess["ess_min"]),
            "median": float(ess["ess_median"]),
            "max": float(ess["ess_max"]),
            "n_distinct": int(ess["n_distinct"]),
            "n_below_0_5": int(ess["n_below_ess_min"]),
        },
        "commit": str(arm2["commit"]),
        "seed": int(arm2["seed"]),
        "manifest_id": str(arm2["manifest_id"]),
        "data_version": str(arm2["data_version"]),
    }


def _synthetic_markdown(
    rows: list[dict[str, Any]],
    verdicts: list[dict[str, Any]],
    gate: dict[str, Any],
) -> str:
    lines = [
        "# S10 synthetic C1 evaluation (ADR-0022)",
        "",
        f"Provenance: commit `{gate['commit']}`, seed {gate['seed']}, "
        f"manifest `{gate['manifest_id']}`, data_version `{gate['data_version']}`.",
        "",
        "## EACM table",
        "",
        _markdown_table(rows),
        "",
        "## C1 verdicts",
        "",
        _verdict_markdown(verdicts, {
            "c1a_overall_pass": verdicts[0]["c1a_pass"],
            "c1a_wins": 1 if verdicts[0]["c1a_pass"] else 0,
            "c1a_regressions": [] if verdicts[0]["c1a_delta"] <= 0 else ["synthetic_001"],
            "c1b_overall_pass": verdicts[0]["c1b_pass"],
            "correct_warn_all_non_inferior": verdicts[0]["correct_warn_non_inferior"],
            "false_alarm_all_non_inferior": verdicts[0]["false_alarm_non_inferior"],
        }),
        "",
        "## A.4 non-degeneracy gate",
        "",
        "| gate | observed | verdict |",
        "| --- | ---: | --- |",
    ]
    for name, item in gate["gate"].items():
        lines.append(f"| {name} | {item['observed']} | "
                     f"{'PASS' if item['pass'] else 'FAIL'} |")
    ess = gate["ess"]
    lines += [
        "",
        f"ESS min/median/max = {ess['min']:.6f} / {ess['median']:.6f} / "
        f"{ess['max']:.6f}; n_distinct = {ess['n_distinct']}; "
        f"n<0.5 = {ess['n_below_0_5']}.",
        "",
        f"A.4 RESULT: {'PASS' if gate['all_pass'] else 'FAIL'}",
        "",
    ]
    return "\n".join(lines)


def _run_synthetic() -> int:
    rows = _load_rows(SYNTHETIC_MANIFESTS)
    verdicts, _aggregate = _verdicts(rows, SYNTHETIC_MANIFESTS)
    gate = _synthetic_gate(rows, verdicts)
    table_md = _markdown_table(rows)
    verdict_md = _verdict_markdown(verdicts, {
        "c1a_overall_pass": verdicts[0]["c1a_pass"],
        "c1a_wins": 1 if verdicts[0]["c1a_pass"] else 0,
        "c1a_regressions": [] if verdicts[0]["c1a_delta"] <= 0 else ["synthetic_001"],
        "c1b_overall_pass": verdicts[0]["c1b_pass"],
        "correct_warn_all_non_inferior": verdicts[0]["correct_warn_non_inferior"],
        "false_alarm_all_non_inferior": verdicts[0]["false_alarm_non_inferior"],
    })

    RESULTS.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "floodgate.synthetic_c1.v1",
        "generated_at": datetime.now().astimezone().isoformat(),
        "manifests": list(SYNTHETIC_MANIFESTS),
        "arms": list(ARMS),
        "rows": rows,
        "verdicts": verdicts,
        "gate": gate,
    }
    (RESULTS / "synthetic_c1_table.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (RESULTS / "synthetic_c1_table.md").write_text(
        _synthetic_markdown(rows, verdicts, gate), encoding="utf-8"
    )

    print("## Synthetic EACM table")
    print(table_md)
    print()
    print("## Synthetic C1 verdicts")
    print(verdict_md)
    print()
    print("## A.4 non-degeneracy gate")
    for name, item in gate["gate"].items():
        print(f"{name}: observed={item['observed']} "
              f"{'PASS' if item['pass'] else 'FAIL'}")
    ess = gate["ess"]
    print(f"ESS min/median/max = {ess['min']:.6f} / {ess['median']:.6f} / "
          f"{ess['max']:.6f}; n_distinct={ess['n_distinct']}; "
          f"n<0.5={ess['n_below_0_5']}")
    print(f"A.4 RESULT: {'PASS' if gate['all_pass'] else 'FAIL'}")
    return 0 if gate["all_pass"] else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the S9 C1 evaluation tables.")
    parser.add_argument(
        "--cost-sweep",
        action="store_true",
        help="re-run Arm 1/2 on compound_003 and compound_003b under three matrices",
    )
    parser.add_argument(
        "--synthetic",
        action="store_true",
        help="evaluate only synthetic_001 and the A.4 non-degeneracy gate",
    )
    args = parser.parse_args(argv)

    if args.synthetic:
        return _run_synthetic()

    rows = _load_rows()
    verdicts, aggregate = _verdicts(rows)
    pareto = _pareto(rows)

    table_md = _markdown_table(rows)
    verdict_md = _verdict_markdown(verdicts, aggregate)
    pareto_md = _pareto_markdown(pareto["points"])

    table_payload = {
        "schema_version": "floodgate.c1_table.v1",
        "generated_at": datetime.now().astimezone().isoformat(),
        "manifests": list(MANIFESTS),
        "arms": list(ARMS),
        "rows": rows,
        "verdicts": verdicts,
        "aggregate": aggregate,
        "pareto": pareto,
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "c1_table.json").write_text(
        json.dumps(table_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (RESULTS / "c1_table.md").write_text(
        "# S9 C1 evaluation\n\n## EACM table\n\n"
        + table_md
        + "\n\n## C1 verdicts\n\n"
        + verdict_md
        + "\n",
        encoding="utf-8",
    )
    (RESULTS / "pareto.json").write_text(
        json.dumps(pareto, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    print("## EACM table")
    print(table_md)
    print()
    print("## C1 verdicts")
    print(verdict_md)
    print()
    print("## Pareto (Arm 1 and Arm 2: abstain_rate vs FALSE_CONFIDENCE)")
    print(pareto_md)

    if args.cost_sweep:
        sweep = _cost_sweep()
        (RESULTS / "cost_sensitivity.json").write_text(
            json.dumps(sweep, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        print()
        print("## Cost sensitivity")
        print(_cost_markdown(sweep["points"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
