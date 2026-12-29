# RC.7 phase 2 — methodological retrieval development checkpoint

Date: 2026-12-28. Parent: phase 1 draft PR #145, public corpus pin 970f6f3d599532071234a4550d1d2e09a9616874. Development only. No publication, no private project data, no cloud database provisioned, no changes to the original 649 cards or 51 PDFs.

## W2 checklist

| Item | Executed | Open acceptance |
|---|---|---|
| W2-01 | All 700 SHA-256 values verified; permanent path-based IDs plus historical EC aliases; generated public manifest; 174 editorial, 475 leads, 51 PDFs; SRC-0385 excluded | Future catalogue evolution/version governance; independent rights review |
| W2-02 | Trigger-specific metadata receipts, existing TRACE integration, guard rejects missing lookup/application proof; explicit NOT_RUN fallback | Actual host trigger detection and continuity on real projects; trace subprocess integration tested synthetically, not live |
| W2-03 | Bundled progressive native metadata index (174 editorial leads); one pin shared by readers; RC.7 quantitative package check already patched in phase 1 | Native GitHub connector and fallback journeys on actual installed plugin |
| W2-04 | Shared maximum 10 requests, 24 MB, soft 40-second deadline before next call; catalogue hash pin check; apportioned context; stable IDs and structured limits | Actual provider latency and partial-failure recovery. Deadline does not cancel an in-flight request |
| W2-05 | 60 developer-annotated editorial metadata queries, 6 families, 54 positive / 6 negative, language and per-query results, actual local three-channel replay | Independent relevance adjudication; PDF and registry ranking benchmarks; semantic false support and conflicts cannot be established by metadata |
| W2-06 | SQLite FTS5/BM25, generic PT/EN aliases, reciprocal-rank fusion; optional experimental editorial ranker | Promotion REJECTED: precision decreased despite recall and nDCG gains. No embeddings or managed service |
| W2-07 | All catalogue schemas/files/hashes checked, all 51 PDFs parsed with first-page text, stratified structural sample of 17 | Independent scientific and legal/rights review NOT_RUN. Three sampled lead cards lack an explicit limitation-marker match (SRC-0466, SRC-0075, SRC-0128); review wording/context before editing |
| W2-08 | Existing bounded metadata pagination and dedupe retained; distinct counter-evidence search intent persisted, coverage scope explicit; real PDF page-index extraction in local replay | Live providers and full-text scientific appraisal, project ledger reconciliation, printed page-label verification |

## Benchmark (frozen test queries; developer labels)

Source: `benchmarks/rc7/method_queries.tsv` and `method_retrieval_results.json`. 54 positive queries, six negatives. Baseline is the actual editorial `_relevance` lexical score on the same 174 metadata records. Candidate expands generic bilingual aliases, ranks eligible metadata with SQLite FTS5/BM25, fuses legacy and BM25 results with reciprocal ranks. The catalogues and question files are SHA-256-pinned in the report. Developer relevance labels are partial, non-blind, and not a scientific citation-quality assessment. Precision here is fraction of returned items in the annotated target set, not adjudicated true precision. Recall@5 0.595679 → 0.780864; nDCG@5 0.672501 → 0.815323; annotated precision 0.665432 → 0.551852. Median ranking latency 8.34 → 4.84 ms for the measured local run; not network/host latency. Six negative queries never matched either ranker. All six families improved recall, but precision fell, so the promotion gate failed. Keep the default legacy mechanism; do not claim a production quality improvement. An external blind relevance review and untouched holdout queries are required before another promotion attempt.

Separate three-channel actual-public-file replay: 60/60 metadata receipts structurally valid, 41 retrieved for review, 3 bibliographic leads only, 16 no match (including all six negative controls); 9 extracted PDF page excerpts (not full texts, not independently reviewed). The ten positive no-match cases remain gaps. No live network or host execution was claimed. Per-query evidence only metadata and provenance.

## SpannerCG decision

Google's Spanner Code Graph (SpannerCG) indexes software symbols/relationships and provides navigation and impact analysis via MCP for coding agents. It is not a scholarly corpus retrieval engine. Official sources:
- https://cloud.google.com/blog/products/databases/cut-ai-coding-agent-token-costs-with-code-graphs-on-spanner
- https://codelabs.developers.google.com/spannercg-code-graphs-ai-agents
- https://docs.cloud.google.com/spanner/docs/graph/overview

Phase 3 will separately compare code-navigation SpannerCG (public repo only, no cloud deployment without authorization) and a typed scientific graph with evidence, decisions, limitations and provenance. The latter can be tested locally before considering managed Spanner Graph. No product benefit claims transfer from vendor benchmarks.

Full local automated suite: 1,158 tests passed (16 new phase-2 tests). Packaging preflight passed; no host validation implied.
## Reproduce

- `python benchmarks/rc7/build_methodology_manifest.py`
- `python benchmarks/rc7/run_method_retrieval.py`
- `python benchmarks/rc7/audit_corpus_review.py` (PyMuPDF required)
- `python benchmarks/rc7/replay_method_consultation.py` (PyMuPDF required for PDF extraction)
- `python -m unittest discover -s tests -q`
- `python scripts/build_plugin_bundle.py --preflight`

Phase 2 is a local development checkpoint, not completed independent/human acceptance. The 18 real host journeys remain NOT_RUN. Phase 1 pending acceptance remains open. No new release ZIP emitted or active plugin updated. Preserve rollback.
