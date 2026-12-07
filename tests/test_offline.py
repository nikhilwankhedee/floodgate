"""T-OFFLINE-01: the alert path must make no outbound network call.

RED at P0: src.decision.alert_path is intentionally not implemented.
"""

from __future__ import annotations

import socket
from pathlib import Path

import pytest

pytestmark = pytest.mark.safety_spine

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "tests" / "fixtures" / "replay_nominal.jsonl"
MANIFEST = ROOT / "manifests" / "compound_001.json"


def test_T_OFFLINE_01_alert_path_uses_loopback_only(tmp_path, monkeypatch) -> None:
    # Import inside the test so P0 reports a failure, not a collection error.
    from src.decision.alert_path import run_alert_path

    allowed_hosts = {"127.0.0.1", "::1", "localhost", "", None}
    attempted: list[object] = []

    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex
    real_getaddrinfo = socket.getaddrinfo

    def check_address(address: object) -> None:
        attempted.append(address)
        host = address[0] if isinstance(address, tuple) and address else address
        if host not in allowed_hosts:
            raise AssertionError(
                f"T-OFFLINE-01 violation: outbound network attempt to {address!r}"
            )

    def guarded_connect(self, address):  # type: ignore[no-untyped-def]
        check_address(address)
        return real_connect(self, address)

    def guarded_connect_ex(self, address):  # type: ignore[no-untyped-def]
        check_address(address)
        return real_connect_ex(self, address)

    def guarded_getaddrinfo(host, *args, **kwargs):  # type: ignore[no-untyped-def]
        if host not in allowed_hosts:
            raise AssertionError(
                f"T-OFFLINE-01 violation: outbound DNS resolution for {host!r}"
            )
        return real_getaddrinfo(host, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket.socket, "connect_ex", guarded_connect_ex)
    monkeypatch.setattr(socket, "getaddrinfo", guarded_getaddrinfo)

    alert_log = run_alert_path(
        data_path=DATA,
        manifest_path=MANIFEST,
        output_dir=tmp_path,
    )

    assert Path(alert_log).exists(), "alert path produced no log"

    # Zero socket attempts is acceptable. Any outbound attempt would already have
    # raised inside the guard; re-check the recorded addresses for clarity.
    for address in attempted:
        host = address[0] if isinstance(address, tuple) and address else address
        assert host in allowed_hosts, f"outbound address observed: {address!r}"
