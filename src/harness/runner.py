"""Arm dispatch and result-schema v1.

Every result file produced here carries the four T-CLAIM-01 provenance fields:
``commit``, ``seed``, ``manifest_id`` and ``data_version``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.config import git_commit, load_manifest
from src.contracts import FaultManifest
from src.decision.engine import RunArtifacts, run_arm0

ARMS: tuple[int, int, int] = (0, 1, 2)
RESULT_SCHEMA_VERSION = "floodgate.result.v1"

ARM_DESCRIPTIONS = {
    0: "threshold + rate-of-rise only; no calibration, no ESS, no abstain",
    1: "GRU (or best baseline) + rolling split-conformal; no ESS; no abstain",
    2: "GRU (or best baseline) + rolling split-conformal + ESS + abstain",
}


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat()


@dataclass(frozen=True)
class ArmOutcome:
    arm: int
    artifacts: RunArtifacts
    manifest: FaultManifest
    seed: int
    commit: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_version": RESULT_SCHEMA_VERSION,
            "arm": self.arm,
            "arm_description": ARM_DESCRIPTIONS[self.arm],
            "commit": self.commit,
            "seed": self.seed,
            "manifest_id": self.manifest.manifest_id,
            "manifest_seed": self.manifest.seed,
            "data_version": self.manifest.data_version,
            "rain_scenario": self.manifest.rain_scenario,
            "run": self.artifacts.as_dict(),
        }


def run_arm(
    arm: int,
    *,
    data_path: str | Path,
    manifest_path: str | Path,
    output_dir: str | Path,
    seed: int | None = None,
    device_id: str | None = None,
    commit: str | None = None,
) -> ArmOutcome:
    """Run one arm.  Arms 1 and 2 are wired but deferred to P2."""

    if arm not in ARMS:
        raise ValueError(f"arm must be one of {ARMS}, got {arm!r}")

    manifest = FaultManifest.model_validate(load_manifest(manifest_path))
    effective_seed = int(manifest.seed if seed is None else seed)

    if arm == 0:
        artifacts = run_arm0(
            data_path=data_path,
            manifest_path=manifest_path,
            output_dir=output_dir,
            seed=effective_seed,
            device_id=device_id,
            apply_faults=True,
            write_ui=False,
        )
    elif arm == 1:
        raise NotImplementedError(
            "Arm 1 (calibrated model, no ESS/abstain) is wired but deferred to P2; "
            "P1 must not implement or import a model."
        )
    else:
        raise NotImplementedError(
            "Arm 2 (calibrated model + ESS + abstain) is wired but deferred to P2; "
            "P1 must not implement reliability/trust/fusion/abstain."
        )

    return ArmOutcome(
        arm=arm,
        artifacts=artifacts,
        manifest=manifest,
        seed=effective_seed,
        commit=commit if commit is not None else git_commit(),
    )


def make_result(
    outcome: ArmOutcome,
    *,
    eacm: dict[str, Any] | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a result-schema-v1 document from one arm run."""

    payload = outcome.as_dict()
    payload["generated_at"] = _now()
    payload["thresholds"] = {
        "warning_m": 9.45,
        "danger_m": 10.36,
        "stage_threshold_m": 9.45,
    }
    if eacm is not None:
        payload["eacm"] = eacm
    if extra:
        payload.update(extra)
    return payload


def write_result(path: str | Path, payload: dict[str, Any]) -> Path:
    """Write a result document as pretty JSON with any missing provenance flagged."""

    for key in ("commit", "seed", "manifest_id", "data_version"):
        if key not in payload:
            raise ValueError(f"result is missing required provenance field: {key}")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return target


__all__ = [
    "ARM_DESCRIPTIONS",
    "ARMS",
    "RESULT_SCHEMA_VERSION",
    "ArmOutcome",
    "make_result",
    "run_arm",
    "write_result",
]
