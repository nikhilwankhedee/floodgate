# docs

**Single responsibility:** Hold the four frozen source documents, the
data-feasibility record, the accepted ADRs, and the post-gate governance records
(engineering log and Claim Ledger). These files are not implementation notes.

**ICD boundary:** none. This directory defines the contracts other directories
must obey.

**P0 status:** `SCOPE_FREEZE.md`, `ARCHITECTURE.md`, `VERIFICATION.md`, and
`FAULT_MANIFEST_SCHEMA.md` are copied verbatim from the CTO. Do not edit them.
`DATA_FEASIBILITY.md` is the P0 data record.

**Post-gate records:** `adr/ADR-0001-cwc-sentinel-rule.md`,
`adr/ADR-0002-conventions.md`, `ENGINEERING_LOG.md`, `CLAIM_LEDGER.md`, and
`PROVENANCE.md`.

**P1 ADRs:** `adr/ADR-0003-event-store-backend.md`,
`adr/ADR-0004-labels-and-eacm.md`, `adr/ADR-0005-deterministic-replay.md`, and
`adr/ADR-0006-arm0-thresholds.md`.