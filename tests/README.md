# tests

**Single responsibility:** Hold the P0 contract tests, the six mandatory
safety-spine tests, and the T4 leak-gate tests. Test names encode their
requirement IDs.

**ICD boundary:** tests may import `src/contracts.py`; safety tests define the
black-box interfaces expected in P1.

**P0 status:** `test_contracts.py` is GREEN. The six safety-spine tests are RED
by design. Do not implement the modules to make them pass during P0.