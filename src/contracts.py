"""FloodGate ICD contracts (P0).

Five Pydantic v2 models copied from the frozen ICDs in docs/ARCHITECTURE.md:

- SensorRecord       (ICD-1)
- ReliabilityRecord  (ICD-2)
- ForecastRecord     (ICD-3)
- AlertRecord        (ICD-4)
- FaultManifest      (docs/FAULT_MANIFEST_SCHEMA.md)

This module is contract code only. It contains no model, no forecasting, no
decision policy, and no I/O.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Callable, Literal, Protocol, Sequence

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    UUID4,
    ValidationError,
    model_validator,
)

# Reliability hard caps. The frozen ICD states the implication but does not
# publish numeric values; these conservative values are a P0 assumption and are
# recorded in the P0 assumptions list.
R_IMP = 0.35
R_STALE = 0.35

# The frozen ICD does not publish N_min. UNDERSAMPLED is treated as the
# < N_min regime; the numeric value is an evaluation-harness constant.
N_MIN_RESIDUALS = 30

UInt64 = Annotated[int, Field(ge=0, le=2**64 - 1)]

KNOWN_UNITS = frozenset({"m", "m3/s", "mm/hr", "mm/day"})


class SensorRecord(BaseModel):
    """ICD-1: sensor ingest -> event store."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    seq_id: UInt64
    device_id: str = Field(min_length=1)
    source_version: str = Field(min_length=1)
    variable: Literal["stage", "flow", "rainfall", "level"]
    unit: str = Field(min_length=1)
    value: float | None
    event_time: AwareDatetime
    arrival_time: AwareDatetime
    ingest_time: AwareDatetime
    clock_quality: Literal["GOOD", "DEGRADED", "UNKNOWN"]
    schema_version: str = Field(min_length=1)

    @model_validator(mode="before")
    @classmethod
    def _unknown_unit_is_not_rejection(cls, data: Any) -> Any:
        """ICD-1: unknown unit -> quality=UNKNOWN, not rejection."""
        if isinstance(data, dict):
            unit = data.get("unit")
            if unit is not None and unit not in KNOWN_UNITS:
                data = {**data, "clock_quality": "UNKNOWN"}
        return data


def validate_sensor_sequence(records: Sequence[SensorRecord]) -> None:
    """ICD-1: seq_id strictly increasing per device_id.

    This is a stream/store invariant, not a single-record invariant, so it lives
    in a helper rather than in a per-record validator.
    """
    last_seq: dict[str, int] = {}
    for record in records:
        previous = last_seq.get(record.device_id)
        if previous is not None and record.seq_id <= previous:
            raise ValueError(
                "seq_id must be strictly increasing per device_id: "
                f"device_id={record.device_id!r}, previous={previous}, "
                f"current={record.seq_id}"
            )
        last_seq[record.device_id] = record.seq_id


class TrustTerms(BaseModel):
    """ICD-2 trust terms. freshness is continuous; the rest are hard flags."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    freshness: float = Field(ge=0.0, le=1.0)
    range_ok: bool
    stuck: bool
    residual_ok: bool
    calibration_ok: bool


class ReliabilityRecord(BaseModel):
    """ICD-2: reliability layer -> fusion."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    seq_id: UInt64
    trust: float = Field(ge=0.0, le=1.0)
    trust_terms: TrustTerms
    availability_mask: bool
    age_seconds_monotonic: float = Field(ge=0.0)
    imputed: bool
    stale: bool
    common_mode_state: Literal["CLEAR", "SUSPECT", "CONFIRMED"]

    @model_validator(mode="after")
    def _hard_caps(self) -> "ReliabilityRecord":
        if self.imputed and self.trust > R_IMP:
            raise ValueError(
                f"ICD-2 violation: imputed=true requires trust <= r_imp ({R_IMP})"
            )
        if self.stale and self.trust > R_STALE:
            raise ValueError(
                f"ICD-2 violation: stale=true requires trust <= r_stale ({R_STALE})"
            )
        return self

    @property
    def cross_sensor_consistency_usable(self) -> bool:
        """ICD-2 hard switch: only CLEAR allows independent cross-sensor evidence."""
        return self.common_mode_state == "CLEAR"


class ESSTerms(BaseModel):
    """ICD-3 ESS terms: coverage, freshness, health, independence."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    coverage: float = Field(ge=0.0, le=1.0)
    freshness: float = Field(ge=0.0, le=1.0)
    health: float = Field(ge=0.0, le=1.0)
    independence: float = Field(ge=0.0, le=1.0)


class ForecastRecord(BaseModel):
    """ICD-3: forecaster -> calibration -> decision."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    issue_time: AwareDatetime
    target_node: str = Field(min_length=1)
    horizon_steps: int = Field(ge=1)
    y_hat: float
    upper_bound_U: float | None
    alpha: float = Field(gt=0.0, lt=1.0)
    calibration_regime: Literal["LOW", "NORMAL", "HIGH", "UNDERSAMPLED"]
    ess: float = Field(ge=0.0, le=1.0)
    ess_terms: ESSTerms
    evidence_state: Literal["SUFFICIENT", "DEGRADED", "INSUFFICIENT"]
    model_id: str = Field(min_length=1)
    model_version: str = Field(min_length=1)

    @model_validator(mode="after")
    def _undersampled_has_no_upper_bound(self) -> "ForecastRecord":
        if self.calibration_regime == "UNDERSAMPLED":
            if self.upper_bound_U is not None:
                raise ValueError(
                    "ICD-3 violation: upper_bound_U must be null when "
                    "calibration_regime=UNDERSAMPLED (fewer than N_min residuals)"
                )
            if self.evidence_state != "INSUFFICIENT":
                raise ValueError(
                    "ICD-3 violation: evidence_state must be INSUFFICIENT when "
                    "calibration_regime=UNDERSAMPLED"
                )
        return self


class AlertReason(str, Enum):
    """Alert reason strings. HARD_RULE_TRIGGERED is fixed by VERIFICATION.md."""

    HARD_RULE_TRIGGERED = "HARD_RULE_TRIGGERED"
    EVIDENCE_INSUFFICIENT = "EVIDENCE_INSUFFICIENT"
    COMMON_MODE_SUSPECT = "COMMON_MODE_SUSPECT"
    CALIBRATION_UNDERSAMPLED = "CALIBRATION_UNDERSAMPLED"
    MODEL_LOAD_FAILED = "MODEL_LOAD_FAILED"
    NOMINAL = "NOMINAL"
    THRESHOLD = "THRESHOLD"
    RATE_OF_RISE = "RATE_OF_RISE"
    OTHER = "OTHER"


class EvidenceSnapshot(BaseModel):
    """ICD-4 evidence snapshot."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    ess: float = Field(ge=0.0, le=1.0)
    ess_terms: ESSTerms
    U: float | None
    y_hat: float


class AlertRecord(BaseModel):
    """ICD-4: decision -> alert + log + sync queue."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    alert_id: UUID4
    seq_range: tuple[UInt64, UInt64]
    action: Literal["NO_WARNING", "ADVISORY", "WARNING", "EMERGENCY", "ABSTAIN"]
    reason: AlertReason
    supporting_sensors: list[str]
    map_version: str = Field(min_length=1)
    issued_at: AwareDatetime
    evidence_snapshot: EvidenceSnapshot
    hard_rule_fired: bool
    ack_state: Literal["PENDING", "ACKED", "NONE"]

    @model_validator(mode="after")
    def _seq_range_order(self) -> "AlertRecord":
        start, end = self.seq_range
        if start > end:
            raise ValueError("ICD-4 violation: seq_range must be [start <= end]")
        return self


class AlertLog(Protocol):
    """Minimal append-only alert-log interface used to enforce log-first."""

    def append_alert(self, record: AlertRecord) -> None: ...


def log_alert_first(
    log: AlertLog,
    record: AlertRecord,
    action: Callable[[AlertRecord], None],
) -> None:
    """ICD-4: write the alert to the append-only log BEFORE any action.

    The action callback may raise; the log write has already happened and is not
    rolled back. This is intentional: an unacknowledged alert survives a crash.
    """
    log.append_alert(record)
    action(record)


class FaultType(str, Enum):
    RANDOM_DROPOUT = "random_dropout"
    CORRELATED_GATEWAY = "correlated_gateway"
    STALE_HOLD = "stale_hold"
    NOISE = "noise"
    DRIFT_BIAS = "drift_bias"
    COMPOUND = "compound"
    # ADR-0022: a declared anchor dropout window.  Unlike random_dropout it is a
    # contiguous, deterministic outage and is used only by the synthetic fixture
    # to make the C1a false-confidence cell testable without corrupting labels.
    PRIMARY_DROPOUT = "primary_dropout"


class Fault(BaseModel):
    """One manifest fault entry, with type-specific params validated."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    type: FaultType
    nodes: list[str] = Field(min_length=1)
    severity: Literal["partial", "full"]
    params: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _validate_params(self) -> "Fault":
        params = self.params

        def require(keys: tuple[str, ...]) -> None:
            missing = [key for key in keys if key not in params]
            if missing:
                raise ValueError(
                    f"fault type {self.type.value!r} missing params: {missing}"
                )

        if self.type == FaultType.RANDOM_DROPOUT:
            require(("drop_prob", "independent"))
            drop_prob = params["drop_prob"]
            if not isinstance(drop_prob, (int, float)) or not 0 <= drop_prob <= 1:
                raise ValueError("random_dropout.drop_prob must be in [0,1]")
            if not isinstance(params["independent"], bool):
                raise ValueError("random_dropout.independent must be a bool")

        elif self.type == FaultType.CORRELATED_GATEWAY:
            require(("gateway_id", "affected_nodes"))
            if not isinstance(params["gateway_id"], str) or not params["gateway_id"]:
                raise ValueError("correlated_gateway.gateway_id must be a non-empty string")
            affected = params["affected_nodes"]
            if (
                not isinstance(affected, list)
                or not affected
                or not all(isinstance(node, str) and node for node in affected)
            ):
                raise ValueError(
                    "correlated_gateway.affected_nodes must be a non-empty list of device_id"
                )

        elif self.type == FaultType.STALE_HOLD:
            require(("hold_hours",))
            hold_hours = params["hold_hours"]
            if not isinstance(hold_hours, (int, float)) or hold_hours < 0:
                raise ValueError("stale_hold.hold_hours must be >= 0")

        elif self.type == FaultType.NOISE:
            require(("sigma", "distribution"))
            sigma = params["sigma"]
            if not isinstance(sigma, (int, float)) or sigma < 0:
                raise ValueError("noise.sigma must be >= 0")
            if params["distribution"] != "gaussian":
                raise ValueError("noise.distribution must be 'gaussian'")

        elif self.type == FaultType.DRIFT_BIAS:
            require(("slope_per_hr", "start_offset"))
            for key in ("slope_per_hr", "start_offset"):
                if not isinstance(params[key], (int, float)):
                    raise ValueError(f"drift_bias.{key} must be numeric")

        elif self.type == FaultType.PRIMARY_DROPOUT:
            # ADR-0022: contiguous deterministic anchor outage.  ``window_hours``
            # is [start_hour, end_hour] relative to the manifest start.
            require(("window_hours",))
            window = params["window_hours"]
            if (
                not isinstance(window, list)
                or len(window) != 2
                or not all(isinstance(item, (int, float)) for item in window)
                or not 0 <= window[0] < window[1]
            ):
                raise ValueError(
                    "primary_dropout.window_hours must be [start, end] with 0 <= start < end"
                )

        elif self.type == FaultType.COMPOUND:
            if not params:
                raise ValueError("compound fault params must not be empty")

        return self


class FaultManifest(BaseModel):
    """Fault manifest schema, docs/FAULT_MANIFEST_SCHEMA.md."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    manifest_id: str = Field(min_length=1)
    seed: int
    start_event_time: AwareDatetime
    end_event_time: AwareDatetime
    faults: list[Fault] = Field(min_length=1)
    rain_scenario: Literal["none", "light_cached", "heavy_cached", "nowcast_hold"]
    data_version: str = Field(min_length=1)
    notes: str

    @model_validator(mode="after")
    def _time_order(self) -> "FaultManifest":
        if self.start_event_time >= self.end_event_time:
            raise ValueError("start_event_time must be before end_event_time")
        return self

    @model_validator(mode="after")
    def _compound_requirements(self) -> "FaultManifest":
        if "compound" in self.manifest_id.lower():
            present = {fault.type for fault in self.faults}
            required = {
                FaultType.CORRELATED_GATEWAY,
                FaultType.DRIFT_BIAS,
                FaultType.STALE_HOLD,
            }
            missing = required - present
            if missing:
                names = sorted(item.value for item in missing)
                raise ValueError(
                    "compound manifest requires correlated_gateway, drift_bias, "
                    f"and stale_hold; missing: {names}"
                )
        return self


__all__ = [
    "AlertLog",
    "AlertReason",
    "AlertRecord",
    "ESSTerms",
    "EvidenceSnapshot",
    "Fault",
    "FaultManifest",
    "FaultType",
    "ForecastRecord",
    "N_MIN_RESIDUALS",
    "R_IMP",
    "R_STALE",
    "ReliabilityRecord",
    "SensorRecord",
    "TrustTerms",
    "log_alert_first",
    "validate_sensor_sequence",
]
