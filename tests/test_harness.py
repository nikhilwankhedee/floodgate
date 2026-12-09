"""M7: three-arm harness skeleton and result-schema provenance."""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPLAY = ROOT / "tests" / "fixtures" / "replay_nominal.jsonl"
MANIFEST = ROOT / "manifests" / "compound_001.json"


def test_arm0_runs_and_result_carries_provenance(tmp_path) -> None:
    from src.harness import make_result, run_arm, write_result

    outcome = run_arm(
        0,
        data_path=REPLAY,
        manifest_path=MANIFEST,
        output_dir=tmp_path / "arm0",
    )
    result = make_result(outcome)
    for key in ("commit", "seed", "manifest_id", "data_version"):
        assert result[key], f"missing provenance field {key}"
    assert result["arm"] == 0
    assert result["run"]["alert_count"] > 0

    path = write_result(tmp_path / "result.json", result)
    assert path.exists()


@pytest.mark.parametrize("arm", [1, 2])
def test_arms_one_and_two_run(arm: int, tmp_path) -> None:
    from src.harness import make_result, run_arm

    outcome = run_arm(
        arm,
        data_path=REPLAY,
        manifest_path=MANIFEST,
        output_dir=tmp_path / f"arm{arm}",
    )
    result = make_result(outcome)
    assert result["arm"] == arm
    assert result["manifest_id"]
    assert result["cells"] is not None


def test_result_writer_rejects_missing_provenance(tmp_path) -> None:
    from src.harness import write_result

    with pytest.raises(ValueError):
        write_result(tmp_path / "bad.json", {"arm": 0})
