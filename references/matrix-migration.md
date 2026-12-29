# Legacy master matrix migration

Use the read-only `python scripts/matrix_migration.py plan PROJECT`.
The plan binds all project bytes, every literal register value, legacy
workbook digest, and row counts. Only after the researcher explicitly approves
the plan, and authorizes private WORK_FALLBACK local work, run:

`python scripts/matrix_migration.py apply PROJECT --backup NEW_PRIVATE_BACKUP --plan-sha256 DIGEST --apply`

The private backup must be new and outside the project, retained with its
plan. CSV-only and identical modern dual-register projects can round-trip
losslessly. Divergent modern workbook values, missing registers, multiple
workbooks, unknown CSVs, and stale baselines block migration. A historical
visual workbook with noncanonical sheet layout requires manual review of
ALL its values and explicit confirmation that the CSV registers are the
authoritative current records; only then pass
`--reviewed-legacy-sha256 EXACT_ORIGINAL_DIGEST`. Independent visual-workbook
values are not automatically merged; preserve the original entire workbook in
the byte-verified backup. If unresolved data exists, reconcile it before
approval. The active directory ends with one master XLSX and no register CSV
mirrors. Historical files are preserved in the private backup, not published.

The local journal restores original bytes on failure. Canonical and staged
worktree locks serialize cooperating processes, including simultaneous
ChatGPT/Gemini local sessions; a stale second session must restage.
No distributed Drive lock is claimed. Remote multi-file replacement or
migration remains blocked without actual atomic transaction capability.
Never upload a private backup or staging projection.
