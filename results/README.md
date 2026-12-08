# results

**Single responsibility:** Store every experiment artifact that produces a number
used in the paper, UI, or demo. Every result file must carry `commit`, `seed`,
`manifest_id`, and `data_version`.

**ICD boundary:** written by the evaluation harness; read by the claim ledger and
paper harvest. No result file may be hand-edited.

**P1 status:** `results/eacm/` holds the Arm 0 T-COMPOUND-01 exit run:

- `results/eacm/<manifest_id>.json` — one result-schema-v1 file per fault class,
  with EACM counts and the four provenance fields.
- `results/eacm/p1_arm0_eacm.md` — the six-fault-class table; every number
  points at the per-manifest JSON above.
- `results/eacm/<manifest_id>/` — the run's alert log, cycles, injection log and
  run metadata for byte-level traceability.

Arms 1 and 2 are `NOT_IMPLEMENTED_P2`; no Arm 1/2 numbers exist yet.
