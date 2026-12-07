# src

**Single responsibility:** Python implementation of the offline FloodGate edge
pipeline. P0 contains no model code; P0 only establishes responsibility and ICD
boundaries.

**ICD boundary:** the modules exchange the Pydantic models in `src/contracts.py`
(ICD-1..ICD-4). No module may bypass those contracts.

**P0 status:** READMEs only plus `contracts.py`. The safety spine is RED.