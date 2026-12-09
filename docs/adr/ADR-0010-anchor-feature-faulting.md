# ADR-0010 — Anchor faulting is allowed in the feature stream, never in labels

- **Status:** ACCEPTED
- **Date:** 2026-12-08
- **Scope:** P2 fault manifests, the feature/QC path, and the third hero scenario.
- **Related:** `docs/adr/ADR-0004-labels-and-eacm.md`,
  `docs/adr/ADR-0008-evidence-stations.md`,
  `manifests/compound_003.json`, `src/faults/injector.py`,
  `tests/test_manifests.py`.

## Context

ADR-0008 made the anchor `Rajghat_1` a permanent non-target so that no fault
could corrupt truth. P2 needs a harder scenario: the anchor's *feature stream*
drifts while the redundant witnesses still observe a real rise. If the anchor is
never allowed to fail even as an input, the policy is never tested against the
case it exists for — a plausible-looking anchor that is wrong.

The distinction that makes this safe is:

* **Labels** are generated once from the clean, verified Rajghat_1 series and
  are immutable for an evaluation run.
* **Features** are the stream the model and reliability layer see. A manifest
  may corrupt them.

## Decision

1. **Labels are never corrupted.** `data/derived/labels/` is generated from the
   clean source only. No fault manifest may rewrite, drift, mask, or impute a
   truth label. EACM truth always joins to the clean label series.
2. **Features may fault any station, including the anchor.** `compound_003`
   injects a negative `drift_bias` on `cwc-subarnarekha-rajghat` in the feature
   stream only. The drift is a sensor fault, not a hydraulic claim.
3. **Truth stays the clean series.** For `compound_003`, the 16 flood / 4
   no-flood / 76 unknown hours of the ADR-0007 window are unchanged.
4. **The third hero scenario is:**
   * anchor Rajghat_1 drifts **downward** in features (slope -0.03 m/h), so a
     naive anchor-only forecaster can under-read the second flood pulse;
   * Jamsholaghat and Ghatsila are present and show the real rise (they are not
     faulted);
   * supporting compound triad faults (upstream gateway outage on
     Adityapur/Saraikela; stale hold on coarse witness Jamshedpur) keep the
     manifest contract while leaving the primary witnesses intact.
5. **P1 manifests are unchanged.** The permanent anchor-non-target rule still
   applies to `random_001`, `correlated_001`, `stale_001`, `noise_001`,
   `drift_001`, `compound_001`, and `compound_002`. Only `compound_003` may
   fault the anchor, and only with `drift_bias`.

## Consequences

- The manifest validation test now permits an anchor fault **only** in
  `compound_003` and **only** of type `drift_bias`. Any other anchor fault is a
  validation failure.
- Arm 1 (no reliability/abstain) can be fooled by the drifted anchor; Arm 2 may
  QC-flag the anchor, rely on the clean witnesses for evidence, or abstain. That
  is the intended contrast, not a rigged outcome.
- The drift magnitude is a P2 engineering assumption (-0.03 m/h over <=96 h),
  recorded here and tunable only with a new ADR and a re-run of all three arms.
- Coverage caveat: Jamsholaghat and Ghatsila have 20.8% and 1.0% coverage in the
  ADR-0007 hero window, so "redundant witnesses present" holds only for the 20
  valid hours. During the 76 anchor-missing hours, the witnesses are also missing
  (per ADR-0009). The compound_003 scenario therefore stresses the evidence gate
  most in its 20 observed hours, not across the full 96.
