"""Fault injection.  Deterministic, local, manifest-driven, no network.

The injector never repairs a record silently: a dropped reading becomes
``value=None`` (missing is not zero), and every mutation is written to an
injection log with ``manifest_id`` and the per-fault timestamp.
"""

from __future__ import annotations

from .injector import (
    InjectionEvent,
    apply_manifest,
    injection_counts,
    load_fault_manifest,
    write_injections,
)

__all__ = [
    "InjectionEvent",
    "apply_manifest",
    "injection_counts",
    "load_fault_manifest",
    "write_injections",
]
