# Meu Artigo — compatibility and distribution from RC.4

**RC.7.1 (unpublished candidate):** 1,228 local regression tests and 18 local acceptance scenario mappings passed. Native activation, remote migration, actual retrieval and Drive read-back require host-specific verification. No standalone Skill or other-host installer is approved.

**Current published release:** [RC.6.1](https://github.com/rebsonm/MeuArtigoSkill/releases/tag/v1.0.0-rc.6.1) (December 11, 2026 UTC). Follow the [quick Plugin Creator installation guide](INSTALLATION.md). RC.6.1 adds verified workspace continuity, contextual screening and bounded quantitative retrieval. Public package integrity and full release audit verified; real host acceptance remains pending. Zenodo record DOI: [10.5281/zenodo.25075375](https://doi.org/10.5281/zenodo.25075375); archive-source parity remains unverified.


**Only the ChatGPT plugin was published for RC.4.** There was no standalone RC.4 Skill ZIP or dedicated Claude/Gemini installation package. An experimental Gemini profile exists in source, but native Gemini installation is deferred and not supported as an RC.7.1 release target; see [Gemini](GEMINI.md). The GitHub repository remains public source code and historical Skill releases remain untouched.

| Surface | RC.7.1 plan | Evidence status |
| --- | --- | --- |
| ChatGPT | Activate the independent personal plugin where available | Candidate package verified locally; fresh native journeys NOT_VERIFIED |
| Standalone Skill import | **Not offered for RC.4 or later** | Historical RC.3 and earlier only |
| Claude / Gemini | No official RC.7.1 installer approved | NOT_SUPPORTED_AS_A_RELEASE_TARGET |

The internal `skills/meu-artigo/SKILL.md` is part of the plugin archive. It does not create a separate product or guarantee a host will execute bundled scripts.

Researcher interactions may use Portuguese, English or another requested language. Source documents are maintained mainly in English and manuscripts follow verified editorial requirements independently.

Full platform capability verification remains PENDING. See [platform-capability-preflight.md](../references/platform-capability-preflight.md). External tools, writable Drive, remote GitHub consultation, native choice UI and local Python execution depend on the host and permissions; a successful static package test is not a real-host functional test. Scientific judgments remain subject to human review and the seven gates.

**Latest published experimental release:** [GitHub RC.6.1](https://github.com/rebsonm/MeuArtigoSkill/releases/tag/v1.0.0-rc.6.1). Historical RC.4 and RC.3 releases remain available. Zenodo record DOI: [10.5281/zenodo.25075375](https://doi.org/10.5281/zenodo.25075375); archive-source parity remains unverified. The installed account plugin may still show a generic fallback icon despite the correct bundled image.

[Installation](INSTALLATION.md) · [ChatGPT](CHATGPT.md) · [RC.4 technical contract](RC4-PLUGIN-DISTRIBUTION.md).
