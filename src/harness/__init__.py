"""Three-arm experiment harness.

Arm 0 is implemented; Arm 1 (calibrated model, no ESS/abstain) and Arm 2
(calibrated + ESS + abstain) are wired but intentionally raise
``NotImplementedError`` in P1.  The dispatch, the result schema and the
provenance fields exist now so P2 adds arms without changing the harness.

Frozen rule (VERIFICATION.md): all three arms run on identical replay input,
identical seeds and identical fault manifests.
"""

from __future__ import annotations

from .runner import (
    ARMS,
    RESULT_SCHEMA_VERSION,
    ArmOutcome,
    make_result,
    run_arm,
    write_result,
)

__all__ = [
    "ARMS",
    "RESULT_SCHEMA_VERSION",
    "ArmOutcome",
    "make_result",
    "run_arm",
    "write_result",
]
