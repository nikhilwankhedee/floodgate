"""S9-FIX: every replay row must carry gateway provenance (ADR-0008).

The reliability layer's common-mode detector keys on ``gateway_id``. If the
reader leaves it empty, every station collapses into one gateway and every group
becomes CONFIRMED, which is the degeneracy S9 hit. These tests pin the mapping.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from src.ingest.gateway_map import gateway_for
from src.ingest.replay_reader import read_records

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "compound_replay.jsonl"

ANCHOR = "cwc-subarnarekha-rajghat"
JAMSHOLAGHAT = "cwc-subarnarekha-jamsholaghat"
GHATSILA = "cwc-subarnarekha-ghatsila"
ADITYAPUR = "cwc-subarnarekha-adityapur"
SARAIKELA = "cwc-subarnarekha-saraikela"


def _gateways_by_device() -> dict[str, set[str]]:
    result: dict[str, set[str]] = defaultdict(set)
    for record in read_records(FIXTURE):
        result[str(record["device_id"])].add(str(record["gateway_id"]))
    return dict(result)


def test_every_replay_row_carries_gateway_id() -> None:
    records = read_records(FIXTURE)
    assert records, "fixture must not be empty"
    missing = [row for row in records if not row.get("gateway_id")]
    assert not missing, f"{len(missing)} rows have no gateway_id"


def test_adityapur_and_saraikela_share_gateway() -> None:
    assert gateway_for(ADITYAPUR) == gateway_for(SARAIKELA)
    assert gateway_for(ADITYAPUR).endswith("upstream-02")


def test_jamsholaghat_and_ghatsila_share_gateway() -> None:
    assert gateway_for(JAMSHOLAGHAT) == gateway_for(GHATSILA)
    assert gateway_for(JAMSHOLAGHAT).endswith("downstream-01")


def test_rajghat_has_unique_gateway() -> None:
    gateways = _gateways_by_device()
    anchor_gateway = gateways[ANCHOR]
    assert len(anchor_gateway) == 1
    gateway = next(iter(anchor_gateway))
    others = {
        device: values
        for device, values in gateways.items()
        if device != ANCHOR
    }
    collision = [device for device, values in others.items() if gateway in values]
    assert not collision, f"anchor gateway shared with {collision}"
