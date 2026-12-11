# Meu Artigo — compatibility and distribution from RC.4

**RC.6.1 source candidate:** 37 synthetic checks passed; native UI, actual retrieval, Drive read-back and real host journeys remain unverified. No new standalone Skill or other-host installer is promised.

**Current published release:** [RC.5.1](https://github.com/rebsonm/MeuArtigoSkill/releases/tag/v1.0.0-rc.5.1) (November 24, 2026). Follow the [quick Plugin Creator installation guide](INSTALLATION.md) for a personal copy or update. RC.5.1 adds detailed AI execution identity, tool routing and flexible authorized storage. Private installation was confirmed in the maintainer's account; cross-host functional tests remain pending. Zenodo version DOI (provided by the maintainer): [10.5281/zenodo.24516640](https://doi.org/10.5281/zenodo.24516640).


**Only the ChatGPT plugin was published for RC.4.** There will be no standalone RC.4 Skill ZIP or dedicated Claude/Gemini installation package. The GitHub repository remains public source code and historical Skill releases remain untouched.

| Surface | RC.5.1 plan | Evidence status |
| --- | --- | --- |
| ChatGPT normal chat | Select the official Meu Artigo plugin | Lab plugin observed by maintainer; RC.5.1 cross-host NOT_VERIFIED |
| ChatGPT Work | Use the same official plugin when Work exposes it | Lab plugin observed by maintainer; RC.5.1 cross-host NOT_VERIFIED |
| Standalone Skill import | **Not offered for RC.4 or later** | Historical RC.3 and earlier only |
| Claude / Gemini | No official RC.5.1 installer promised | NOT_SUPPORTED_AS_A_RELEASE_TARGET |

The internal `skills/meu-artigo/SKILL.md` is part of the plugin archive. It does not create a separate product or guarantee a host will execute bundled scripts.

Researcher interactions may use Portuguese, English or another requested language. Source documents are maintained mainly in English and manuscripts follow verified editorial requirements independently.

Full platform capability verification remains PENDING. See [platform-capability-preflight.md](../references/platform-capability-preflight.md). External tools, writable Drive, remote GitHub consultation, native choice UI and local Python execution depend on the host and permissions; a successful static package test is not a real-host functional test. Scientific judgments remain subject to human review and the seven gates.

**Latest published experimental release:** [GitHub RC.5.1](https://github.com/rebsonm/MeuArtigoSkill/releases/tag/v1.0.0-rc.5.1). Historical RC.4 and RC.3 releases remain available. Zenodo DOI for RC.5.1 is pending independent confirmation. The installed account plugin may still show a generic fallback icon despite the correct bundled image.

[Installation](INSTALLATION.md) · [ChatGPT](CHATGPT.md) · [RC.4 technical contract](RC4-PLUGIN-DISTRIBUTION.md).
