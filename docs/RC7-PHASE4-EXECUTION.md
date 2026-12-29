# RC.7 phase 4 — integrated acceptance and release gate

The approved plan has phases 0–4. Phase 4 is the final planned phase, not an additional development phase. The researcher accepted phase 3 and requested execution of this final phase. The stacked development PRs remain drafts; publication is conditional on the acceptance evidence below. The existing RC.6.1 public tag and the live plugin are not changed by this work.

## Matched local comparison

`benchmarks/rc7/evaluate_release_candidate.py` evaluates 15 identical fabricated projections against the public RC.6.1 tag (`ca62bb3a`) and the integrated candidate. Six of 15 expected outcomes matched in the baseline; 15 of 15 matched in the candidate, with no newly failing previously passing case. Fixtures are purposive regression cases, including valid controls; these proportions are not representative performance or scientific accuracy estimates. Nine identified failure cases are recorded by ID in `release_candidate_results.json`. Both versions also completed their existing eight fictional journeys and eleven integrated disposable cases. These existing suites do not distinguish the versions on their original assertions. No host tokens, subjective usability or real research throughput were measured.

## Packaging defect found and corrected

The earlier plugin ZIP verified its outer manifest but omitted the nested `BUNDLE_MANIFEST.json` consumed by `verify_installed_bundle.py`. Extracting the actual candidate ZIP and exercising the runtime verifier reproduced `BUNDLE_MANIFEST_NOT_INSTALLED`. This is a direct inconsistency between distribution and the mandatory activation check, not evidence that the host itself modified the files. The builder now emits a nested manifest bound to the same source commit, all nested file digests, and the outer archive manifest. The external build receipt includes the nested manifest pin. Historical outer schema-1 archives retain their original archive-only verification. A package test checks the nested pin, unpinned activation remains unknown, and a deliberate entrypoint mutation is rejected. An extracted package is not an installed host runtime.

## Actual connector exercise (isolated disposable data)

An authorized Google Drive connector read the actual My Drive root metadata, created a uniquely named synthetic test folder directly under that root, and confirmed its parent using an independent metadata request. A 51-byte text fixture was uploaded into that folder. A new metadata request confirmed its exact parent, size, SHA-256 `f3dcb64b06a6a1be1cf7570c7c340ce509fd82f482a264c54944140f9305263d` and MD5 `cc1d62d9ed279bede4aef2034cc2abdc`, equal to the local bytes. The text fixture was moved to Trash successfully. The connector refused folder trash (individual files only); the empty test folder remains for manual cleanup. No real research folder, record or sharing setting was accessed or changed. This is a real connector-level write/readback, not execution through the newly installed candidate, and not canonical Drive hierarchy acceptance. Private provider IDs are omitted from this public record.

## Final acceptance decision

| Requirement | Evidence | State |
|---|---|---|
| Local regression and matched comparison | Existing tests and new runtime tests; matched cases | Automated evidence only |
| Public methodology library | Existing reconciliation of 649 dispositions; phase 2/3 evidence | Automated coverage, not independent scientific validation |
| Plugin package identity | Outer and nested digests, extracted-runtime verification | Local package evidence only |
| Actual connector upload and parent/content checksum readback | Isolated disposable fixture | PASS, connector only |
| Actual candidate activation in ChatGPT | Readback of installed runtime with separately pinned candidate commit and nested manifest SHA-256 | NOT_RUN |
| Real host journeys T01–T18 | `benchmarks/rc61/RC6-TESTES_ACEITE.csv` | NOT_RUN (all 18) |
| Matched live friction and quality | `benchmarks/rc61/RC6-MATRIZ_FRICCOES.csv`; identical tasks, separate dimension counts, review of quality | NOT_RUN |
| Independent scientific review | Reviewer not involved in implementation, original-source checks and evidence on methodological fit, limitations and counterevidence | NOT_RUN |
| Publication of corrected RC.7 | All preceding required acceptance conditions and a separately identified release candidate | BLOCKED |

No automatic merge, version bump, GitHub release, Zenodo deposit, or live plugin update. No new phase is introduced. To complete the same phase, install a uniquely identified private candidate in a test-only host context, obtain runtime readback and complete the existing T01–T18 matrix against disposable projects. Review method output independently before asserting scientific quality; use the existing friction matrix without creating an aggregate score. Do not open, edit or expose actual researcher files for a public test. Follow the existing release metadata and publication controls only after the acceptance criteria are met. The source still uses the existing RC.6.1 version until release preparation is authorized by verified acceptance; do not distribute an identically labeled development ZIP as the official release.
