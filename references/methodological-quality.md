# Methodological quality — step 3

The live consultation router defaults to `quality_guarded`: retain every
nonempty legacy editorial ranking; for a legacy miss at the reviewed immutable
corpus pin, require at least two distinct curated PT/EN concept anchors, at
least one in the title, and abstain when more than two best-scoring candidates
tie. No expansion for direct SRC-ID requests. The fallback is review-required
editorial guidance, not semantic equivalence or scientific evidence. The
broader FTS/RRF ranker remains explicitly experimental. Use explicit
`--ranker legacy` for old replay comparisons.

Both host profiles retain the offline index and guarded metadata candidates.
Exact catalogued DOI links connect editorial, lead and public PDF locators
without another fetch, never by fuzzy title. Same DOI is NOT proof of same
document version, text, rights, relevance or scientific validity. Open the
actual corresponding source with authorization and confirm exact locator.

## Evidence ladder (do not collapse stages)

1. Locate: candidate ID, original source, version, hash; no reading.
2. Access/read: actual authorized bytes, verify version and scope of reading.
3. Extract: literal page text or precise locator, printed pagination and
   rights/visual review. Extraction does not imply full document reading.
4. Interpret: explicitly relate source, method, question, limitations and
   contrary evidence; label an editorial interpretation [I] not [L].
5. Validate: require independent checks and the researcher's explicit
   contextual decision or gate. The retrieval receipt never validates science.

Compacted results identify location only; full receipt records extraction
state and candidate basis. Do not turn a metadata hit into an approval.
The original 649 cards and 51 PDFs remain hash-pinned. SRC-0466, SRC-0075
and SRC-0128 have specific reviewed limitation overlays in
`scripts/methodology_quality.py`, based on their existing provenance and
methodological cautions; no new primary-source reading or rights clearance.
They are surfaced in both the registry and offline lead view; historical bytes
and old receipts are unchanged. Review independent sources before use.
