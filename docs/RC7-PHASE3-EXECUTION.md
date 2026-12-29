# RC.7 phase 3 — typed scientific context and code-navigation comparison

Development checkpoint. The researcher explicitly accepted the phase-2 development checkpoint and requested phase 3. Parent PR #146 remains a draft; accepted work is preserved, not merged into production. The scope follows the phase-2 execution document: compare public code-graph navigation with a typed scientific graph, advance the already implemented project graph, and avoid cloud provisioning.

## Implemented

- Expanded the existing read-only graph with typed evidence, counter-evidence, prior evidence, search, synthesis, tracking, decision, gate and snapshot relationships. Each returned edge identifies the register, exact row ID and column. Source reading, semantic warrant and independent scientific validation are not inferred from references.
- Evidence-to-full-text bindings are reconciled with the existing tracker. Conflicting or missing references are reported; malformed or duplicate-ID registers are quarantined from the projection. A detected concurrent register change returns no mixed snapshot. Limitation, locator and appraisal fields are shown only as presence flags.
- Directional impact review follows reverse recorded dependencies, retaining curated method hints as review candidates. Material method-change preflight now returns this bounded impact map. The existing continuation uses the richer context without a second canonical register. Prior/current local projections can be compared by record/register digests; disappearance from a bounded projection does not establish deletion.
- Root-bound comparison, bounded output, targeted unresolved references and count of omitted issues. No automatic research decisions, gate transitions, or external transmission.

## Public code navigation comparison

Google SpannerCG is a software-symbol graph and MCP tool, useful for import/call navigation and change impact. Google describes Cloud Spanner or local Spanner Omni deployment in https://codelabs.developers.google.com/spannercg-code-graphs-ai-agents . Docker and gcloud are unavailable in this execution environment. No Google Cloud resource or billing account was provisioned; actual SpannerCG execution and vendor-reported performance were not tested.

A development-only Python AST baseline was executed on the tracked public scripts, without private projects. It indexed 98 files and 171 static import relationships. Five manually inspected direct-import queries had 24 expected edges: lexical search returned 25 candidate files, AST returned 24, both recovered all 24 annotated importers. The AST graph also returned recorded source lines and paths from commit_method_field/research_resume_brief via scientific_context to methodology_receipt. This measures static navigation only, not function runtime, MCP behavior, independent labels, or token reductions.

## Scientific graph scale exercise

Three disposable datasets with 100, 1,000 and 5,000 record/source/evidence/claim chains were exercised. Each recovered the same eight expected related nodes from a specific record, including both evidence roles, decision, gate and snapshot; zero other nodes in this constructed scenario. At 5,000 chains, the canonical registers totalled 1,349,438 bytes and the bounded metadata projection about 5.6 kB. This is a size comparison, not measured context-token savings: the program still reads the registers and the agent must read relevant original records before scientific conclusions. All three runs confirmed no write by the graph and detected a controlled change to the evidence digest. Timings are single local measurements, not production latency.

Reproduce:
- `python benchmarks/rc7/evaluate_code_navigation.py`
- `python benchmarks/rc7/evaluate_scientific_graph.py`
- `python -m unittest discover -s tests -p test_rc7_phase3.py -v`
- `python -m unittest discover -s tests -q`

Raw synthetic and public-code results are in the corresponding `*_results.json` files. No private research project was accessed. The local Python implementation is the recommended current approach because it reuses canonical registers, has no service dependency, and is demonstrably bounded on these fixtures. Reconsider managed graph infrastructure only if real installed-host measurements establish a requirement. Independent scientific review, actual ChatGPT/native Drive journeys, real corpus provenance and semantic impact, and the actual SpannerCG runtime comparison remain open. The researcher has not approved phase 3 or a production release.

Subsequent checkpoint: on 2026-12-29 the researcher approved phase 3 and requested the final phase. Approval covers this development checkpoint, not production publication. See `RC7-PHASE4-EXECUTION.md` for the integrated acceptance status.
