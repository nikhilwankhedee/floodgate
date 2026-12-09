"""S8 B.2: the three-arm harness runs end to end on the compound manifests."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "tests" / "fixtures" / "compound_replay.jsonl"
MANIFESTS = ROOT / "manifests"

RESULT_KEYS = {"arm", "manifest_id", "seed", "data_version", "commit", "cells", "actions"}


def _run(arm: int, manifest_id: str, tmp_path: Path) -> dict:
    from src.harness.runner import make_result, run_arm

    outcome = run_arm(
        arm,
        data_path=DATA,
        manifest_path=MANIFESTS / f"{manifest_id}.json",
        output_dir=tmp_path / f"arm{arm}-{manifest_id}",
    )
    return make_result(outcome)


def test_harness_arm0_runs_compound_001_manifest(tmp_path: Path) -> None:
    result = _run(0, "compound_001", tmp_path)
    assert RESULT_KEYS <= set(result)
    assert result["arm"] == 0
    assert result["cells"]["CORRECT_WARN"] >= 0
    assert result["actions"]


def test_harness_arm1_runs_compound_001_manifest(tmp_path: Path) -> None:
    result = _run(1, "compound_001", tmp_path)
    assert RESULT_KEYS <= set(result)
    assert result["arm"] == 1
    actions = {row["action"] for row in result["actions"]}
    assert "ABSTAIN" not in actions


def test_harness_arm2_runs_compound_001_manifest(tmp_path: Path) -> None:
    result = _run(2, "compound_001", tmp_path)
    assert RESULT_KEYS <= set(result)
    assert result["arm"] == 2
    actions = {row["action"] for row in result["actions"]}
    assert "ABSTAIN" in actions


def test_harness_arm1_and_arm2_differ_on_compound_003(tmp_path: Path) -> None:
    arm1 = _run(1, "compound_003", tmp_path)
    arm2 = _run(2, "compound_003", tmp_path)

    by_hour_1 = {row["hour"]: row["action"] for row in arm1["actions"]}
    by_hour_2 = {row["hour"]: row["action"] for row in arm2["actions"]}
    assert set(by_hour_1) == set(by_hour_2)
    differing = [
        hour
        for hour in by_hour_1
        if by_hour_1[hour] != by_hour_2[hour]
    ]
    assert differing, "Arm 1 and Arm 2 are identical on compound_003"
    assert any(by_hour_2[hour] == "ABSTAIN" for hour in differing)


def test_harness_result_file_schema_v1(tmp_path: Path) -> None:
    from src.harness.result_writer import result_filename, write_arm_result

    result = _run(2, "compound_001", tmp_path)
    for key in ("commit", "seed", "manifest_id", "data_version"):
        assert result[key], f"missing provenance field {key}"
    assert result["schema_version"] == "floodgate.result.v1"

    name = result_filename(
        arm=result["arm"],
        manifest_id=result["manifest_id"],
        commit=result["commit"],
        seed=result["seed"],
    )
    assert name.endswith(".json")
    path = write_arm_result(result, tmp_path / name)
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["cells"] == result["cells"]
    assert payload["actions"] == result["actions"]


def test_harness_use_upper_bound_flag_off_by_default() -> None:
    from src.harness.runner import USE_UPPER_BOUND_DECISION

    assert USE_UPPER_BOUND_DECISION is False
