"""T-REPLAY-01: two identical replays must produce a byte-identical alert log.

RED at P0: src.decision.replay is intentionally not implemented.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.safety_spine

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "tests" / "fixtures" / "replay_nominal.jsonl"
MANIFEST = ROOT / "manifests" / "compound_001.json"


def test_T_REPLAY_01_byte_identical_alert_log(tmp_path) -> None:
    from src.decision.replay import run_replay

    first_log = Path(
        run_replay(
            data_path=DATA,
            manifest_path=MANIFEST,
            seed=42,
            output_dir=tmp_path / "run-1",
        )
    )
    second_log = Path(
        run_replay(
            data_path=DATA,
            manifest_path=MANIFEST,
            seed=42,
            output_dir=tmp_path / "run-2",
        )
    )

    assert first_log.exists(), "first replay produced no alert log"
    assert second_log.exists(), "second replay produced no alert log"

    first_bytes = first_log.read_bytes()
    second_bytes = second_log.read_bytes()

    assert first_bytes == second_bytes, (
        "T-REPLAY-01 violation: identical seed/manifest/input produced different "
        f"alert bytes ({hashlib.sha256(first_bytes).hexdigest()} vs "
        f"{hashlib.sha256(second_bytes).hexdigest()})"
    )
    assert first_bytes, "alert log is empty; replay did not exercise the decision path"
