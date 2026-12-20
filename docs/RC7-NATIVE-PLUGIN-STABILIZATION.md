# RC.7 native-plugin stabilization — first isolated patch

Status: DEVELOPMENT BRANCH ONLY. Not a published plugin release.

## Scope and invariants

- Meu Artigo remains a native ChatGPT plugin. No self-hosted MCP server, paid model API, or standalone interface is required.
- The canonical Google Drive hierarchy is `My Drive/MeuArtigo/<project>`. The `MeuArtigo` container must have the actual My Drive root as parent. Each canonical project must have the verified container ID as its direct parent.
- Folder names alone are insufficient. Obtain fresh ID and parent metadata from the authorized Drive connector; verify after writes. Duplicate containers or project folders block new creation pending reconciliation.
- Never relocate an existing project automatically. No changes to research decisions, scientific gates, or corpus without authorization and source verification.

## Prototype introduced

`scripts/drive_hierarchy_policy.py`: a read-only, standard-library validator for a projection of independently obtained Drive metadata.

`tests/test_drive_hierarchy_policy.py`: regression checks for mislocated HOLOS project, misplaced container, duplicate names/IDs, missing provider readback, and immutable validation.

The validator does NOT query Drive and MUST NOT be cited as evidence of actual remote parentage. Integrating it into real plugin execution still requires connector invocation and a host-tested readback.

## Required next engineering gates

1. Reconcile private installed RC.6.1 versus public GitHub RC.6.1 before changing the live plugin.
2. Inspect Python call paths and eliminate redundant model-facing transcripts.
3. Build a compact status projection derived from verified canonical state, preserving raw audit artifacts.
4. Strengthen pending-decision validation, especially mandatory A/B/C/D contextual options.
5. Test complete HOLOS and Scrumban journeys in the ChatGPT host; unit tests alone are insufficient.
6. Benchmark input/output character or token estimates and tool-call counts in matched journeys, reporting unavailable platform token telemetry as unknown.
