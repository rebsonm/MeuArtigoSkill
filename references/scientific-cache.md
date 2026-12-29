# Scientific reuse and cache — RC.7 final plan, step 2

Before new discovery, locate related prior records in the [scientific
memory](scientific-memory.md), then check exact scope, evidence and freshness.
Do not confuse lexical similarity with equivalent provider queries. Preserve
original query syntax, provider, filters, limit, project, protocol, method
profile, search intent and original search date. A similar query is a
review candidate only; never automatically skip it. Reuse does not approve
a gate, prove full-text reading, or establish exhaustive coverage.

## Private cache setup and portability

Use an explicitly authorized existing private local directory outside the
canonical project (on POSIX mode 0700), never in the plugin bundle or a
public/shared directory. It is disposable, not a second authority.
The original export/PDF/receipt and canonical rows remain in the project.
No credentials or private project data are sent through the public cache.
No cache is silently created. If there is no executable local runtime or
authorized directory, use native read tools to locate the actual prior
canonical record, inspect its scope and evidence, and report NOT_RUN for
the Python cache. Do not assert that a remote write or a cache hit occurred.

## Pinned public methodology

Use the existing local TRACE command with the explicit immutable corpus
commit and add `--cache-dir ABSOLUTE_PRIVATE_PATH` to the allowed script
arguments. All three retrieval channels reuse only independently
hash-pinned, eligible bytes (catalogs, original editorial/lead records and
reviewed licensed public PDF files). Each local hit is rehashed before use,
and all existing logical request/byte/context bounds still apply.
Different pins, unpinned records and changed bytes cannot hit. A corrupt
local entry blocks that channel; do not silently trust it or replace it.
The cache does not bypass rights checks or validate scientific meaning.
Step 2 retained the legacy ranker. Step 3 uses the guarded legacy-first fallback
for pinned live consultations; the broader experimental ranker stays opt-in.

`consult_live_methodology.py --compact` is an explicit metadata-only view
for locating material previously reviewed; it strips passages and is
not proof of reading or appraisal. New scientific analysis still needs
relevant original text. Receipt transport fields distinguish logical
lookups from actual upstream fetch calls; a local fixture fetch is not a
network request. The cache re-runs selection/extraction on pinned bytes;
it does not trust previously generated AI text or fabricated page extracts.

## Project-local bibliographic reuse

For the optional provider CLI, use `bibliographic_workflow.py search`
with the existing authorized `--project`, an `--out-dir` inside it, the
literal query/provider/limit/intent, and `--cache-dir ABSOLUTE_PRIVATE_PATH`.
The ordinary discovery cache can reuse only a complete retained local
export with an unchanged hash, matching receipt and exact scope. For
previously registered searches also check the original search, trace
and screening identifiers. Do not duplicate the export or its scientific
register rows on a hit. Original execution date is preserved. A miss
requires existing opt-in `--allow-network`; the cache never grants access.
`--force-refresh` explicitly skips reuse. UPDATE, REPLICATION and
COUNTER_EVIDENCE always require a fresh search; partial, failed, blocked,
unstable or future timestamps never qualify.

Engineering defaults: bounded discovery expires after 24 hours, empty
complete responses after one hour. These are not a claim that all studies
or laws remain current for that duration; stricter research requirements
override reuse. Historical exports without complete scope proof are
candidates for manual review, not retroactively authenticated hits.

Both profiles can run `scientific_cache.py lookup PROJECT --cache-dir PATH
--provider openalex --query "literal query" --limit 50 --similar` without
network. Add `--registered` to check a previously registered run.
Similarity uses the canonically derived topic index only on a miss.
Gemini Web excludes network-dependent connectors but retains this read-only
helper. A different local project binding, changed protocol or method
profile creates a miss; rebuild from the verified originals rather than
forcing a match. The private index holds only scope digests and a
receipt locator/digest.

## Native and historical search preflight (all providers)

Before a native ChatGPT/web search or any other discovery, use the
provider-neutral read-only ledger preflight:

`scientific_cache.py history PROJECT --query "literal query" --provider "original database/source label" --filters "original filters" `

Provider and filters are optional exact recorded values, not aliases or
inferences. The helper returns bounded, ranked original search IDs, sheet
locators, row hashes and recorded trace links. Exact literal matches with
matching provider and filters rank ahead of lexical candidates. Missing
scope or receipts are not recreated. No original query or evidence prose
is emitted. Consult those canonical rows and the retained original sources
before deciding whether another search is necessary. If the original
record and evidence answer the task, reuse their established findings;
do not log a new search that did not run. If coverage, currentness or
provenance is inadequate, execute only the necessary new search.
Native search records are never promoted into verified connector cache
hits by this helper, even on exact query/source/filter match. Explicit
UPDATE, REPLICATION and COUNTER_EVIDENCE still require fresh searches.
When both CSV and workbook authorities coexist, reconcile first. On a
host with no local runtime, perform the equivalent read-only lookup in
the verified canonical ledger; report that the executable was not run.

## Retained PDFs and analysis artifacts

Use `scientific_cache.py artifact PROJECT RELATIVE_PATH --sha256 DIGEST`
to check exact retained original bytes against a previously recorded hash
(e.g. the full-text tracker or TRACE output). Only use the digest from an
actual canonical record, not a self-generated assertion. Reopen that
record and its version/locator/limitations before using the existing
extraction or analysis. Do not repeat a verified unchanged extraction
solely because a new chat starts, but re-evaluate when method, pages,
rights, evidence or scope changes. A matching hash proves byte identity
only. No unrestricted cache of licensed full text or private AI summaries
is created.

No automatic deletion or publication. Cache capacity is bounded; a full
cache permits normal authorized retrieval while not adding an entry.
Use explicit operator review for cleanup. Synthetic reductions in actual
upstream fixture calls, serialized projection bytes and estimated tokens
must be reported separately from live provider calls, latency, real
platform token telemetry and scientific quality.

For a retained local script output use `scientific_cache.py trace-reuse PROJECT
--trace-id TRACE-0001 --arguments-sha256 DIGEST`. It checks the canonical confirmed
TRACE and receipt, exact executable and argument digest, unchanged declared
inputs (including protocol, method profile, project config and at least one
additional research input) and output bytes. Incomplete or changed scopes
cannot hit. Temporary projection inputs are unavailable after commit unless
readmitted through a verified projection. The result is an artifact candidate
requiring human scientific review, not a new execution or gate approval.
