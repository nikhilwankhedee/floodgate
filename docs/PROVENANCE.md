# P0 Provenance

- **Project:** FloodGate
- **Branch:** `main`
- **Frozen P0 commit (short):** `7e7e3fb`
- **Frozen P0 commit (long):** `7e7e3fb512b2977c6de42e8dcd1aae9166fbb55b`
- **Tag:** `p0-frozen` (lightweight; points at the commit above)
- **Commit timestamp (ISO-8601):** `2026-12-07T21:07:26+05:30`
- **git version:** `git version 2.56.1.windows.2`

## Commit message

```
P0: frozen scope, contracts, red safety spine, manifests, data feasibility
```

## What is tracked

The frozen commit tracks **61 files**: the repo skeleton, the four frozen
documents in `docs/`, both remediation ADRs in `docs/adr/`, the data-feasibility
record and its evidence JSON, `src/contracts.py`, the six mandatory manifests
plus `manifests/schema.json`, the six RED safety tests, the leak gate and its
fixtures, and the sentinel-rule contract test and fixture.

## What is ignored

`.gitignore` excludes:

- `results/*` except `results/README.md`
- `__pycache__/`, `*.pyc`, `*.pyo`, `.pytest_cache/`, `.mypy_cache/`,
  `.ruff_cache/`, `.coverage`, `htmlcov/`
- `ci/scan/` (scratch scan output; the committed clean scan fixture lives at
  `ci/fixtures/scan_clean/features_clean.jsonl`)
- `.venv/`, `venv/`, `.env`, `*.log`, editor/OS noise

## Byte preservation of the frozen documents

`.gitattributes` sets `* -text` and the repo config sets `core.autocrlf false`,
so Git performs no end-of-line conversion. The committed blobs of
`docs/ARCHITECTURE.md`, `docs/SCOPE_FREEZE.md`, `docs/VERIFICATION.md`, and
`docs/FAULT_MANIFEST_SCHEMA.md` are byte-identical to the working-tree files.
`git diff HEAD -- docs/<frozen>.md` is empty.

## Why this file is a follow-up commit

A Git commit hash depends on the content of every file it contains, so
`docs/PROVENANCE.md` cannot contain the hash of the commit that contains it.
It is therefore added in the commit immediately after the frozen commit. The
`p0-frozen` tag and the hashes above identify the frozen content commit itself:

```
git log --oneline -1 p0-frozen
```

## Scope reminder

No P1 implementation, no model dependency (torch / sklearn / xgboost), and no
engineering log existed when this provenance was recorded. The six safety tests
are RED by design at P0.
