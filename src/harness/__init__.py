"""Three-arm experiment harness.

Arm 0 is the P1 threshold + rate-of-rise engine. Arms 1 and 2 share one
deterministic GRU and one rolling conformal calibrator; Arm 2 adds the
reliability layer, ESS and the asymmetric abstain policy.

Frozen rule (VERIFICATION.md): all three arms run on identical replay input,
identical seeds and identical fault manifests.
"""

from __future__ import annotations

from typing import Any

__all__ = [
    "ARMS",
    "RESULT_SCHEMA_VERSION",
    "ArmOutcome",
    "make_result",
    "run_arm",
    "write_result",
]


def __getattr__(name: str) -> Any:
    """Import ``runner`` lazily so ``python -m src.harness.runner`` stays clean."""

    if name in __all__:
        from . import runner

        return getattr(runner, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
