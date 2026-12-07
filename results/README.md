# results

**Single responsibility:** Store every experiment artifact that produces a number
used in the paper, UI, or demo. Every result file must carry `commit`, `seed`,
`manifest_id`, and `data_version`.

**ICD boundary:** written by the evaluation harness; read by the claim ledger and
paper harvest. No result file may be hand-edited.

**P0 status:** empty by design. No fabricated results.