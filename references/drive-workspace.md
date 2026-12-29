# Canonical persistent research workspace

## Purpose

Treat the persistent project workspace as the project memory. Google Drive is the canonical default workspace for Meu Artigo. It must be attempted and verified before the Skill falls back to platform/Work/local artifacts. The chat is never the source of truth. Every material research action must leave a durable artifact that another agent can inspect and continue.

Storage resolution is a blocking first-run gate:

1. check whether Google Drive is connected and writable;
2. if not, surface the platform connection/install flow and wait for the user's authorization action;
3. verify the connection again;
4. if it is still unavailable, ask explicitly whether the user wants to continue without Drive using only Work/platform/local artifacts;
5. only an explicit affirmative answer authorizes fallback;
6. if fallback is not authorized, stop at storage onboarding rather than creating an unsynchronized local canonical project.

When Drive is connected, create or resume the canonical logical structure in Drive before substantive searches. Do not create a parallel authority in Work/local storage. Local files may exist as temporary staging artifacts, but must be synchronized to Drive before they become canonical project state.

## Verifiable publication of the complete Drive tree

A Drive connection, one test file or a ZIP archive is not evidence that the
entire project is accessible. For an explicitly authorized Drive project,
follow [the host-assisted delivery procedure](drive-delivery.md). Check the
expected folder and file counts, correct parents and remote readback. Report
INCOMPLETE until verified; never overwrite files or infer scientific-gate
approval from delivery status.

## Mandatory container hierarchy in Google Drive

The canonical location is **My Drive/MeuArtigo/ARTIGO_<short-title>_<YYYY>/**.
`MeuArtigo` is one shared container folder **directly under My Drive root**;
every canonical project root is a **direct child** of that container. Existing
project folders may retain previously approved names; their verified parent
relationship remains mandatory. Never create a new project directly at Drive
root, in another container, or in a guessed same-name folder.

Before creation, obtain real Drive folder IDs and parent IDs: locate the
unique `MeuArtigo` container by checking its parent is My Drive's root;
reconcile duplicates before mutation; identify any existing project by ID
and parent; create only when the correct parent is verified. After creation,
read back the project's parent ID and validate it equals the verified
`MeuArtigo` ID. If parentage cannot be verified, **stop creation**, report
the blocker, and do not silently fall back to My Drive root.

Existing misplaced projects require a separately verified relocation plan;
never move or duplicate a canonical workspace without checking all source
references, permissions, and preserving scientific decisions and records.
For isolated offline projection checks use
`scripts/drive_hierarchy_policy.py`, which never authenticates Google Drive
or performs remote writes.

## Folder tree

Use a project root named `ARTIGO_<short-title>_<YYYY>` unless the user supplies another title.

```text
ARTIGO_<short-title>_<YYYY>/
├── 00_Gestao_e_Continuidade/
│   ├── CONTINUIDADE.md  ← única continuidade canônica; não criar cópia na raiz
│   ├── PROTOCOLO.md
│   ├── PROJECT_CONFIG.json
│   ├── RASTREABILIDADE.md
│   ├── Snapshots/
│   └── MATRIZ_MESTRA_<short-title>
├── 01_Auditoria_de_Novidade/
│   ├── Notas_de_Auditoria/
│   └── Artigos_Semente/
├── 02_Buscas_e_Exports/
│   ├── Scopus/
│   ├── Web_of_Science/
│   ├── Outras_Bases/
│   └── Snapshots/
├── 03_Screening_e_FullText/
│   ├── FullText_Corpus/
│   ├── Pendentes_de_Acesso/
│   └── Excluidos_com_Justificativa/
├── 04_Evidencias_e_Sintese/
│   ├── Notas_de_Sintese/
│   ├── Figuras_e_Modelos/
│   ├── Claims_Ledger/
│   ├── MAPA_CORPUS.md
│   └── MAPA_CORPUS.json
├── 05_Manuscrito/
│   ├── Rascunhos/
│   └── Versao_Canonica/
├── 06_Submissao/
│   ├── Regras_da_Revista/
│   │   ├── JOURNAL_PROFILE.json
│   │   └── JOURNAL_PROFILE.md (when populated)
│   ├── Arquivos_Finais/
│   └── Comprovantes/
└── 99_Arquivo_Historico/
```

Create only the optional subfolders needed by the project. Never delete an older valid artifact merely because a newer version exists; move superseded material to `99_Arquivo_Historico/` when cleanup is necessary.

## `CONTINUIDADE.md`

This is the first file every resumed session must read. Prefer a raw Markdown file. If the runtime cannot upload/update raw Markdown directly, maintain an equivalent Google Doc and a local Markdown mirror, then synchronize the raw `.md` when file upload becomes available.

Required sections:

```text
# CONTINUIDADE — <project>
Updated: <ISO date/time>

## 1. User research input
- Original problem/topic/question supplied by the user.

## 2. Current research object
- Current question
- Objective
- Intended contribution
- Article/review design
- Scope and exclusions

## 3. Tool and integration status
- Google Drive
- Consensus
- Scite
- Firecrawl/web
- Scopus access
- Web of Science access
- Other relevant sources

## 4. Canonical workspace links
- Project root
- Master matrix
- Protocol
- Manuscript

## 5. Frozen decisions

## 6. Search status
- Search families and canonical versions
- Executed runs
- Counts
- Invalid/superseded runs

## 7. Deduplication and screening status

## 8. Full-text status

## 9. Evidence-matrix status

## 10. Synthesis status

## 11. Manuscript status

## 12. Journal/submission status
- Target journal
- Journal construction mode
- JOURNAL_PROFILE status/source/verification date
- Formal-rule compliance
- Scientific journal dialogue status

## 13. Open issues and blockers

## 14. Next valid action

## 15. Change log
- timestamp — material change — rationale

## 16. C.A.D.A. dashboard
- Current stage
- Stage outcome required
- READY items
- IN_PROGRESS items
- WAITING/BLOCKED items
- Hard/external deadlines
- Internal targets
- Next valid action with CADA_ID, owner, and due
- Recently completed items with evidence
- Work-management provider/container/sync health
```

Update this file after every material stage, after any invalid search/export, after a major methodological change, and before ending a long work session.

## `RASTREABILIDADE.md`

This is the human-readable process-provenance artifact. Unlike `CONTINUIDADE.md`, which describes the current state and next action, `RASTREABILIDADE.md` explains how material parts of the project were constructed.

Maintain references to major method changes, canonical search versions, corpus milestones, evidence/synthesis decisions, AI-assisted steps, human verification, manuscript versions, and submission artifacts.

Use `13_Traceability_Log` as the structured source and keep this Markdown file as the readable synthesis.

## Master tracking matrix

Create exactly one authoritative `MATRIZ_MESTRA_<short-title>.xlsx`. New projects have 21 tabs (20 exact operational register stems plus the derived corpus view), with full headers from `scripts/init_project.py TABLES`. The following schema overview is supplementary; [storage mapping](storage-mapping.md) governs canonical XLSX persistence. Keep unused tabs; never save active register CSV files alongside the workbook.

### `00_Projeto`

Key/value project metadata:

```text
Field | Value | Status | Updated | Notes
```

Include: research problem, current question, objective, contribution, article type, review type if applicable, target journal, languages, years, current scientific stage, C.A.D.A. governance status, primary work-management provider, external project/container URL, and canonical project folder URL.

### `01_Protocolo`

```text
Item | Decision | Rationale | Status | Version | Updated
```

Use for scope, criteria, databases, date limits, document types, screening rules, full-text rules, snowballing rule, stopping rule, and method-label decisions.

### `02_Search_Log`

```text
Search_ID | Date | Database_or_source | Conceptual_blocks | Literal_query | Filters | Records_found | Records_exported | Export_file_or_URL | Status | Iteration | Notes
```

Never rewrite an executed query in place. Create a new search version.

### `03_Screening`

```text
Record_ID | Source_database | Search_ID | Title | Authors | Year | DOI | Other_identifier | Abstract | Document_type | Language | Pass1_decision | Pass1_reason | Pass2_decision | Pass2_reason | Duplicate_status | Canonical_record_id | Notes
```

### `04_FullText_Tracker`

```text
Record_ID | Priority | Full_text_status | Version_accessed | Access_source | Access_date | Full_text_decision | Exclusion_reason | Evidence_matrix_id | File_or_URL | Notes
```

### `05_Evidence_Matrix`

```text
Evidence_ID | Citation | DOI_or_persistent_ID | Construct_or_concept | Definition_or_claim | Problem_tension_or_risk | Mechanism_relationship_or_finding | Study_design_or_source_type | Sample_data_or_material | Context | Process_or_stage | Actors_or_roles | Decision_right_or_action | Observable_evidence_or_artifact | Boundary_conditions | Limitations | Transferability_to_question | Evidence_role_or_strength | Supporting_locator | Epistemic_label | Notes
```

### `06_Journal_Dialogue`

```text
Journal_article | Why_relevant | What_it_already_says | What_new_article_adds | Use_in_manuscript | Citation_status | Notes
```

Use only when a target journal is known.

### `07_Normative_Corpus`

```text
ID | Institution | Document | Year | Jurisdiction | Authority_type | Scope | Relevant_constructs | Mechanisms | Lifecycle_stage | Binding_status | URL | Include_status | Version_or_access_date | Notes
```

Use only when the research problem requires institutional, legal, standard, policy, or professional authority.

### `08_Synthesis_Log`

```text
Synthesis_ID | Category_or_theme | Evidence_IDs | Cross_source_pattern | Contradictions | Boundary_conditions | Inference | Epistemic_status | Decision | Notes
```

Use to make the transition from article-by-article notes to cross-source synthesis explicit.

### `09_Claims_Ledger`

```text
Claim_ID | Manuscript_section | Claim_text | Claim_type | Evidence_IDs | Counter_Evidence_IDs | Locator_status | Alternative_explanations | Boundary_conditions | Single_source_dependency | Strength | Robustness_status | Robustness_notes | Trace_IDs | Gate_ID | Human_validation | Draft_status | Notes
```

Every important manuscript claim should eventually be traceable to evidence IDs, actual empirical results, or a clearly marked original proposition.

### `10_Submission_Checklist`

```text
Item | Requirement | Source_of_requirement | Status | Evidence_or_file | Notes
```

### `11_CADA_Control`

```text
CADA_ID | Item_type | Title | Description | Scientific_stage | Captured_at | Source_or_trigger | Assigned_to | Execution_mode | Priority | Dependency_IDs | Next_action | Deadline | Deadline_type | Status | Evidence_of_progress | Completion_evidence | Related_artifact | Related_research_IDs | Blocker | Last_updated | External_manager | External_item_ID | Notes
```

This is the canonical operational-control table. Use stable CADA_ID values and never recycle them.

### `12_PM_Sync`

```text
CADA_ID | Provider | Workspace_or_site | Container_ID | External_item_ID | External_URL | External_status | External_assignee | External_due | Canonical_status | Canonical_assignee | Canonical_deadline | Last_pushed_at | Last_pulled_at | Sync_status | Conflict | Notes
```

Use only when a work-management provider is connected. Preserve one row per CADA_ID × provider.

### `13_Traceability_Log`

```text
Trace_ID | Timestamp | Scientific_stage | CADA_ID | Actor | AI_platform_or_tool | Model_or_version | Action_type | Action_summary | Input_or_source | Source_or_artifact_IDs | Decision_or_output | Rationale | Artifact_before | Artifact_after | Verification_method | Human_validation | Related_Search_IDs | Related_Record_IDs | Related_Evidence_IDs | Related_Claim_IDs | Prompt_or_instruction_summary | Reproducibility_information | Materiality | Status | Notes
```

Use stable `TRACE-####` identifiers. Record material scientific-process events, not every conversational action.

### `14_AI_Use_Log`

```text
AI_Use_ID | Date | Scientific_stage | CADA_ID | Trace_ID | Platform_or_tool | Model_or_version | Purpose | Input_category | Output_category | Materiality | Human_review_method | Human_decision | Accepted_modified_or_rejected | Related_artifacts | Disclosure_required | Disclosure_text_or_note | Notes
```

Use stable `AIUSE-####` identifiers for material AI use. This tab supports transparency and journal-specific disclosure.

### `15_CADA_Dashboard`

```text
Metric | Value | Last_updated | Notes
```

This is a derived human-readable management view. Suggested metrics include current stage, active/blocked/overdue items, next action, external deadline, completion rate, traceability gaps, substantive AI uses pending human review, and external-manager sync health.

The dashboard is never the source of truth; derive it from canonical tables.

## Snapshot and filename rules

Preserve stage history. Use names that encode stage, source, version, count, and date when useful.

Examples:

```text
SCOPUS_S1_R1_RAW_1029_2026-10-05.csv
WOS_S2_R2_FULLRECORD_322_2026-10-05.xlsx
GLOBAL_PRE_FULLTEXT_434_2026-10-05.xlsx
FULLTEXT_TRACKER_v03_2026-10-06.xlsx
```

These are examples of naming syntax only; never reuse the counts, dates, search families, or substantive content in a new project.

Rules:

- raw exports are immutable;
- invalid exports remain preserved and are marked INVALID;
- corrected runs get a new version identifier;
- canonical files must be distinguishable from historical snapshots;
- stable IDs must survive movement between tables;
- counts reported in the manuscript must come from canonical artifacts, not chat memory.

## Creation order on a new project

First resolve storage. The normal path is Google Drive. If Drive remains unavailable, continue this list in Work/local storage only after explicit fallback authorization has been recorded.

1. create the project root in the resolved canonical backend;
2. create the canonical folders;
3. create `CONTINUIDADE.md` (or temporary Doc mirror + Markdown mirror);
4. create `PROTOCOLO.md` or a native Doc mirror;
5. create the master Sheet and all tabs;
6. populate `00_Projeto` with the user's original problem and current project state;
7. record integration/tool status;
8. initialize `11_CADA_Control` with the first actionable project items;
9. initialize `13_Traceability_Log`, `14_AI_Use_Log`, `15_CADA_Dashboard`, and `RASTREABILIDADE.md`;
10. set management mode to `MATRIX_ONLY` by default;
11. if a work-management provider is connected and useful, switch to `MATRIX_PLUS_EXTERNAL`, choose one primary provider, and initialize `12_PM_Sync`;
12. run the first novelty audit;
13. persist results before expanding the search.

When the canonical backend is Google Drive, "persist" means the artifact is actually present in the Drive workspace and linked from CONTINUIDADE.md; a Work/local output alone is not sufficient. When fallback is explicitly authorized, label the workspace `WORK_FALLBACK` and record the limitation.

Do not wait for the manuscript stage to create project state. Persistence begins before the first substantive search.


### `17_DECISOES`

Material scientific decisions with stable DEC_ID values, rationale, alternatives, evidence links, impact and supersession.

### `18_VALIDACOES`

Human validation gates. Seed the seven default gates at initialization; routine work remains autonomous until a gate becomes READY.

### `19_SNAPSHOTS`

Frozen project states with manifest SHA-256, linked gate/decisions and change summary.

At project initialization, create the initial SNAP_ID when filesystem capabilities permit.


### Corpus Map outputs

Generate `MAPA_CORPUS.md` and `MAPA_CORPUS.json` only after a real retained corpus exists.

These artifacts are optional before that point and must never be populated with fictitious values.

When present, include them in relevant snapshots, transparency reports, and RO-Crate exports.


## Journal-aware artifacts

At intake, ask whether the researcher already has a target journal and request the official author guidelines plus template/layout when available.

Maintain `06_Submissao/Regras_da_Revista/JOURNAL_PROFILE.json`.

When no journal is defined, keep the profile in JOURNAL_NEUTRAL / TO_DEFINE state and continue the project.

When a journal is defined, the profile must distinguish:

- formal editorial contract;
- scientific/editorial profile.

Do not infer missing journal rules. Record sources and verification dates.

If the target changes materially, preserve the superseded profile and record a DEC_ID of type JOURNAL.

RC.5 refinement: [flexible storage](flexible-storage.md) describes explicitly authorized other connected stores, Work, user-local folders and portable checkpoint handoffs using the existing fallback contract. Do not conflate staging, local HD, and verified canonical persistence; informational help is allowed while storage is being resolved.
