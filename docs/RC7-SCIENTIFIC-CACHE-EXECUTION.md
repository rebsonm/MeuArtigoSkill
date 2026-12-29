# RC.7 candidate — final plan step 2: scientific cache

Stacked on the persistent scientific memory candidate. No production release,
version change, Zenodo deposit or automatic scientific gate approval.

## Implementation

- Project-bound exact search reuse checks retained receipt and CSV digest,
  original provider, literal query, limit, intent, protocol, method profile,
  project identity and connector contract. Registered runs additionally check
  canonical search, TRACE and screening records, including API-form identifiers
  previously missed by the memory/graph.
- Pinned public methodology cache checks independent source hashes on each hit,
  across editorial cards, PDFs and bibliographic leads. Extraction and ranking
  still run locally; selection quality remains governed by the existing policy.
- Optional compact metadata projection retains provenance and material
  restrictions but is not an evidence passage or new appraisal.
- Local artifacts and confirmed TRACE output candidates can be checked against
  prior digests and unchanged declared input/executable/argument scope.
- Shared offline lookup is packaged for both ChatGPT and Gemini. No native host
  runtime acceptance is implied by archive parity or local executable tests.
- Cache is private, opt-in, bounded and disposable; the canonical workbook and
  original retained files remain authoritative. No central/distributed cache,
  credential cache or automatic eviction. Historical incomplete receipts need
  manual review. DISCOVERY expires after 24h (empty complete results after 1h);
  UPDATE, REPLICATION and COUNTER_EVIDENCE always require new research.

## Reproduction

Run `python benchmarks/rc7/evaluate_scientific_cache.py` using the repository's
test dependencies. See [recorded results](../benchmarks/rc7/scientific_cache_results.json).
The purposive repeated fixture workload recorded 200 to 14 methodology upstream
fixture fetches (93% fewer), 30/30 identical full methodology/lead results,
11 to 2 simulated provider calls (81.8% fewer), and 246034 to 98900 serialized
JSON bytes (59.8% less) in the explicit metadata-only view. No model tokens,
live network or scientific validity measured. These are not representative
production estimates and do not authorize scientific conclusions from metadata.
The offline test suites verify invalidation, integrity, no duplicate registration,
canonical workbook projection, and cross-bundle reuse.
