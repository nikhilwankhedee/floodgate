"""T2 contract tests: every model-level invariant stated in ICD-1..ICD-4 and
the fault-manifest schema.

These tests are expected to be GREEN at end of P0. They are not the safety spine.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid1, uuid4

import pytest
from pydantic import ValidationError

from src.contracts import (
    R_IMP,
    R_STALE,
    AlertReason,
    AlertRecord,
    ESSTerms,
    EvidenceSnapshot,
    Fault,
    FaultManifest,
    FaultType,
    ForecastRecord,
    ReliabilityRecord,
    SensorRecord,
    TrustTerms,
    log_alert_first,
    validate_sensor_sequence,
)

T0 = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
T1 = T0 + timedelta(minutes=5)


def sensor(
    *,
    seq_id: int = 1,
    device_id: str = "dev-upstream",
    variable: str = "stage",
    unit: str = "m",
    value: float | None = 1.0,
    clock_quality: str = "GOOD",
) -> SensorRecord:
    return SensorRecord(
        seq_id=seq_id,
        device_id=device_id,
        source_version="test-v1",
        variable=variable,
        unit=unit,
        value=value,
        event_time=T0,
        arrival_time=T1,
        ingest_time=T1,
        clock_quality=clock_quality,
        schema_version="1.0",
    )


def trust_terms() -> TrustTerms:
    return TrustTerms(
        freshness=1.0,
        range_ok=True,
        stuck=False,
        residual_ok=True,
        calibration_ok=True,
    )


def reliability(
    *,
    trust: float = 1.0,
    imputed: bool = False,
    stale: bool = False,
    common_mode_state: str = "CLEAR",
) -> ReliabilityRecord:
    return ReliabilityRecord(
        seq_id=1,
        trust=trust,
        trust_terms=trust_terms(),
        availability_mask=True,
        age_seconds_monotonic=0.0,
        imputed=imputed,
        stale=stale,
        common_mode_state=common_mode_state,
    )


def ess_terms() -> ESSTerms:
    return ESSTerms(coverage=0.9, freshness=0.9, health=0.9, independence=0.9)


def forecast(**overrides) -> ForecastRecord:
    data = {
        "issue_time": T0,
        "target_node": "node-mid",
        "horizon_steps": 6,
        "y_hat": 1.0,
        "upper_bound_U": 1.2,
        "alpha": 0.1,
        "calibration_regime": "NORMAL",
        "ess": 0.8,
        "ess_terms": ess_terms(),
        "evidence_state": "SUFFICIENT",
        "model_id": "plain-gru",
        "model_version": "0.0.0",
    }
    data.update(overrides)
    return ForecastRecord(**data)


def evidence_snapshot() -> EvidenceSnapshot:
    return EvidenceSnapshot(ess=0.8, ess_terms=ess_terms(), U=1.2, y_hat=1.0)


def alert(**overrides) -> AlertRecord:
    data = {
        "alert_id": uuid4(),
        "seq_range": (1, 2),
        "action": "WARNING",
        "reason": "HARD_RULE_TRIGGERED",
        "supporting_sensors": ["dev-upstream"],
        "map_version": "map-v1",
        "issued_at": T0,
        "evidence_snapshot": evidence_snapshot(),
        "hard_rule_fired": True,
        "ack_state": "PENDING",
    }
    data.update(overrides)
    return AlertRecord(**data)


def fault(**overrides) -> Fault:
    data = {
        "type": "random_dropout",
        "nodes": ["dev-upstream"],
        "severity": "partial",
        "params": {"drop_prob": 0.2, "independent": True},
    }
    data.update(overrides)
    return Fault(**data)


def manifest(**overrides) -> FaultManifest:
    data = {
        "manifest_id": "random_001",
        "seed": 42,
        "start_event_time": T0,
        "end_event_time": T0 + timedelta(hours=6),
        "faults": [fault()],
        "rain_scenario": "light_cached",
        "data_version": "test-data-v1",
        "notes": "contract test",
    }
    data.update(overrides)
    return FaultManifest(**data)


# ---------------------------------------------------------------------------
# ICD-1 SensorRecord
# ---------------------------------------------------------------------------


def test_icd1_null_value_is_preserved_and_never_coerced_to_zero() -> None:
    record = sensor(value=None)
    assert record.value is None
    assert record.value != 0


def test_icd1_unknown_unit_marks_quality_unknown_not_rejected() -> None:
    record = sensor(unit="furlongs/fortnight", clock_quality="GOOD")
    assert record.unit == "furlongs/fortnight"
    assert record.clock_quality == "UNKNOWN"


def test_icd1_seq_id_strictly_increasing_per_device() -> None:
    validate_sensor_sequence(
        [
            sensor(seq_id=1, device_id="dev-a"),
            sensor(seq_id=2, device_id="dev-a"),
            sensor(seq_id=1, device_id="dev-b"),
            sensor(seq_id=3, device_id="dev-a"),
        ]
    )

    with pytest.raises(ValueError, match="strictly increasing"):
        validate_sensor_sequence(
            [
                sensor(seq_id=1, device_id="dev-a"),
                sensor(seq_id=1, device_id="dev-a"),
            ]
        )

    with pytest.raises(ValueError, match="strictly increasing"):
        validate_sensor_sequence(
            [
                sensor(seq_id=2, device_id="dev-a"),
                sensor(seq_id=1, device_id="dev-a"),
            ]
        )


def test_icd1_append_only_record_is_immutable() -> None:
    record = sensor()
    with pytest.raises(ValidationError):
        record.value = 2.0  # type: ignore[misc]


def test_icd1_timestamps_require_iso8601_offset() -> None:
    with pytest.raises(ValidationError):
        SensorRecord(
            seq_id=1,
            device_id="dev-upstream",
            source_version="test-v1",
            variable="stage",
            unit="m",
            value=1.0,
            event_time=datetime(2026, 1, 1, 0, 0),
            arrival_time=T1,
            ingest_time=T1,
            clock_quality="GOOD",
            schema_version="1.0",
        )


# ---------------------------------------------------------------------------
# ICD-2 ReliabilityRecord
# ---------------------------------------------------------------------------


def test_icd2_trust_is_bounded() -> None:
    with pytest.raises(ValidationError):
        reliability(trust=1.01)
    with pytest.raises(ValidationError):
        reliability(trust=-0.01)


def test_icd2_imputed_implies_trust_capped_at_r_imp() -> None:
    assert reliability(trust=R_IMP, imputed=True).trust == R_IMP
    with pytest.raises(ValidationError, match="imputed=true"):
        reliability(trust=R_IMP + 0.01, imputed=True)


def test_icd2_stale_implies_trust_capped_at_r_stale() -> None:
    assert reliability(trust=R_STALE, stale=True).trust == R_STALE
    with pytest.raises(ValidationError, match="stale=true"):
        reliability(trust=R_STALE + 0.01, stale=True)


def test_icd2_common_mode_hard_switch_disables_cross_sensor_consistency() -> None:
    assert reliability(common_mode_state="CLEAR").cross_sensor_consistency_usable
    assert not reliability(common_mode_state="SUSPECT").cross_sensor_consistency_usable
    assert not reliability(common_mode_state="CONFIRMED").cross_sensor_consistency_usable


def test_icd2_age_is_non_negative() -> None:
    with pytest.raises(ValidationError):
        ReliabilityRecord(
            seq_id=1,
            trust=1.0,
            trust_terms=trust_terms(),
            availability_mask=False,
            age_seconds_monotonic=-1.0,
            imputed=False,
            stale=False,
            common_mode_state="CLEAR",
        )


# ---------------------------------------------------------------------------
# ICD-3 ForecastRecord
# ---------------------------------------------------------------------------


def test_icd3_undersampled_requires_null_upper_bound_and_insufficient_evidence() -> None:
    ok = forecast(
        calibration_regime="UNDERSAMPLED",
        upper_bound_U=None,
        evidence_state="INSUFFICIENT",
    )
    assert ok.upper_bound_U is None

    with pytest.raises(ValidationError, match="upper_bound_U must be null"):
        forecast(
            calibration_regime="UNDERSAMPLED",
            upper_bound_U=1.2,
            evidence_state="INSUFFICIENT",
        )

    with pytest.raises(ValidationError, match="evidence_state must be INSUFFICIENT"):
        forecast(
            calibration_regime="UNDERSAMPLED",
            upper_bound_U=None,
            evidence_state="SUFFICIENT",
        )


def test_icd3_ess_terms_are_always_reported() -> None:
    with pytest.raises(ValidationError):
        forecast(ess_terms=None)

    with pytest.raises(ValidationError):
        ESSTerms(coverage=0.9, freshness=0.9, health=0.9)


def test_icd3_issue_time_requires_offset() -> None:
    with pytest.raises(ValidationError):
        forecast(issue_time=datetime(2026, 1, 1, 0, 0))


# ---------------------------------------------------------------------------
# ICD-4 AlertRecord
# ---------------------------------------------------------------------------


def test_icd4_alert_id_is_uuid4_and_immutable() -> None:
    assert alert().alert_id.version == 4
    with pytest.raises(ValidationError):
        alert(alert_id=uuid1())

    record = alert()
    with pytest.raises(ValidationError):
        record.alert_id = uuid4()  # type: ignore[misc]


def test_icd4_seq_range_is_ordered() -> None:
    assert alert(seq_range=(1, 2)).seq_range == (1, 2)
    with pytest.raises(ValidationError):
        alert(seq_range=(5, 2))


def test_icd4_ack_state_is_closed_set() -> None:
    assert alert(ack_state="PENDING").ack_state == "PENDING"
    assert alert(ack_state="ACKED").ack_state == "ACKED"
    assert alert(ack_state="NONE").ack_state == "NONE"
    with pytest.raises(ValidationError):
        alert(ack_state="MAYBE")


def test_icd4_hard_rule_reason_is_stable_string() -> None:
    record = alert()
    assert record.reason == AlertReason.HARD_RULE_TRIGGERED
    assert record.reason.value == "HARD_RULE_TRIGGERED"


def test_icd4_log_first_writes_before_action() -> None:
    class FakeLog:
        def __init__(self) -> None:
            self.events: list[str] = []

        def append_alert(self, record: AlertRecord) -> None:
            self.events.append("log")

    log = FakeLog()
    record = alert()

    def action(_: AlertRecord) -> None:
        # The log entry must already exist when the action runs.
        assert log.events == ["log"]
        log.events.append("action")

    log_alert_first(log, record, action)
    assert log.events == ["log", "action"]


def test_icd4_action_failure_does_not_roll_back_log() -> None:
    class FakeLog:
        def __init__(self) -> None:
            self.events: list[str] = []

        def append_alert(self, record: AlertRecord) -> None:
            self.events.append("log")

    log = FakeLog()

    def action(_: AlertRecord) -> None:
        raise RuntimeError("buzzer failed")

    with pytest.raises(RuntimeError):
        log_alert_first(log, alert(), action)
    assert log.events == ["log"]


# ---------------------------------------------------------------------------
# FaultManifest
# ---------------------------------------------------------------------------


def test_fault_manifest_rejects_unknown_fault_type() -> None:
    with pytest.raises(ValidationError):
        fault(type="meteor")


def test_fault_manifest_rejects_missing_required_fields() -> None:
    data = manifest().model_dump()
    del data["seed"]
    with pytest.raises(ValidationError):
        FaultManifest(**data)

    data = manifest().model_dump()
    del data["faults"]
    with pytest.raises(ValidationError):
        FaultManifest(**data)


def test_fault_manifest_rejects_bad_type_specific_params() -> None:
    with pytest.raises(ValidationError, match="drop_prob"):
        fault(params={"drop_prob": 2.0, "independent": True})
    with pytest.raises(ValidationError, match="affected_nodes"):
        fault(
            type="correlated_gateway",
            params={"gateway_id": "gw-1", "affected_nodes": []},
        )
    with pytest.raises(ValidationError, match="distribution"):
        fault(type="noise", params={"sigma": 0.1, "distribution": "laplace"})


def test_fault_manifest_compound_requires_correlated_drift_and_stale() -> None:
    correlated = fault(
        type="correlated_gateway",
        params={"gateway_id": "gw-upstream", "affected_nodes": ["dev-a", "dev-b"]},
        nodes=["dev-a", "dev-b"],
    )
    drift = fault(
        type="drift_bias",
        params={"slope_per_hr": 0.01, "start_offset": 0.0},
        nodes=["dev-mid"],
    )
    stale = fault(type="stale_hold", params={"hold_hours": 3.0}, nodes=["dev-up"])

    manifest(
        manifest_id="compound_001",
        faults=[correlated, drift, stale],
    )

    with pytest.raises(ValidationError, match="missing"):
        manifest(manifest_id="compound_001", faults=[correlated, drift])

    with pytest.raises(ValidationError, match="missing"):
        manifest(manifest_id="compound_001", faults=[correlated, stale])


def test_fault_manifest_start_must_precede_end() -> None:
    with pytest.raises(ValidationError, match="start_event_time"):
        manifest(
            start_event_time=T0 + timedelta(hours=2),
            end_event_time=T0,
        )


def test_fault_manifest_accepts_every_fault_class() -> None:
    cases = [
        fault(),
        fault(
            type="correlated_gateway",
            nodes=["a", "b"],
            params={"gateway_id": "gw", "affected_nodes": ["a", "b"]},
        ),
        fault(type="stale_hold", params={"hold_hours": 1.0}),
        fault(type="noise", params={"sigma": 0.2, "distribution": "gaussian"}),
        fault(type="drift_bias", params={"slope_per_hr": 0.1, "start_offset": 0.0}),
        fault(type="compound", params={"members": ["noise", "stale_hold"]}),
    ]
    for item in cases:
        assert item.type in set(FaultType)
