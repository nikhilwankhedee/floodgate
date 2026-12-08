"""T-OFFLINE-01 alert path: local replay -> hard rule -> log -> alarm -> UI stub.

There is no socket import and no network call anywhere in this module or its
dependencies.  ``run_alert_path`` returns the alert-log path (the record of
every cycle, including ``NO_WARNING``).
"""

from __future__ import annotations

from pathlib import Path

from src.config import load_manifest
from src.decision.engine import run_arm0


def run_alert_path(
    *,
    data_path: str | Path,
    manifest_path: str | Path,
    output_dir: str | Path,
    device_id: str | None = None,
) -> Path:
    manifest = load_manifest(manifest_path)
    seed = int(manifest["seed"])
    artifacts = run_arm0(
        data_path=data_path,
        manifest_path=manifest_path,
        output_dir=output_dir,
        seed=seed,
        device_id=device_id,
        apply_faults=True,
        write_ui=True,
    )
    return artifacts.alert_log


__all__ = ["run_alert_path"]
