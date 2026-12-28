# RC.7 phase 1 — operational core development

Date: 2026-12-28. Base: `a5583cebd4e88d7f4bf7f91adfb634395cdc8572` (RC.7 Drive hierarchy draft). This is development source, not a release or a deployed plugin. VERSION deliberately remains the published baseline until coordinated release preparation. No private project data, corpus files or third-party material changed.

## Results

- Full local test discovery: 1,142 tests passed, 0 failed (Python 3.12 with the established optional spreadsheet dependencies); 14 new phase-1 tests. The two installation identity tests also passed with explicit pinned-manifest and commit assertions. Replay of the eight earlier adversarial projections: 8/8 blocked; all four negative controls blocked. These are synthetic data tests.
- Packaging preflight passed (196 scientific payload files, logo and dependency checks); no distributable RC.6.1 ZIP was generated from modified source.
- Original RC.7 draft exceeded the compact SKILL entrypoint test limit; router shortened while retaining mandatory safeguards. Initial concurrency implementation exposed the existing method-route subprocess conflict; the same governance writer now runs in the enclosing transaction process with the existing journal and attributable decisions.
- Methodology card and primary-source consultation preserved in the core and made explicit in activation default prompt; knowledge files unchanged. Search/retrieval quality and actual card application belong to phase 2.

## Checklist

| Work item | Implementation | Residual acceptance |
|---|---|---|
| W1-01 | Compact router; explicit unknown/conflict; pinned manifest and source commit identity verification | Verify actual active private Lab installation, not just source or package |
| W1-02 | Exact Drive folder IDs, explicit zero duplicate counts, scoped existing-project legacy exception | Live connector metadata, creation journal and delivery integration/replay |
| W1-03 | Fail-closed typed projections; malformed/empty state tests | Populate projections from canonical state and actual connector receipts, not model guesses |
| W1-04 | Seven-gate projection and human-proof requirements, reservation continuity | End-to-end actual canonical gate approval/reservation reconciliation; no automatic approval |
| W1-05 | Stable raw ID coverage with explicit evidence-bearing dispositions, no orphan/duplicate rows | Reconcile existing import/screening ledger from real provider batches |
| W1-06 | Nonblocking OS lock around cooperating local write/recovery entrypoints, existing journals | External revision CAS, all standalone writer paths, interruption coverage and live read-back; Windows implementation not executed |
| W1-07 | Nonblank context, distinct INCLUDE/EXCLUDE options, recommendation and evidence scope; no preselection | Interactive host submission and partial batch decision replay |
| W1-08 | Count and reason required on stops, explicit net work and evidence-bearing zero-gain reason | Real multi-turn evidence delta and functional Continue testing |
| W1-09 | Verified canonical root link at resume, MINIMAL/FULL parity retained | Actual dashboard rendering and usability in unified host |
| W1-10 | Sync receipt binds project/root/provider/artifact/version/write/read-back reference, rejects partial writes | Actual provider-side receipt verification and read-back; supplied projection is not evidence by itself |

Phase 1 local development checkpoint: passed automated regression. Full acceptance is OPEN. All 18 real host journeys remain NOT_RUN; no claims of equivalent scientific quality, reduced friction, live Drive persistence, or compatibility of the current installed plugin. Do not merge, tag, publish or replace production before later release acceptance.

## Reproduction

Run the full suite with `python -m unittest discover -s tests -q`. Run phase 1 in isolation with `python -m unittest discover -s tests -p test_rc7_phase1.py -v`. Run the packaging preflight with `python scripts/build_plugin_bundle.py --preflight`. Use verified actual installed files and independently pinned values for identity checks.

The local OS lock does not protect unrelated direct file writers, different users/machines, network filesystem semantics or remote Drive operations; it never substitutes for existing journals, canonical evidence or researcher authorization. No automatic project movement.
