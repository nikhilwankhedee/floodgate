# ci

**Single responsibility:** Enforce T-LEAK-01 on every commit and run the
non-safety test suite. A deliberately leaky feature fixture must make the gate
exit non-zero; removing it must make the gate pass.

**ICD boundary:** reads feature-row JSONL/CSV with `issue_time` and
`event_time`; does not import the model or decision stack.

**P0 status:** `leak_check.py` implemented; safety-spine tests intentionally RED.