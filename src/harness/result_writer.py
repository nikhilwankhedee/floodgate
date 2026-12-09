"""Result-file naming and writing for the three-arm harness (schema v1)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

RESULT_SCHEMA_VERSION = "floodgate.result.v1"


def result_filename(
    *, arm: int, manifest_id: str, commit: str, seed: int
) -> str:
    """Deterministic result-file name: armN_<manifest>_<short hash>.json."""

    digest = hashlib.sha256(
        f"{commit}:{int(seed)}:{manifest_id}".encode("utf-8")
    ).hexdigest()[:8]
    return f"arm{int(arm)}_{manifest_id}_{digest}.json"


def write_arm_result(payload: dict[str, Any], path: str | Path) -> Path:
    """Write a result-schema-v1 document and return its path."""

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return target


__all__ = ["RESULT_SCHEMA_VERSION", "result_filename", "write_arm_result"]
