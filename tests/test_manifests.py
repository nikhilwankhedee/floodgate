"""T5 validation: the six mandatory fault manifests.

Two independent checks per manifest:

1. JSON Schema (manifests/schema.json), the machine form of
   docs/FAULT_MANIFEST_SCHEMA.md.
2. The Pydantic FaultManifest in src/contracts.py.

Both must agree. The hero manifest must contain at least one
correlated_gateway, one drift_bias, and one stale_hold entry.
"""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest
from pydantic import ValidationError

from src.contracts import FaultManifest, FaultType

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = ROOT / "manifests"
SCHEMA_PATH = MANIFESTS / "schema.json"

MANDATORY = [
    "random_001.json",
    "correlated_001.json",
    "stale_001.json",
    "noise_001.json",
    "drift_001.json",
    "compound_001.json",
]


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def load_manifest(name: str) -> dict:
    return json.loads((MANIFESTS / name).read_text(encoding="utf-8"))


def validate_schema(instance: dict) -> None:
    validator = jsonschema.Draft202012Validator(
        load_schema(), format_checker=jsonschema.FormatChecker()
    )
    errors = sorted(validator.iter_errors(instance), key=lambda e: list(e.path))
    if errors:
        raise AssertionError(
            "JSON Schema violations:\n"
            + "\n".join(f"  - {e.message} at {list(e.path)}" for e in errors)
        )


@pytest.mark.parametrize("name", MANDATORY)
def test_manifest_is_present_and_valid(name: str) -> None:
    path = MANIFESTS / name
    assert path.is_file(), f"missing mandatory manifest: {name}"

    instance = load_manifest(name)
    validate_schema(instance)
    model = FaultManifest.model_validate(instance)

    assert model.manifest_id == instance["manifest_id"]
    assert model.start_event_time < model.end_event_time
    assert model.data_version


@pytest.mark.parametrize("name", MANDATORY)
def test_manifest_has_unique_seed_and_version(name: str) -> None:
    instance = load_manifest(name)
    assert isinstance(instance["seed"], int)
    assert "cwc-nwdp" in instance["data_version"]


def test_compound_manifest_contains_required_fault_triad() -> None:
    instance = load_manifest("compound_001.json")
    types = {fault["type"] for fault in instance["faults"]}
    assert FaultType.CORRELATED_GATEWAY.value in types
    assert FaultType.DRIFT_BIAS.value in types
    assert FaultType.STALE_HOLD.value in types
    assert instance["rain_scenario"] == "heavy_cached"

    model = FaultManifest.model_validate(instance)
    assert len(model.faults) >= 3


def test_unknown_fault_type_is_rejected_by_schema_and_model() -> None:
    instance = load_manifest("random_001.json")
    instance = json.loads(json.dumps(instance))
    instance["faults"][0]["type"] = "meteor"

    with pytest.raises(AssertionError):
        validate_schema(instance)
    with pytest.raises(ValidationError):
        FaultManifest.model_validate(instance)


def test_missing_required_field_is_rejected_by_schema_and_model() -> None:
    instance = load_manifest("random_001.json")
    instance = json.loads(json.dumps(instance))
    del instance["seed"]

    with pytest.raises(AssertionError):
        validate_schema(instance)
    with pytest.raises(ValidationError):
        FaultManifest.model_validate(instance)


def test_bad_type_specific_params_are_rejected_by_schema_and_model() -> None:
    instance = load_manifest("noise_001.json")
    instance = json.loads(json.dumps(instance))
    instance["faults"][0]["params"] = {"sigma": 0.1, "distribution": "laplace"}

    with pytest.raises(AssertionError):
        validate_schema(instance)
    with pytest.raises(ValidationError):
        FaultManifest.model_validate(instance)


def test_correlated_gateway_lists_at_least_two_nodes() -> None:
    instance = load_manifest("correlated_001.json")
    fault = instance["faults"][0]
    assert fault["type"] == "correlated_gateway"
    assert len(fault["params"]["affected_nodes"]) >= 2
    assert set(fault["params"]["affected_nodes"]).issubset(set(fault["nodes"]))


# --- ADR-0007 / ADR-0008 manifest invariants ------------------------------

ANCHOR_DEVICE_ID = "cwc-subarnarekha-rajghat"

# ADR-0008: redundant evidence for the anchor's current state.  Primary:
# Jamsholaghat + Ghatsila.  Coarse witness: Jamshedpur.
REDUNDANT_EVIDENCE_DEVICE_IDS = frozenset(
    {
        "cwc-subarnarekha-jamsholaghat",
        "cwc-subarnarekha-ghatsila",
        "cwc-subarnarekha-jamshedpur",
    }
)

PRIMARY_REDUNDANT_EVIDENCE_DEVICE_IDS = frozenset(
    {
        "cwc-subarnarekha-jamsholaghat",
        "cwc-subarnarekha-ghatsila",
    }
)

SYNTHETIC_MANIFESTS = frozenset({"synthetic_001.json"})
ALL_MANIFESTS = sorted(
    path.name for path in MANIFESTS.glob("*.json") if path.name != SCHEMA_PATH.name
)
# ADR-0022: the synthetic fixture has its own 2025-06 window and synth-* station
# ids, so the real-data hero-window/station invariants apply to the real
# manifests only.  The synthetic manifest gets its own invariants below.
REAL_MANIFESTS = [name for name in ALL_MANIFESTS if name not in SYNTHETIC_MANIFESTS]


def test_synthetic_manifest_is_valid_and_declares_the_fixture_faults() -> None:
    instance = load_manifest("synthetic_001.json")
    validate_schema(instance)
    model = FaultManifest.model_validate(instance)

    assert model.manifest_id == "synthetic_001"
    assert model.seed == 5001
    assert model.start_event_time.isoformat() == "2025-06-01T00:00:00+05:30"
    assert model.end_event_time.isoformat() == "2025-06-05T00:00:00+05:30"
    assert model.data_version == "synthetic-2025-06-01@2026-12-10"

    types = {fault.type.value for fault in model.faults}
    assert {"drift_bias", "primary_dropout", "correlated_gateway", "noise"} <= types
    targets = _fault_targets(instance)
    assert targets <= {
        "synth-primary",
        "synth-redundant-01",
        "synth-upstream-01",
        "synth-upstream-02",
    }
    assert "synthetic" in instance["notes"].lower()


@pytest.mark.parametrize("name", REAL_MANIFESTS)
def test_manifest_uses_the_adr_0007_hero_window(name: str) -> None:
    from src.config import HERO_WINDOW_END, HERO_WINDOW_START

    instance = load_manifest(name)
    model = FaultManifest.model_validate(instance)
    assert model.start_event_time.isoformat() == HERO_WINDOW_START
    assert model.end_event_time.isoformat() == HERO_WINDOW_END


@pytest.mark.parametrize("name", REAL_MANIFESTS)
def test_anchor_is_never_a_fault_target_except_adr_0010(name: str) -> None:
    """ADR-0008/ADR-0010: labels are never corrupted.

    Rajghat_1 is a non-target everywhere except the ADR-0010 compound scenarios
    (``compound_003`` and its stronger-drift companion ``compound_003b``), where
    ADR-0010 permits a feature-stream ``drift_bias`` only.  Truth labels stay
    the clean Rajghat_1 series.
    """

    instance = load_manifest(name)
    anchor_faults = []
    for fault in instance["faults"]:
        if ANCHOR_DEVICE_ID in fault["nodes"] or ANCHOR_DEVICE_ID in fault[
            "params"
        ].get("affected_nodes", []):
            anchor_faults.append(fault)

    if name in {"compound_003.json", "compound_003b.json"}:
        assert anchor_faults, f"{name} must drift the anchor in features"
        assert all(fault["type"] == "drift_bias" for fault in anchor_faults)
        assert "feature stream" in instance["notes"].lower()
        assert "labels" in instance["notes"].lower()
    else:
        assert not anchor_faults, (name, [f["type"] for f in anchor_faults])


@pytest.mark.parametrize("name", REAL_MANIFESTS)
def test_manifests_do_not_fault_unverified_stations(name: str) -> None:
    from src.config import STATION_DEVICE_IDS

    allowed = set(STATION_DEVICE_IDS.values())
    instance = load_manifest(name)
    for fault in instance["faults"]:
        assert set(fault["nodes"]).issubset(allowed), (name, fault["type"])
        affected = fault["params"].get("affected_nodes", [])
        assert set(affected).issubset(allowed), (name, fault["type"])


def _fault_targets(instance: dict) -> set[str]:
    targets: set[str] = set()
    for fault in instance["faults"]:
        targets.update(fault["nodes"])
        targets.update(fault["params"].get("affected_nodes", []))
    return targets


def test_compound_001_faults_a_redundant_evidence_station() -> None:
    """ADR-0008 rule: compound_001 must exercise redundant evidence.

    It must also keep at least one upstream driver and a drift on a third
    station distinct from the correlated/stale targets.
    """

    instance = load_manifest("compound_001.json")
    targets = _fault_targets(instance)
    assert targets & REDUNDANT_EVIDENCE_DEVICE_IDS, (
        "compound_001 faults no redundant evidence station"
    )

    upstream = {
        "cwc-subarnarekha-adityapur",
        "cwc-subarnarekha-saraikela",
        "cwc-subarnarekha-chandil-dam",
    }
    assert targets & upstream, "compound_001 faults no upstream driver"

    drift = next(f for f in instance["faults"] if f["type"] == "drift_bias")
    other = {
        node
        for fault in instance["faults"]
        if fault["type"] in {"correlated_gateway", "stale_hold"}
        for node in fault["nodes"]
    }
    assert set(drift["nodes"]).isdisjoint(other), (
        "drift_bias must target a third station distinct from the other faults"
    )


def test_compound_002_is_the_second_hero_correlated_evidence_outage() -> None:
    """ADR-0008: compound_002 loses both primary redundant witnesses at once."""

    instance = load_manifest("compound_002.json")
    FaultManifest.model_validate(instance)
    correlated = next(
        fault for fault in instance["faults"] if fault["type"] == "correlated_gateway"
    )
    assert PRIMARY_REDUNDANT_EVIDENCE_DEVICE_IDS.issubset(
        set(correlated["params"]["affected_nodes"])
    )
    assert "PENDING-P2" in instance["notes"]


def test_compound_003_drifts_anchor_but_keeps_primary_witnesses() -> None:
    """ADR-0010: feature-stream anchor drift, clean witnesses, clean labels."""

    instance = load_manifest("compound_003.json")
    FaultManifest.model_validate(instance)

    drift = next(f for f in instance["faults"] if f["type"] == "drift_bias")
    assert drift["nodes"] == [ANCHOR_DEVICE_ID]
    assert drift["params"]["slope_per_hr"] < 0

    targets = _fault_targets(instance)
    assert targets.isdisjoint(PRIMARY_REDUNDANT_EVIDENCE_DEVICE_IDS), (
        "compound_003 must leave Jamsholaghat and Ghatsila present"
    )

    types = {fault["type"] for fault in instance["faults"]}
    assert {"correlated_gateway", "drift_bias", "stale_hold"} <= types
    assert "feature stream" in instance["notes"].lower()
    assert "labels remain" in instance["notes"].lower()
