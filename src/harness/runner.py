"""Three-arm dispatch and result-schema v1.

Every result file produced here carries the four T-CLAIM-01 provenance fields:
``commit``, ``seed``, ``manifest_id`` and ``data_version``.

Arm 0 is the P1 threshold + rate-of-rise engine. Arms 1 and 2 use one shared
deterministic GRU (trained once per process) and one shared rolling conformal
calibrator; they differ only in the decision layer: Arm 1 has no ESS and never
abstains, Arm 2 adds reliability, ESS, and the asymmetric abstain policy.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterable

import numpy as np

from src.calibration.conformal import ConformalCalibrator, regime_for
from src.config import ANCHOR, git_commit, load_manifest
from src.contracts import ESSTerms, FaultManifest, ForecastRecord
from src.decision import arm1, arm2
from src.decision.engine import RunArtifacts, run_arm0
from src.ess.consistency import (
    CONSISTENCY_TOLERANCE,
    CONSISTENCY_WINDOW_HOURS,
    cross_sensor_consistency,
)
from src.ess.score import compute_ess
from src.evaluate.eacm import compute_eacm
from src.failsafe.rule import evaluate_hard_rule
from src.faults import apply_manifest, write_injections
from src.forecast.dataset import build_dataset, build_live_windows
from src.forecast.gru import GRUConfig, predict, train
from src.ingest.replay_reader import read_records
from src.labels.episodes import labels_for_hours
from src.reliability.constants import group_for
from src.reliability.service import evaluate as evaluate_reliability

ARMS: tuple[int, int, int] = (0, 1, 2)
RESULT_SCHEMA_VERSION = "floodgate.result.v1"

# ADR-0018 Section 1: the primary C1 rule uses y_hat. The calibration-aware
# variant (U_{t+h} >= threshold) is an S10 ablation and stays off here.
# ADR-0023: when enabled, U is converted to a continuous flood probability with
# the sigmoid in src/decision/policy.py; CALIBRATION_SCALE is its width in m.
USE_UPPER_BOUND_DECISION = False
CALIBRATION_SCALE = 0.1

COST_MATRIX = {"c_FN": 100, "c_FP": 10, "c_A": 1}
# ADR-0022: the synthetic fixture shares the 9.45 m warning band on every
# station, so Arm 1/Arm 2 can look the target threshold up by device id.
THRESHOLDS = {
    ANCHOR.device_id: ANCHOR.stage_threshold_m,
    "synth-primary": ANCHOR.stage_threshold_m,
    "synth-redundant-01": ANCHOR.stage_threshold_m,
    "synth-redundant-02": ANCHOR.stage_threshold_m,
    "synth-upstream-01": ANCHOR.stage_threshold_m,
    "synth-upstream-02": ANCHOR.stage_threshold_m,
    "synth-upstream-03": ANCHOR.stage_threshold_m,
}

ROOT = Path(__file__).resolve().parents[2]
STAGE_FIXTURE = ROOT / "tests" / "fixtures" / "rajghat_1_stage.jsonl"
COMPOUND_REPLAY = ROOT / "tests" / "fixtures" / "compound_replay.jsonl"

ARM_DESCRIPTIONS = {
    0: "threshold + rate-of-rise only; no calibration, no ESS, no abstain",
    1: "GRU + rolling split-conformal; no ESS; no abstain",
    2: "GRU + rolling split-conformal + ESS + abstain",
}

_FORECAST_BUNDLE: dict[str, Any] | None = None


def _now() -> str:
    return datetime.now().astimezone().isoformat()


def _parse(value: Any) -> datetime:
    if isinstance(value, datetime):
        moment = value
    else:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError(f"timestamp has no offset: {value!r}")
    return moment


def _floor_hour(moment: datetime) -> datetime:
    return moment.replace(minute=0, second=0, microsecond=0)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _forecast_bundle() -> tuple[Any, dict[str, np.ndarray], ConformalCalibrator]:
    """Train the shared GRU once per process and fit the shared calibrator."""

    global _FORECAST_BUNDLE
    if _FORECAST_BUNDLE is None:
        dataset = build_dataset(stage_path=STAGE_FIXTURE)
        scaler = dataset.scaler
        config = GRUConfig(
            input_dim=dataset.x_train.shape[2],
            hidden_dim=16,
            epochs=6,
            batch_size=128,
        )
        y_train = (
            (dataset.y_train - scaler.stage_mean) / scaler.stage_std
        ).reshape(-1, 1)
        y_val = ((dataset.y_val - scaler.stage_mean) / scaler.stage_std).reshape(-1, 1)
        params, _history = train(
            dataset.x_train,
            y_train,
            config,
            x_val=dataset.x_val,
            y_val=y_val,
        )
        calibrator = ConformalCalibrator(alpha=0.1)
        if len(dataset.x_val):
            scaled = predict(params, dataset.x_val).reshape(-1)
            y_hat = scaled * scaler.stage_std + scaler.stage_mean
            for y_true, forecast in zip(dataset.y_val, y_hat):
                calibrator.add(float(forecast), float(y_true), float(forecast))
        _FORECAST_BUNDLE = {
            "scaler": scaler,
            "params": params,
            "calibrator": calibrator,
        }
    bundle = _FORECAST_BUNDLE
    return bundle["scaler"], bundle["params"], bundle["calibrator"]


def _stage_history(
    prefix: Iterable[dict[str, Any]], moment: datetime, window_hours: int
) -> dict[str, list[float | None]]:
    by_device: dict[str, dict[datetime, float | None]] = {}
    for record in prefix:
        hour = _floor_hour(_parse(record["event_time"]))
        raw = record.get("value")
        by_device.setdefault(str(record["device_id"]), {})[hour] = (
            None if raw is None else float(raw)
        )
    history: dict[str, list[float | None]] = {}
    anchor_hour = _floor_hour(moment)
    hours = [anchor_hour - timedelta(hours=offset) for offset in range(window_hours, -1, -1)]
    for device, values in by_device.items():
        history[device] = [values.get(hour) for hour in hours]
    return history


def _evidence_state(ess: float, undersampled: bool) -> str:
    if undersampled or ess < 0.5:
        return "INSUFFICIENT"
    if ess < 0.75:
        return "DEGRADED"
    return "SUFFICIENT"


def _run_model_arm(
    arm: int,
    *,
    data_path: str | Path,
    manifest_path: str | Path,
    output_dir: str | Path,
    seed: int,
    device_id: str | None,
    manifest: FaultManifest,
    apply_faults: bool = True,
    use_upper_bound_decision: bool | None = None,
    calibration_scale: float | None = None,
) -> RunArtifacts:
    effective_upper_bound = (
        USE_UPPER_BOUND_DECISION
        if use_upper_bound_decision is None
        else bool(use_upper_bound_decision)
    )
    effective_scale = (
        CALIBRATION_SCALE
        if calibration_scale is None
        else float(calibration_scale)
    )

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    clean_records = read_records(data_path)
    target = device_id or ANCHOR.device_id
    if not any(record.get("device_id") == target for record in clean_records):
        target = ANCHOR.device_id
    if apply_faults:
        records, injection_events = apply_manifest(clean_records, manifest)
    else:
        # ADR-0022: a fully-faulted fixture is used as-is; the manifest is the
        # declarative provenance record, not a second injection.
        records, injection_events = clean_records, []
    injections_path = out / "injections.ndjson"
    if injection_events:
        write_injections(injections_path, injection_events)
    else:
        injections_path.write_text("", encoding="utf-8")

    scaler, params, calibrator = _forecast_bundle()
    live = build_live_windows(records, device_id=target, scaler=scaler)

    forecast_by_index: dict[int, float] = {}
    usable = [index for index, row in enumerate(live) if row["last_valid_stage"] is not None]
    if usable:
        windows = np.stack([live[index]["window"] for index in usable])
        scaled = predict(params, windows).reshape(-1)
        for index, value in zip(usable, scaled):
            forecast_by_index[index] = float(value * scaler.stage_std + scaler.stage_mean)

    ordered = sorted(records, key=lambda record: _parse(record["event_time"]))
    cursor = 0
    prefix: list[dict[str, Any]] = []

    rows: list[dict[str, Any]] = []
    hard_rule_triggers = 0

    for index, live_row in enumerate(live):
        moment = _parse(live_row["event_time"])
        while cursor < len(ordered) and _parse(ordered[cursor]["event_time"]) <= moment:
            prefix.append(ordered[cursor])
            cursor += 1

        y_hat = forecast_by_index.get(
            index,
            0.0 if live_row["observed_stage"] is None else float(live_row["observed_stage"]),
        )
        reliability_records: dict[str, Any] = {}
        independence_map = {"PRIMARY": True, "REDUNDANT": True, "UPSTREAM": True}
        terms = {
            "coverage": 0.0,
            "freshness": 0.0,
            "health": 0.0,
            "independence": 0.0,
            "consistency": 0.0,
        }
        ess = 0.0

        if arm == 2 and prefix:
            prefix_records, independence_map, _common_mode = evaluate_reliability(prefix)
            for observation, record in zip(prefix, prefix_records):
                reliability_records[str(observation["device_id"])] = record
            role_map = {
                device: group_for(device) for device in reliability_records
            }
            history = _stage_history(prefix, moment, CONSISTENCY_WINDOW_HOURS)
            consistency = cross_sensor_consistency(
                reliability_records,
                history,
                role_map,
                window_hours=CONSISTENCY_WINDOW_HOURS,
                tolerance=CONSISTENCY_TOLERANCE,
            )
            ess, terms = compute_ess(
                reliability_records, independence_map, consistency, role_map
            )

        radius = calibrator.upper_bound(y_hat, y_hat)
        if radius is None:
            regime = "UNDERSAMPLED"
            upper = None
        else:
            regime = regime_for(y_hat)
            upper = float(radius)
        evidence = _evidence_state(ess, radius is None)

        forecast = ForecastRecord(
            issue_time=moment,
            target_node=target,
            horizon_steps=1,
            y_hat=y_hat,
            upper_bound_U=upper,
            alpha=0.1,
            calibration_regime=regime,  # type: ignore[arg-type]
            ess=ess,
            ess_terms=ESSTerms(
                coverage=terms["coverage"],
                freshness=terms["freshness"],
                health=terms["health"],
                independence=terms["independence"],
            ),
            evidence_state=evidence,  # type: ignore[arg-type]
            model_id="plain-gru",
            model_version="p2-s8",
        )

        if arm == 1:
            alert = arm1.decide(
                forecast,
                COST_MATRIX,
                THRESHOLDS,
                use_upper_bound_decision=effective_upper_bound,
                calibration_scale=effective_scale,
            )
        else:
            alert = arm2.decide(
                forecast,
                (ess, terms),
                reliability_records,
                independence_map,
                COST_MATRIX,
                THRESHOLDS,
                use_upper_bound_decision=effective_upper_bound,
                calibration_scale=effective_scale,
            )

        stage_m = live_row["observed_stage"]
        anchor_series = _stage_history(prefix, moment, 1).get(target, [None, None])
        rate = None
        if anchor_series[-1] is not None and anchor_series[-2] is not None:
            rate = float(anchor_series[-1]) - float(anchor_series[-2])
        hard = evaluate_hard_rule(
            stage_m=None if stage_m is None else float(stage_m),
            rate_of_rise_m_per_h=rate,
            stage_threshold_m=ANCHOR.stage_threshold_m,
            rise_threshold_m_per_h=ANCHOR.rise_threshold_m_per_h,
        )
        action = alert.action
        reason = alert.reason.value
        if hard.triggered:
            hard_rule_triggers += 1
            action = (
                "EMERGENCY"
                if stage_m is not None and float(stage_m) >= ANCHOR.danger_m
                else "WARNING"
            )
            reason = "HARD_RULE_TRIGGERED"

        rows.append(
            {
                "event_time": live_row["event_time"],
                "hour": live_row["event_time"],
                "device_id": target,
                "stage_m": stage_m,
                "missing": bool(live_row["missing"]),
                "y_hat": y_hat,
                "upper_bound_U": upper,
                "ess": ess,
                "calibration_regime": regime,
                "hard_rule_fired": bool(hard.triggered),
                "reason": reason,
                "action": action,
            }
        )

    cycles_path = out / "cycles.ndjson"
    with cycles_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, separators=(",", ":"), sort_keys=True) + "\n")

    alert_log = out / "alerts.ndjson"
    alert_log.write_text("", encoding="utf-8")
    determinism_hash = _sha256_file(cycles_path)
    ui_state_path = out / "ui" / "ui_state.json"

    meta = {
        "schema_version": "floodgate.run.v1",
        "generated_at": _now(),
        "arm": arm,
        "manifest_id": manifest.manifest_id,
        "data_version": manifest.data_version,
        "seed": seed,
        "manifest_seed": manifest.seed,
        "commit": git_commit(),
        "target_device": target,
        "rain_scenario": manifest.rain_scenario,
        "row_count": len(rows),
        "alert_count": len(rows),
        "hard_rule_triggers": hard_rule_triggers,
        "determinism_hash": determinism_hash,
        "use_upper_bound_decision": effective_upper_bound,
        "calibration_scale": effective_scale,
        "cost_matrix": COST_MATRIX,
        "thresholds": {"stage_threshold_m": ANCHOR.stage_threshold_m},
        "cycles": str(cycles_path),
    }
    meta_path = out / "run_meta.json"
    meta_path.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    return RunArtifacts(
        output_dir=out,
        alert_log=alert_log,
        injections=injections_path,
        cycles_path=cycles_path,
        meta_path=meta_path,
        ui_state_path=ui_state_path,
        determinism_hash=determinism_hash,
        row_count=len(rows),
        alert_count=len(rows),
        hard_rule_triggers=hard_rule_triggers,
        target_device=target,
        manifest_id=manifest.manifest_id,
        data_version=manifest.data_version,
        seed=seed,
        use_upper_bound_decision=effective_upper_bound,
        calibration_scale=effective_scale,
    )


def _truth_by_hour(data_path: str | Path, device_id: str) -> dict[datetime, str]:
    # ADR-0022: a fixture may carry an explicit ``truth_value`` (the generator's
    # clean base).  Labels must never be corrupted by an injected/observed
    # drift, so prefer it when present.  Real fixtures do not define it.
    series = [
        {
            "event_time": record["event_time"],
            "value": record.get("truth_value", record.get("value")),
        }
        for record in read_records(data_path)
        if record.get("device_id") == device_id
    ]
    labels = labels_for_hours(series, ANCHOR.warning_m)
    return {_floor_hour(label.event_time): label.truth.value for label in labels}


def _actions_from_cycles(
    cycles_path: str | Path, truth_by_hour: dict[datetime, str]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    actions: list[dict[str, Any]] = []
    eacm_rows: list[dict[str, str]] = []
    for line in Path(cycles_path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        hour = str(row.get("hour") or row["event_time"])
        truth = truth_by_hour.get(_floor_hour(_parse(row["event_time"])), "unknown")
        action = str(row["action"])
        actions.append(
            {
                "hour": hour,
                "action": action,
                "reason": str(row.get("reason", "")),
                "hard_rule_fired": bool(row.get("hard_rule_fired", False)),
                "ess": float(row.get("ess") or 0.0),
                "y_hat": float(row.get("y_hat") or 0.0),
            }
        )
        eacm_rows.append({"truth": truth, "action": action})
    return actions, compute_eacm(eacm_rows)


@dataclass(frozen=True)
class ArmOutcome:
    arm: int
    artifacts: RunArtifacts
    manifest: FaultManifest
    seed: int
    commit: str
    actions: list[dict[str, Any]] = field(default_factory=list)
    eacm: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        payload = {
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
            "actions": self.actions,
            "eacm": self.eacm,
            "cells": self.eacm.get("cells", {}) if self.eacm else {},
        }
        return payload


def run_arm(
    arm: int,
    *,
    data_path: str | Path,
    manifest_path: str | Path,
    output_dir: str | Path,
    seed: int | None = None,
    device_id: str | None = None,
    commit: str | None = None,
    apply_faults: bool = True,
    use_upper_bound_decision: bool | None = None,
    calibration_scale: float | None = None,
) -> ArmOutcome:
    """Run one arm end to end and attach its EACM cells and action stream."""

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
            apply_faults=apply_faults,
            write_ui=False,
        )
    else:
        artifacts = _run_model_arm(
            arm,
            data_path=data_path,
            manifest_path=manifest_path,
            output_dir=output_dir,
            seed=effective_seed,
            device_id=device_id,
            manifest=manifest,
            apply_faults=apply_faults,
            use_upper_bound_decision=use_upper_bound_decision,
            calibration_scale=calibration_scale,
        )

    truth = _truth_by_hour(data_path, artifacts.target_device)
    actions, eacm = _actions_from_cycles(artifacts.cycles_path, truth)
    return ArmOutcome(
        arm=arm,
        artifacts=artifacts,
        manifest=manifest,
        seed=effective_seed,
        commit=commit if commit is not None else git_commit(),
        actions=actions,
        eacm=eacm,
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
        "warning_m": ANCHOR.warning_m,
        "danger_m": ANCHOR.danger_m,
        "stage_threshold_m": ANCHOR.stage_threshold_m,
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


def _summary(payload: dict[str, Any]) -> dict[str, Any]:
    eacm = payload.get("eacm", {})
    cells = eacm.get("cells", {})
    action_counts: dict[str, int] = {}
    for row in payload.get("actions", []):
        action_counts[row["action"]] = action_counts.get(row["action"], 0) + 1
    return {
        "arm": payload["arm"],
        "manifest_id": payload["manifest_id"],
        "seed": payload["seed"],
        "data_version": payload["data_version"],
        "commit": payload["commit"],
        "cells": cells,
        "false_confidence": cells.get("FALSE_CONFIDENCE", 0),
        "missed_flood": cells.get("MISSED_FLOOD", 0),
        "primary_metric": eacm.get("primary_metric", 0),
        "action_counts": action_counts,
        "action_count": len(payload.get("actions", [])),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run one FloodGate experiment arm.")
    parser.add_argument("--arm", type=int, required=True, choices=list(ARMS))
    parser.add_argument("--manifest", required=True, help="manifest id, e.g. compound_001")
    parser.add_argument(
        "--data", default=str(COMPOUND_REPLAY), help="replay JSONL path"
    )
    parser.add_argument(
        "--fixture",
        default=None,
        help=(
            "fully-faulted fixture JSONL; used as-is (the manifest is declarative) "
            "and defaults the target to synth-primary"
        ),
    )
    parser.add_argument(
        "--device-id", default=None, help="target device id (default: anchor/fixture)"
    )
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument(
        "--results-dir", default=str(ROOT / "results" / "eacm"), help="result directory"
    )
    args = parser.parse_args(argv)

    manifest_id = Path(args.manifest).stem
    manifest_path = ROOT / "manifests" / f"{manifest_id}.json"
    output_dir = Path(args.results_dir) / f"arm{args.arm}_{manifest_id}"

    data_path = args.fixture or args.data
    apply_faults = args.fixture is None
    device_id = args.device_id
    if args.fixture and device_id is None:
        device_id = "synth-primary"

    from src.harness.result_writer import result_filename, write_arm_result

    outcome = run_arm(
        args.arm,
        data_path=data_path,
        manifest_path=manifest_path,
        output_dir=output_dir,
        seed=args.seed,
        device_id=device_id,
        apply_faults=apply_faults,
    )
    payload = make_result(outcome)
    name = result_filename(
        arm=payload["arm"],
        manifest_id=payload["manifest_id"],
        commit=payload["commit"],
        seed=payload["seed"],
    )
    path = write_arm_result(payload, Path(args.results_dir) / name)
    summary = _summary(payload)
    summary["result_path"] = str(path)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "ARM_DESCRIPTIONS",
    "ARMS",
    "RESULT_SCHEMA_VERSION",
    "USE_UPPER_BOUND_DECISION",
    "ArmOutcome",
    "make_result",
    "run_arm",
    "write_result",
]
