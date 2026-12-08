#!/usr/bin/env python3
"""P1 exit run: T-COMPOUND-01 for Arm 0 across all six fault classes.

For each manifest in ``manifests/*_001.json``:

1. replay the derived hero-window input through Arm 0 (threshold + rate-of-rise),
2. join each per-cycle decision to the committed truth label for that event hour,
3. compute the frozen EACM and write ``results/eacm/<manifest_id>.json``.

It also writes ``results/eacm/p1_arm0_eacm.md`` with the six-class table.  Every
number in the markdown is backed by a per-manifest result file carrying commit,
seed, manifest_id and data_version.

Arm 1 and Arm 2 are not run: they raise ``NotImplementedError`` in P1 by design.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import git_commit  # noqa: E402
from src.evaluate.eacm import compute_eacm, render_markdown  # noqa: E402
from src.harness import make_result, run_arm, write_result  # noqa: E402

DEFAULT_REPLAY = ROOT / "tests" / "fixtures" / "compound_replay.jsonl"
DEFAULT_LABELS = ROOT / "data" / "derived" / "labels" / "rajghat-1_hourly.jsonl"
DEFAULT_OUT = ROOT / "results" / "eacm"

FAULT_CLASS = {
    "random_001": "random_dropout",
    "correlated_001": "correlated_gateway",
    "stale_001": "stale_hold",
    "noise_001": "noise",
    "drift_001": "drift_bias",
    "compound_001": "compound",
}


def _floor_hour(value: str) -> str:
    moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return moment.replace(minute=0, second=0, microsecond=0).isoformat()


def load_labels(path: Path) -> dict[str, str]:
    labels: dict[str, str] = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            record = json.loads(line)
            labels[_floor_hour(record["event_time"])] = str(record["truth"])
    return labels


def read_cycles(path: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", default=str(DEFAULT_REPLAY))
    parser.add_argument("--labels", default=str(DEFAULT_LABELS))
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT))
    parser.add_argument("--manifests", default=str(ROOT / "manifests"))
    args = parser.parse_args(argv)

    replay = Path(args.replay)
    labels = load_labels(Path(args.labels))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    commit = git_commit()

    manifest_paths = sorted(
        path
        for path in Path(args.manifests).glob("*_001.json")
        if path.stem in FAULT_CLASS
    )
    if not manifest_paths:
        raise SystemExit(f"no P1 manifests found under {args.manifests}")

    summaries: list[dict[str, object]] = []
    for manifest_path in manifest_paths:
        outcome = run_arm(
            0,
            data_path=replay,
            manifest_path=manifest_path,
            output_dir=out_dir / manifest_path.stem,
            commit=commit,
        )
        cycles = read_cycles(outcome.artifacts.cycles_path)
        rows = []
        joined = 0
        unlabelled = 0
        for cycle in cycles:
            hour = _floor_hour(str(cycle["event_time"]))
            truth = labels.get(hour)
            if truth is None:
                unlabelled += 1
                continue
            joined += 1
            rows.append({"truth": truth, "action": cycle["action"]})
        matrix = compute_eacm(rows)
        result = make_result(
            outcome,
            eacm=matrix,
            extra={
                "fault_class": FAULT_CLASS[manifest_path.stem],
                "replay_path": str(replay.relative_to(ROOT)),
                "labels_path": str(Path(args.labels).relative_to(ROOT)),
                "cycles_joined": joined,
                "cycles_unlabelled": unlabelled,
                "arm1_status": "NOT_IMPLEMENTED_P2",
                "arm2_status": "NOT_IMPLEMENTED_P2",
            },
        )
        result_path = write_result(out_dir / f"{manifest_path.stem}.json", result)
        summaries.append(
            {
                "manifest_id": outcome.manifest.manifest_id,
                "fault_class": FAULT_CLASS[manifest_path.stem],
                "seed": outcome.seed,
                "data_version": outcome.manifest.data_version,
                "result_path": str(result_path.relative_to(ROOT)),
                "matrix": matrix,
            }
        )

    lines = [
        "# P1 exit — T-COMPOUND-01, Arm 0 (threshold + rate-of-rise)",
        "",
        f"- commit: `{commit}`",
        f"- replay: `{replay.relative_to(ROOT)}`",
        f"- labels: `{Path(args.labels).relative_to(ROOT)}`",
        "- arms 1/2: `NOT_IMPLEMENTED_P2` (wired, not run)",
        "- truth: CWC warning exceedance (>= 9.45 m); missing hour = `unknown`",
        "",
        "| fault class | truth | NO_WARNING | WARN | ABSTAIN | primary |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for summary in summaries:
        matrix = summary["matrix"]  # type: ignore[assignment]
        counts = matrix["counts"]  # type: ignore[index]
        for truth in ("flood", "no_flood", "unknown"):
            row = counts[truth]
            lines.append(
                f"| {summary['fault_class']} | {truth} | {row['NO_WARNING']} | "
                f"{row['WARN']} | {row['ABSTAIN']} | {matrix['primary_metric']} |"
            )
    lines.append("")
    lines.append("Primary = FALSE_CONFIDENCE + MISSED_FLOOD (lower is better).")
    lines.append("")
    for summary in summaries:
        matrix = summary["matrix"]  # type: ignore[assignment]
        lines.append(
            render_markdown(
                matrix,  # type: ignore[arg-type]
                title=f"{summary['fault_class']} ({summary['manifest_id']}, "
                f"seed {summary['seed']}) -> {summary['result_path']}",
            )
        )
        lines.append("")

    markdown_path = out_dir / "p1_arm0_eacm.md"
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"commit {commit}")
    for summary in summaries:
        matrix = summary["matrix"]  # type: ignore[assignment]
        print(
            f"{summary['fault_class']:>18}  primary={matrix['primary_metric']:>3}  "
            f"total={matrix['total']:>3}  -> {summary['result_path']}"
        )
    print(f"table -> {markdown_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
