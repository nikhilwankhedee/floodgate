# src/labels

**Single responsibility:** apply the frozen ADR-0002 C-5 episode definition to a
stage series and emit `{event_time, truth}` labels with
`truth ∈ flood | no_flood | unknown`.

**Rules:** a valid reading at or above the warning threshold is `flood`; a valid
reading below it is `no_flood`; a missing/invalid hour is `unknown` (missing is
not zero and not safe). An episode is a maximal run of above-threshold hourly
readings; only an explicit sub-threshold reading closes it.

**Outputs:** `data/derived/labels/` (timestamps + truth enum only, no raw CWC
values). Regenerate with `scripts/build_labels.py`.

**P1 status:** implemented. No reliability, ESS, or model logic belongs here.
