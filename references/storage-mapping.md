<a id="canonical-storage-and-workbook-mapping"></a>
# Canonical storage and workbook mapping

<a id="authority-and-synchronization"></a>
## Authority and synchronization

Resolve Google Drive first. The normal canonical backend is the Drive project workspace. Do not choose filesystem/Work storage merely because it is immediately available.

If Drive is not connected, request the connection and re-check it. If it is still unavailable, filesystem/Work may become canonical only after the user explicitly confirms that they want to continue without Drive. Record the authorization in PROJECT_CONFIG.json and CONTINUIDADE.md. Silence is not authorization.

## Single XLSX authority (RC.7 candidate)

New projects use `matrix_storage=XLSX_MASTER_V1` in PROJECT_CONFIG.json. The sole active table authority is `MATRIZ_MESTRA_<project>.xlsx` under `00_Gestao_e_Continuidade`. It has 21 tabs: the 20 exact operational register stems from `scripts/init_project.py TABLES`, plus `20_MAPA_CORPUS` as a non-authoritative derived view. The dashboard is `15_CADA_Dashboard` and all headers match the full machine schema (including journal dialogue and normative corpus). Data is text-preserved, including identifiers, leading zeros, long passages within Excel's supported limit and literal strings beginning with `=`. Formula/error or unreviewed non-text values in register tabs block projection rather than silently losing information. External datasets, bibliographic exports, historical snapshots and research-specific auxiliary documents remain separate legitimate artifacts; only the 20 active register CSVs are prohibited in the canonical management folder.

Default `scripts/init_project.py` prepares a disposable seed in a private temporary directory, validates workbook round-trip and publishes only the XLSX plus the normal non-tabular project artifacts. If the XLSX dependency (`openpyxl`) is unavailable, report a blocker and do not publish a CSV substitute. `--legacy-csv-staging` is reserved for compatibility fixtures and private processing, never a new canonical project.

## Existing operational scripts without duplicate authority

For the same authorized, fully retrieved local project, run:

```text
python scripts/matrix_workspace.py verify PROJECT
python scripts/matrix_workspace.py prepare PROJECT PRIVATE_STAGE
python scripts/next_step_router.py PRIVATE_STAGE/project
# Run the relevant existing helpers on PRIVATE_STAGE/project, with real authorization and review.
python scripts/matrix_workspace.py commit PROJECT PRIVATE_STAGE --apply
```

`PRIVATE_STAGE` must be a new directory outside the canonical workspace. It is a disposable local working copy; NEVER upload it or expose it as the canonical root. The original workbook and complete project file hashes are recorded in a private baseline. Reuse one stage for an authorized block, not one per tool call. Do not commit a read-only block; discard the temporary stage after validation. Read-only navigation, dashboard, graph and validation entrypoints can also materialize a disposable projection automatically. Commit checks exact baseline and unchanged identity, reconstructs the 20 register tabs from exact headers, verifies the round-trip, and applies changed local workbook and related artifact files with a recoverable journal. A stale baseline, duplicate active files, interrupted journal, malformed tab, pending script transaction or out-of-scope deletion blocks commit. If interrupted, use `matrix_workspace.py recover PROJECT --apply` only after reviewing the recorded journal; an inconsistent/missing journal requires manual reconciliation. Do not upload before verified local commit. The helper is not a distributed lock, cloud write API, scientific validator or approval mechanism. Filesystem writes outside cooperating scripts are not protected by the local lock.

When Drive is canonical, the local project is a working copy, not proof of persistence. Before updating an existing remote XLSX, obtain fresh exact file ID, parent, bytes/hash and revision; use an atomic conditional update on that exact revision, and independently fetch and compare the result. **If the connector cannot conditionally replace the XLSX, stop the remote write and report the limitation; never create another master workbook or upload CSVs to work around it.** Existing Markdown, JSON and distinct research artifacts retain their canonical roles. No change to science/gates is inferred from file synchronization.

## Legacy projects and migration

Older projects may contain an XLSX with translated/display headers and up to 20 separate CSV registers; the old template has 21 visual tabs, with missing direct journal/normative tabs and several derived views. Do not assume row position, matching names, equal row counts or latest timestamps establish authority. Compare stable IDs, exact field values, additional columns, formulas and unmapped cells; preserve both originals and hash baselines. Obtain explicit human reconciliation for conflicting or unmapped data and a specific migration approval before replacing existing files. No automatic legacy migration or deletion is implemented by this adapter. Produce a single reviewed XLSX with full schema, independently verify the exact remote revision and readback, then archive legacy CSVs only after explicit authorization. Historical snapshots remain intact. This is a one-time reconciliation, not a recurring dual-write workflow.

JOURNAL_PROFILE.json lives under 06_Submissao/Regras_da_Revista. ANONYMIZATION_PROFILE.json remains confidential in management storage. Project configuration is not inferred from decorative spreadsheet labels.

<a id="stage-boundary-procedure"></a>
## Stage-boundary procedure1. Record the storage policy/state, canonical backend, explicit fallback authorization when applicable, file/sheet links and baseline version or hash.
2. Read current state; update canonical rows by stable ID.
3. Refresh mapped views and verify row counts, IDs and critical fields.
4. Preserve unmapped fields and auxiliary tables; record last synchronized version in CONTINUIDADE.md.
5. On divergent edits, preserve both versions, stop synchronization of affected rows and record the conflict. Scientific conflicts need human judgment; never choose a winner solely by timestamp.
6. After reconciliation, record the material decision and new baseline. External task managers remain mirrors.

RC.5 refinement: [flexible storage](flexible-storage.md) describes explicitly authorized other connected stores, Work, user-local folders and portable checkpoint handoffs using the existing fallback contract. Do not conflate staging, local HD, and verified canonical persistence; informational help is allowed while storage is being resolved.
