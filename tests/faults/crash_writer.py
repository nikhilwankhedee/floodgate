"""Test-support crash writer for T-DURABLE-01.

This is NOT production code. It writes one complete NDJSON record, fsyncs, then
writes a deliberately partial second record (no trailing newline), fsyncs again,
drops a marker, and sleeps until the test kills the process.

The event store under test must discard the partial tail, preserve the complete
record, and report the partial-tail recovery.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--store", required=True)
    parser.add_argument("--marker", required=True)
    args = parser.parse_args()

    store = Path(args.store)
    marker = Path(args.marker)
    store.parent.mkdir(parents=True, exist_ok=True)
    marker.parent.mkdir(parents=True, exist_ok=True)

    complete = {
        "seq_id": 1,
        "device_id": "dev-durable",
        "source_version": "crash-writer-v1",
        "variable": "stage",
        "unit": "m",
        "value": 1.23,
        "event_time": "2026-06-15T00:00:00+00:00",
        "arrival_time": "2026-06-15T00:01:00+00:00",
        "ingest_time": "2026-06-15T00:01:00+00:00",
        "clock_quality": "GOOD",
        "schema_version": "1.0",
    }
    partial = '{"seq_id": 2, "device_id": "dev-durable", "value": 1.24'

    with store.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(complete, separators=(",", ":")) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
        handle.write(partial)
        handle.flush()
        os.fsync(handle.fileno())

    marker.write_text("partial-tail-written", encoding="utf-8")
    time.sleep(300)


if __name__ == "__main__":
    main()
