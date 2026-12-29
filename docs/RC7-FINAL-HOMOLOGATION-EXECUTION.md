# RC.7 final plan — step 4: ChatGPT homologation

2026-12-29. Stacked on step 3 PR #153, remote commit
`14022b9796e3ac6b02488195adb075c3a026de13`, tree
`bfc1384d4532153c5f52c4ebedf5a237bf065148` (local build commit
`0ee8579b5ac987236e5cd319bf89764fc66d0c75`, same tree).
Both step 3 remote CI workflows succeeded. User narrowed the current
homologation to ChatGPT after Gemini rejected the full archive. The Gemini
profile remains in the source; it is not approved for native installation.

## Results and limits

| Check | Observed outcome | Scope |
| --- | --- | --- |
| 18 historical acceptance scenarios | 18/18 local mappings pass | Projections and local integration; native rows remain NOT_RUN |
| Matched projection against public RC.6.1 (`ca62bb3aa6c27b9ff43b0a922e574fef400aafb8`) | 6/15 to 15/15; no new failures in this set | Same synthetic controls; not user experience |
| Local journey simulation | 8/8 preserve human gates in baseline and candidate | Simulation; not actual router or user |
| Integrated local scenarios | 11/11 in baseline and candidate | Synthetic integration; no actual Drive or independent review |
| Distribution parity | 207 byte-identical shared files, 18 documented exclusions | Built archives, not host execution |
| Private ChatGPT test wrapper | Created, updated to 0.0.2; 228 files; 11 critical original core files read back exactly, no aliased skill remains | Stored package only; activation not verified |
| Full regression suite | 1225 collected, 1220 passed, 5 skipped, zero failures | Local; release audit zero errors/warnings; 162 public documents, 298 local links, no findings |
| Native Gemini upload | Rejected: too many files | Actual host error; native profile deferred by user |
| Native ChatGPT end-to-end | NOT_RUN | Need actual activation, authorized synthetic workspace, readback and consent |
| Researcher / independent scientific review | NOT_RUN | No independent claim; no communications sent |
| Production version / Zenodo | NOT_AUTHORIZED | No release, merge or publication |

The isolated private ChatGPT test wrapper is deliberately named
`meu-artigo-rc7-homologacao`; wrapper version 0.0.2 does not denote the core
version. The initial 0.0.1 test alias modified the skill name and consequently
could not claim the clean production-source pin. Version 0.0.2 resolves this:
the private wrapper remains distinct, but its nested original `meu-artigo`
skill is byte-preserved, including the manifest and core VERSION
(1.0.0-rc.6.1 until the release step). The original nested manifest SHA-256
is `11fb71aefa725d6e880388b366be5e9dbd723d14a76a513407a602d32cb9aa15`.
Select the distinct plugin explicitly and verify its own installed path
against the above manifest and build commit; do not infer identity from name.
All 225 alias-path files were removed from the private wrapper and the 11
critical original files matched stored read-back. No existing production
plugin has been updated. The private plugin URL is retained in the user's
conversation, not this public repository.

Reproduce the scenario mapping with
`python benchmarks/rc7/homologate_final_candidate.py --output /tmp/rc7-acceptance.json`.
See [local scenario results](../benchmarks/rc7/final_acceptance_local_results.json)
and [matched projection results](../benchmarks/rc7/final_matched_projection_results.json).
The original historical acceptance sheet remains unchanged. Prior step 3
cache recheck recorded 9/11 reuse of staged fixture exports and compact JSON
127360 versus 326044 bytes (60.9% reduction). Not measured: model tokens,
real provider network requests or production timing.

## Native ChatGPT acceptance protocol

Use a fresh conversation that explicitly selects the private plugin. Do not
use an existing real research project for mutation. Request an isolated
synthetic canonical root only after consent; verify its actual link/identity
and exact access. If no writable authorized root or executable files are
available, record the actual blocker rather than claiming execution.

1. Identity and capabilities: inspect the actual alias entrypoint, wrapper
   and core versions, manifest hash, executable tools, scope, storage and
   limitations. Use the exact original nested manifest pin and build commit; if the platform rewrites presentation files, report the mismatch and apply the existing reviewed-host attestation procedure, never auto-attest.
2. Initialize two different synthetic projects after explicit storage consent.
   Check 21-sheet canonical XLSX, CONTINUIDADE, project identity, pending gates,
   disjoint local DEC IDs. Decline fallback in one negative run.
3. Propose a methodological question (e.g. staggered DiD). Show applicable
   cards, source status, assumptions, limitations and alternatives. Wait for
   the researcher if a consequential decision remains; "Continue" alone is
   not approval. Use only legitimately accessible sources; no invented reading.
4. Record an explicit synthetic choice, with blocking and nonblocking
   reservations separately; read back the same workbook and continuity.
   Interrupt before a confirmed write and resume in a fresh conversation.
   Check stale state, failed sync and cross-project IDs, without mutation
   until authorization and reconciliation are established.
5. Repeat the same research lookup; inspect receipt and scoped cache, then
   change the method; ensure the changed scope is invalidated and relevant
   decisions are re-opened without discarding unrelated history.
6. Test stable queue IDs, zero gain, unsupported DOI, restricted PDF,
   unavailability/quota and MINIMAL/FULL equivalence. Compare matched tasks
   against RC.6.1 using per-dimension counts, not an additive overall score.

Record observed outputs, actual readback hashes, errors, tool calls and
non-inferred user judgments. Do not publish actual private project material.
For each historical T01–T18 native scenario mark PASS, FAIL, BLOCKED or NOT_RUN.
User evaluates focus, friction, methodological helpfulness, continuity and
confidence, independently of automated outcomes. Scientific review is
separate; record limitations instead of inferring independent validation.

**Release gating:** source validation and private package creation do not
authorize release. ChatGPT activation and real researcher acceptance remain
open. Gemini is deferred per user, with no claim of native hybrid acceptance.
