# RC.7 final plan — step 3: methodological quality and residual corrections

Stacked on step 2 PR #152. Step 2 public calibration and release audit passed.
No production merge, version increment, cloud provisioning, new private data
collection, actual project mutation or Zenodo deposit.

## Correction decisions
- Retain each nonempty legacy editorial ranking. The newly default live
  guarded fallback is limited to the pinned corpus, distinct bilingual concept
  anchors, at most two equally best candidates, and mandatory review. The
  broader experimental FTS/RRF ranker remains opt-in.
- The ten historical positive no-match questions were recovered (at least one
  annotated editorial target each). All ten actual-public-byte replay
  receipts validate. Frozen 60-query label set: macro annotated precision
  0.665432 -> 0.850617; recall 0.595679 -> 0.728395; 39 -> 49 of 54
  positive queries with at least one annotated editorial target; six negatives
  unchanged. These are developer labels, not independent scientific precision.
  Eight newly worded positive cases and four negative controls: 3 -> 8
  positive targets recovered; no negative editorial matches. These cases use
  known concepts and are not a blind holdout or generalization proof. Five
  frozen positive queries still have no annotated editorial target.
- Explicit limitations for SRC-0466, SRC-0075 and SRC-0128 are delivered as
  reviewed restriction overlays in both profiles. The immutable 649 cards and
  51 PDFs are untouched. Original primary-source review and rights appraisal
  are NOT_RUN; do not elevate leads. Exact catalogue DOI lookup links the
  three channels, not fuzzy title matches or unverified equivalence.
- Evidence ladder and receipt distinguish locating, editorial excerpt, PDF
  page extraction, full source reading, interpretation and validation.
  Compact results expose location only. Validation remains human-governed.
- Migration plan inspects all 20 CSVs and original workbook. Local apply
  requires exact baseline and explicit authorization, private full backup,
  literal round-trip, journal recovery and verified 21-sheet output. Modern
  divergent dual authorities block; older visual layout needs explicit
  human reconciliation, with original archived. Unknown registers block.
  Local apply cannot migrate Drive-native projects absent a real atomic
  multi-file transaction. No real project has been migrated.
- The canonical lock AND staged-worktree lock protect cooperating local
  sessions; original and staged hashes rechecked before each replacement.
  A stale second session must restage. Remote writes are still fail-closed
  without proven conditional transaction; this does not implement distributed
  locking or protect against uncooperative direct filesystem edits.
- Existing contextual screening, author decision controls and hard gates
  preserved. Actual installed ChatGPT/Gemini interaction acceptance belongs
  to step 4; package/fixture parity is not live platform acceptance.

## Reproduce
`python benchmarks/rc7/evaluate_methodological_quality.py`; recorded
[results](../benchmarks/rc7/methodological_quality_results.json).
`python scripts/build_methodology_doi_links.py --check`.
`python -m unittest discover -s tests -p test_rc7_methodological_quality.py -v`.

The existing step-2 cache benchmark was rerun with the revised metadata:
200 to 14 upstream fixture fetches, 11 to 2 simulated provider calls, and
30/30 identical full retrieval results on cache reuse. Compact view now
omits expanded DOI relationships (available on full lookup) and records
location-only state concisely: 326044 to 127360 JSON bytes (60.9% less).
See [step-3 cache recheck](../benchmarks/rc7/scientific_cache_step3_recheck.json).
No actual model token telemetry or provider calls measured. The earlier
benchmark remains a historical checkpoint, not overwritten.

The available Drive connector schema supplies raw-byte replacement and revision
inspection separately, but no conditional revision argument on replacement;
a read-before-write is not an atomic compare-and-swap. Therefore no
experimental remote replacement was attempted.
