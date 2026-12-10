# ADR-0022 — Synthetic non-degenerate fixture for the C1 mechanism

- **Status:** ACCEPTED
- **Date:** 2026-12-10
- **Scope:** P2 S10 Part A. Build a controlled fixture in which the evidence
  gate can be exercised end-to-end, verify non-degeneracy, and record the
  resulting C1a/C1b verdict with an explicit synthetic-only scope.
- **Related:** `docs/adr/ADR-0008-evidence-stations.md`,
  `docs/adr/ADR-0009-*`, `docs/adr/ADR-0014-trust-constants.md`,
  `docs/adr/ADR-0015-ess-and-asymmetric-policy.md`,
  `docs/adr/ADR-0016-cross-sensor-consistency.md`,
  `docs/adr/ADR-0021-gateway-fix-and-c1-reevaluation.md`,
  `scripts/build_synthetic_fixture.py`, `tests/fixtures/synthetic_dense.jsonl`,
  `manifests/synthetic_001.json`, `scripts/verify_synthetic_fixture.py`,
  `scripts/evaluate_fixture.py`, `scripts/c1_evaluate.py --synthetic`,
  `results/synthetic_ess.json`, `results/synthetic_c1_table.md`,
  `results/eacm/arm*_synthetic_001_*.json`.

## 1. Why a synthetic fixture is necessary

The real evidence fixture is degenerate. After the S9-FIX gateway-provenance
repair, ESS varies (0.00–0.29) but never reaches `ESS_MIN = 0.5` at any of the
96 cycles: the Rajghat anchor and its witnesses are genuinely co-missing, so the
independence term is frozen at 1/3 (ADR-0009, ADR-0021). Arm 2 abstains on
83–96% of cycles. Its low false-confidence count is universal abstention, not
evidence-gated discrimination. No experiment on that fixture can separate the
mechanism from the fixture defect.

The synthetic fixture isolates the mechanism by construction: an anchor that
drifts and then drops out, witness stations that stay clean, and one gateway
outage that lowers independence without collapsing it. It is a controlled
mechanism test, not evidence about the Subarnarekha network.

## 2. Design

### 2.1 The six S10 conditions (A.0, Option 1 amendment)

The CTO chose Option 1: add a primary dropout window so that C1a — the
false-confidence reduction — is genuinely testable, instead of being an artefact
of a fully unknown window.

| # | Condition | Fixture feature |
| --- | --- | --- |
| 1 | 96-hour window, 6 stations, 576 rows | `2025-06-01T00:00+05:30` → `2025-06-05T00:00+05:30` |
| 2 | One clear primary drift window | `synth-primary` h24–29, observed 1.5–2.25 m low |
| 3 | One primary truth gap | `synth-primary` null h30–36 (exactly 7 rows) |
| 4 | Independent witnesses stay clean | `synth-redundant-02` and `synth-upstream-03` valid h24–36 |
| 5 | Correlated gateway outage | `synth-upstream-01/02` on `gw-up-01`, null h28–38 |
| 6 | Deterministic, fully faulted at generation | `source_version="synthetic-2025-06-01@2026-12-10"`, `arrival_time = event_time + 30 s` |

Base series: 8.0 m at h0 → 10.5 m at h26 → 8.5 m at h50 → flat to h95. All six
stations share the same base trajectory; every station uses the 9.45 m warning
band. A 5 mm post-recession ripple prevents the flat tail from being read as a
stuck sensor.

Faults: primary drift h24–29; primary null h30–36; `gw-up-01` outage h28–38;
`synth-redundant-01` Gaussian noise σ = 0.05 m h28–32; `synth-redundant-02` and
`synth-upstream-03` clean throughout.

### 2.2 Declared deviation from the literal A.0 slope text

A.0's literal test text says the anchor is "lower by `0.15*(h-23)` within
0.01". That literal line is internally inconsistent with the same sentence's
"reads ~1.5–2.5 m low": a bare −0.15 m/h slope starting at h24 reaches only
0.15–0.90 m by h29, which cannot produce the four missed-flood hours that
Condition 4 requires. The fixture therefore uses the schema-native
`start_offset = -1.5 m` plus `slope_per_hr = -0.15 m/h`, so the observed
shortfall is 1.5 m at h24 and 2.25 m at h29. This satisfies "reads ~1.5–2.5 m
low" and Condition 4. The deviation is recorded here rather than silently
relaxing a gate.

### 2.3 The fixture is fully faulted; the manifest is declarative

`tests/fixtures/synthetic_dense.jsonl` already contains every fault. The runner
is invoked with `--fixture`, which sets `apply_faults=False`; the injector is
**not** applied a second time. `manifests/synthetic_001.json` exists only to
declare the same faults, seed 5001 and `data_version` for provenance. Rows carry
both `value` (observed/faulted) and `truth_value` (clean base, null on h30–36).
The runner prefers `truth_value` for labels, so the drift can never corrupt the
truth labels.

### 2.4 A.2 verification gate

`scripts/verify_synthetic_fixture.py` replays the fixture through QC,
reliability, common-mode and consistency one hour at a time, runs Arm 1 and Arm 2,
and asserts six pre-registered conditions. Final parameters: peak hour 26,
drift offset −1.5 m with slope −0.15 m/h from h24, outage h28–38, primary null
h30–36. Conditions 2–5 are checked on concrete hour windows, never on aggregate
counts.

## 3. Results

Provenance for every number below: commit `d59143d` (fixture) and `f115fb0`
(three-arm run), seed `5001`, manifest `synthetic_001`, data_version
`synthetic-2025-06-01@2026-12-10`. Result files:
`results/synthetic_ess.json`, `results/synthetic_c1_table.md`,
`results/eacm/arm{0,1,2}_synthetic_001_798f1ba5.json`.

### 3.1 A.2 gate — all six PASS

| # | Condition | Observed | Required | Verdict |
| --- | --- | ---: | ---: | --- |
| 1 | primary null exactly h30–36 | 7 rows | 7 | PASS |
| 2 | Arm 1 NO_WARNING on null window | 7/7 | ≥ 5 | PASS |
| 3 | Arm 2 ABSTAIN on null window | 7/7 | ≥ 5 | PASS |
| 4 | Arm 1 NO_WARNING on drift window (truth=flood) | 6/6 | ≥ 4 | PASS |
| 5 | Arm 2 ABSTAIN on drift window | 6/6 | ≥ 4 | PASS |
| 6 | median ESS > 0.5 | 0.665556 | > 0.5 | PASS |

### 3.2 ESS distribution

| metric | value |
| --- | ---: |
| min | 0.000000 |
| median | 0.665556 |
| max | 0.998335 |
| distinct values | 5 |
| hours ESS < 0.5 | 13 |
| hours ESS = 0 | 6 |

Decomposition at key hours (coverage / freshness / health / independence /
consistency):

| hour | ESS | coverage | freshness | health | independence | consistency |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0.9983 | 0.999 | 0.999 | 1.000 | 1.000 | 1.000 |
| 24 | 0.0000 | 0.999 | 0.999 | 1.000 | 1.000 | 0.000 |
| 28 | 0.0000 | 0.792 | 0.999 | 1.000 | 0.667 | 0.000 |
| 31 | 0.2984 | 0.448 | 0.999 | 1.000 | 0.667 | 1.000 |
| 37 | 0.5279 | 0.792 | 0.999 | 1.000 | 0.667 | 1.000 |
| 50 | 0.6656 | 0.999 | 0.999 | 1.000 | 0.667 | 1.000 |

The consistency gate fires (0.0 → ESS 0.0) while the anchor drifts against the
clean witnesses. During the primary dropout it cannot fire (no anchor rate), so
coverage does the work and ESS sits at 0.2984. After recovery, upstream
independence stays at 2/3 and ESS sits at 0.6656.

### 3.3 Three-arm EACM cells

| arm | FALSE_CONFIDENCE | MISSED_FLOOD | CORRECT_WARN | SAFE_ABSTAIN | CORRECT_ABSTAIN | COSTLY_ABSTAIN | FALSE_ALARM | UNSUPPORTED_WARN | primary | abstain |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 7 | 6 | 10 | 0 | 0 | 0 | 0 | 0 | 13 | 0.0000 |
| 1 | 7 | 6 | 10 | 0 | 0 | 0 | 0 | 0 | 13 | 0.0000 |
| 2 | 0 | 0 | 10 | 6 | 7 | 0 | 0 | 0 | 0 | 0.1354 |

Arm 0 and Arm 1 are cell-identical: the hard rule supplies all 10 correct
warnings on clean flood hours in every arm, and neither ungated arm abstains.

### 3.4 A.4 non-degeneracy gate — all PASS

| Gate | Observed | Verdict |
| --- | ---: | --- |
| NG-1 median ESS > 0.5 | 0.665556 | PASS |
| NG-2 Arm 2 abstain rate < 0.5 | 0.135417 | PASS |
| NG-3 Arm 2 CORRECT_WARN ≥ 1 | 10 | PASS |
| NG-4 Arm 2 CORRECT_SILENCE ≥ 1 | 73 | PASS |
| NG-5 Arm 2 abstain during h24–36 ≥ 1 | 13 | PASS |
| C1a Arm 2 FC < Arm 1 FC | 0 < 7 (Δ −7) | PASS |
| C1b Arm 2 MF ≤ Arm 1 MF | 0 ≤ 6 (Δ −6) | PASS |

**A.4 RESULT: PASS.** The mechanism is demonstrated non-degenerately on the
synthetic fixture: Arm 2 commits to 73 correct silences and 10 correct warnings,
abstains on only 13 cycles, and the abstentions concentrate on the drift/outage
window rather than covering the whole record.

## 4. Honest framing

This demonstrates the mechanism under controlled conditions. It does **not**
demonstrate the mechanism on real data. The real data is degenerate due to the
shared observation-network outage and co-missing witnesses (ADR-0009, ADR-0021).
Both results are reported. The framework (EACM) applies to both; the accuracy win
is demonstrated only on synthetic data.

The fixture is not evidence about the Subarnarekha network. It is a unit test of
the architecture: that a drifting anchor, a correlated outage and clean
witnesses produce the intended abstain/commit split. Any reader of the paper must
see the synthetic win and the real-data degeneracy side by side.

## 5. Claim Ledger update

Because the A.4 gate passes, C1a and C1b are promoted to **SUPPORTED for the
synthetic fixture only**, with the scope caveat recorded in the ledger. C1
(central) remains **UNSUPPORTED**, because the paper claim covers both real and
synthetic data and the real fixture is degenerate.

Evidence: `results/synthetic_c1_table.json` and
`results/eacm/arm*_synthetic_001_798f1ba5.json` at commit `d59143d`/`f115fb0`,
seed 5001, manifest `synthetic_001`, data_version
`synthetic-2025-06-01@2026-12-10`. The ledger change is recorded in E-0061…E-0064
and in the final S10 ledger note.
