"""T-REPLAY-01 deterministic replay.

Two runs of the same replay + manifest + seed must produce a byte-identical
alert log.  The seed is threaded through the cycle so P2 components can use it
without changing the harness; in P1 it drives only the UUID4 identifiers and the
fault-draw seed is the manifest's own ``seed``.
"""

from __future__ import annotations

from pathlib import Path

from src.decision.engine import run_arm0


def run_replay(
    *,
    data_path: str | Path,
    manifest_path: str | Path,
    seed: int,
    output_dir: str | Path,
    device_id: str | None = None,
) -> Path:
    artifacts = run_arm0(
        data_path=data_path,
        manifest_path=manifest_path,
        output_dir=output_dir,
        seed=int(seed),
        device_id=device_id,
        apply_faults=True,
        write_ui=False,
    )
    return artifacts.alert_log


__all__ = ["run_replay"]
