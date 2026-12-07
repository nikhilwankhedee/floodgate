# FloodGate

**Tagline:** an offline flood-warning system that knows when it doesn't know

**Paper:** "FloodGate: evidence-conditioned, offline flood warning with abstention under compound sensor failure"

**Event:** CMR Hackfest 4.0, Problem Statement #10

**Status:** P0 accepted. The four frozen source documents are in `docs/`. The
safety spine is intentionally RED. No model code has been written. P1 has not
started and begins only when the CTO sends the P1 contract. Governance records:
`docs/ENGINEERING_LOG.md`, `docs/CLAIM_LEDGER.md`, `docs/PROVENANCE.md`.

## Frozen sources

- `docs/SCOPE_FREEZE.md` — D1–D12, resolution, pivot gate
- `docs/ARCHITECTURE.md` — components, ICD-1..ICD-4, failure states
- `docs/VERIFICATION.md` — requirements-to-test matrix, EACM
- `docs/FAULT_MANIFEST_SCHEMA.md` — fault classes and manifest schema

## P0 tree

`src/` contains responsibility/ICD READMEs only. `tests/` contains the six
safety-spine tests (RED) plus contract and CI tests. `manifests/` contains the
six frozen fault manifests. `ci/` contains the T-LEAK-01 gate.

## Hard constraints

- No network calls in the alert path. Loopback only.
- No cloud, MQTT, PyTorch Geometric, MAPIE, React, Docker, or LSTM.
- Append-only event store. Missing is NOT zero. `event_time` != `arrival_time`.
- Boot state defaults to `UNCERTAIN`; `READY` only after checksums pass.
- Threshold + rate-of-rise -> buzzer runs independently of the ML stack.
- EACM is the primary evaluation artifact.
- Every result file carries commit hash, seed, manifest_id, data_version.
- T-LEAK-01 is red-on-leak from the first commit.