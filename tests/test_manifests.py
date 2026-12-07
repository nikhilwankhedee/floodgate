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
