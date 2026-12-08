# src

**Single responsibility:** Python implementation of the offline FloodGate edge
pipeline. P1 implements Arm 0 only; there is no model code.

**ICD boundary:** the modules exchange the Pydantic models in `src/contracts.py`
(ICD-1..ICD-4). No module may bypass those contracts.

- `src/config.py` — Arm 0 station thresholds, station/device map, manifest
  loading, commit lookup. Single source for the four provenance fields.
- `src/determinism.py` — seeded, valid UUID4 identifiers for replay.
- `src/ingest` — ADR-0001 sentinel handling and local replay reading.
- `src/labels` — ADR-0002 C-5 truth labels.
- `src/faults` — deterministic manifest-driven fault injection.
- `src/store` — append-only JSONL log + SQLite WAL copy.
- `src/forecast` — Arm 0 leak-free features (P2 adds the model here).
- `src/failsafe` — hard rule + log-first alert service.
- `src/alarm` — local buzzer abstraction (USB hardware deferred to P3).
- `src/startup` — boot state, crash marker, supervisor.
- `src/decision` — Arm 0 policy, alert path, deterministic replay.
- `src/ui` — one static UI stub (loopback only).
- `src/harness` — three-arm harness; Arm 0 functional, Arms 1/2 deferred.
- `src/evaluate` — frozen EACM.

**P1 status:** six safety-spine tests GREEN; Arm 0 end-to-end offline.
`calibration/`, `ess/`, `fusion/`, `qc/`, `reliability/` remain P2
responsibility READMEs and contain no P1 implementation.
