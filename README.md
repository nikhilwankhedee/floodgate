# FloodGate

**Tagline:** an offline flood-warning system that knows when it doesn't know

**Paper:** "FloodGate: evidence-conditioned, offline flood warning with abstention under compound sensor failure"

**Event:** CMR Hackfest 4.0, Problem Statement #10

**Status:** P0 accepted; P1 implemented through M9 (Arm 0 only) and awaiting CTO
acceptance. The six safety-spine tests are GREEN. No model code, reliability,
ESS, fusion, abstain, calibration or cost policy exists yet; Arms 1/2 are wired
but raise `NotImplementedError`. Governance records:
`docs/ENGINEERING_LOG.md`, `docs/CLAIM_LEDGER.md`, `docs/PROVENANCE.md`.

The P1 exit artifact is `results/eacm/p1_arm0_eacm.md`; C1/C1a/C1b remain
`UNSUPPORTED` until a P2 three-arm run.

## Frozen sources

- `docs/SCOPE_FREEZE.md` — D1–D12, resolution, pivot gate
- `docs/ARCHITECTURE.md` — components, ICD-1..ICD-4, failure states
- `docs/VERIFICATION.md` — requirements-to-test matrix, EACM
- `docs/FAULT_MANIFEST_SCHEMA.md` — fault classes and manifest schema

## P1 tree (Arm 0)

`src/` implements labels, faults, ingest, store, features, failsafe, alarm,
startup, decision, UI stub, harness and EACM. `tests/` has the six safety-spine
tests (GREEN) plus module tests. `manifests/` contains the six frozen fault
manifests. `data/` tracks only `README.md`, `manifest.json` and the committed
truth labels; raw cache is ignored. `results/eacm/` holds the M9 exit run.

## Hard constraints

- No network calls in the alert path. Loopback only.
- No cloud, MQTT, PyTorch Geometric, MAPIE, React, Docker, or LSTM.
- Append-only event store. Missing is NOT zero. `event_time` != `arrival_time`.
- Boot state defaults to `UNCERTAIN`; `READY` only after checksums pass.
- Threshold + rate-of-rise -> buzzer runs independently of the ML stack.
- EACM is the primary evaluation artifact.
- Every result file carries commit hash, seed, manifest_id, data_version.
- T-LEAK-01 is red-on-leak from the first commit.