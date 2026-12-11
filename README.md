# Meu Artigo — AI-Assisted Scientific Research Workflow and Governance Tool

**Current version:** `1.0.0-rc.6.1` — [published experimental prerelease (plugin-only)](https://github.com/rebsonm/MeuArtigoSkill/releases/tag/v1.0.0-rc.6.1), December 11, 2026 UTC (December 10 in Brazil). Not a stable release. RC.6.1 Zenodo DOI: [10.5281/zenodo.25075375](https://doi.org/10.5281/zenodo.25075375); the [historical RC.5.1 DOI](https://doi.org/10.5281/zenodo.24516640) identifies RC.5.1 only.

**Historical experimental versions:** [RC.3](https://github.com/rebsonm/MeuArtigoSkill/releases/tag/v1.0.0-rc.3), [RC.1](https://github.com/rebsonm/MeuArtigoSkill/releases/tag/v1.0.0-rc.1) and [v0.9.0-beta.6](https://github.com/rebsonm/MeuArtigoSkill/releases/tag/v0.9.0-beta.6) remain available. RC.3's [Zenodo DOI 10.5281/zenodo.24452285](https://doi.org/10.5281/zenodo.24452285) continues to identify RC.3 only. Every 0.9.0-beta release is experimental; no stable v1.0.0 has been published.

## Quick installation (ChatGPT)

**[Download the latest published plugin ZIP (RC.6.1)](https://github.com/rebsonm/MeuArtigoSkill/releases/download/v1.0.0-rc.6.1/MeuArtigoPlugin-v1.0.0-rc.6.1.zip)**. Keep it compressed. Open ChatGPT, activate Plugin Creator, attach the ZIP, and send:

> Using Plugin Creator, create a new personal plugin directly from the attached Meu Artigo ZIP. Preserve all package contents and the declared version. Do not search the public directory or request access to the maintainer's private plugin. Return my own plugin link and the installed version only after confirming creation.

Open the returned link and verify your version. Each eligible account creates an independent private copy; no maintainer-account access or public listing is required. Verify that the installed version is 1.0.0-rc.6.1. [Full installation and update guide](docs/INSTALLATION.md).

## What is new in RC.6.1?

- Verified canonical workspace, checkpoint resumption, larger authorized work blocks and gate convergence.
- Minimal/full modes, contextual decisions and native Continue where supported, with plain-chat fallback.
- Per-record screening context, evidence, recommendation and explicit human decision/justification without preselection.
- Original-source quantitative consultation route with bounded retrieval and honest evidence status.
- 37 local synthetic tests passed; the full release audit passed (1,118 tests in the main suite, two skipped). Public package integrity verified; real host journeys remain pending.

[RC.6.1 release notes](docs/NOTAS-DA-VERSAO-1.0.0-rc.6.1.md) · [Operational contract](references/rc6-operational-contract.md) · [Screening hotfix](references/rc61-contextual-screening.md).

## Prior published RC.5.1 improvements

- Reliable A/B/C/D continuity and tool onboarding.
- Crossref-first DOI recovery, complementary verification and batch checkpoints.
- Method-aware tool routing for the same seven gates.
- Drive-first flexible authorized storage and portable continuity.
- Detailed AI-use provenance: model/version, execution date/time, environment and access surface, plugin version and identification source. Unknown values are documented, not invented.

[Candidate notes](docs/RC5-RELEASE-NOTES.md) · [AI execution identity](references/ai-execution-identity.md).

## Getting started

Beginning with the **published RC.4**, Meu Artigo is distributed as **one ChatGPT plugin**, not as a separate downloadable Skill installer. Its scientific skill instructions, methodological documentation and eligible support files live **inside the plugin**. A nested `skills/meu-artigo/SKILL.md` is an internal plugin component, **not a second product**.

- **ChatGPT normal conversation:** open/activate the installed plugin, if available in your account, and request scientific guidance.
- **ChatGPT Work:** use the same plugin inside a Work task when plugin access and Work tools are actually available.
- **Other hosts:** RC.4 standalone Skill, Claude and Gemini installers are **not** promised or distributed. The public repository remains inspectable source code.

The private **Meu Artigo Lab v0.1.0** was a feasibility experiment with an RC.2-based instructional copy and RC.3-style decision flow; it is **not** the official RC.4 build or proof that all capabilities work in each host.

**Installation:** [plugin instructions](docs/INSTALLATION.md). **Technical migration:** [RC.4 plugin-only design](docs/RC4-PLUGIN-DISTRIBUTION.md). **Platforms:** [compatibility and verification](docs/COMPATIBILIDADE-PLATAFORMAS.md).

## Scientific assistance

Meu Artigo helps researchers frame questions, compare methodological strategies, inspect authentic literature, document evidence and decisions, assess source evidence and prepare manuscripts using verified sources. It does **not** replace researcher judgment or confer scientific validation.

- Distinguish **[L]** literature actually consulted, **[I]** bounded interpretation and **[P]** the researcher's differentiated original proposition.
- Make consequential choices through **A/B/C/D**: three options with pros, cons and a contextual recommendation; D accepts an original answer. Functional controls are host-dependent, and submitting a choice does not approve a scientific gate.
- Preserve **all seven human-reviewed gates**. A generated log, tool response or completed C.A.D.A. task is not approval.
- Support qualitative, quantitative, mixed methods, reviews, design science and relevant research-method choices, without forcing every study through one bibliographic-review route.
- Use Google Drive only with genuine authorization and confirmed operations. Plugin installation does not provide credentials, write permissions or tools by itself.
- The public GitHub repository's methodology library contains **475 bibliographic prospecting cards [P] and 174 editorial cards [I]/[P]**, plus **51 separately licensed research PDFs**. The plugin must consult eligible source material on demand where verified access exists; it does not embed third-party PDF binaries or claim they were read by merely indexing them.

Documentation is written primarily in English; researcher-facing responses follow the researcher's language. Manuscript language is a separate scholarly/editorial choice.

## Current publication and verification status

**The RC.6.1 plugin-only prerelease is published and package integrity was verified.** The user-selected logo is included as a reviewed **128 × 128 PNG optimized from the original uploaded image** at `assets/rc4-logo.png`. The private ChatGPT candidate uses the original 256 × 256 PNG. Neither asset acceptance nor CI success alone confirms host behavior. A release must pass asset verification, integrity checks, supported-host use, rights checks and GitHub–Zenodo identity reconciliation.

The historical RC.4 release emitted `MeuArtigoPlugin-v1.0.0-rc.4.zip` only. Historic `MeuArtigoSkill-*.zip` files remain published for older releases, but **no new RC.4 standalone Skill ZIP** may be produced or advertised.

## Citation and rights

**Recommended citation — current release (RC.6.1):** Mendes, Rebson de Morais. (2026). *Meu Artigo — AI-Assisted Scientific Research Workflow and Governance Tool* (v1.0.0-rc.6.1) [Software]. Zenodo. [https://doi.org/10.5281/zenodo.25075375](https://doi.org/10.5281/zenodo.25075375)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25075375.svg)](https://doi.org/10.5281/zenodo.25075375)

### Historical version citations

**RC.5.1:** Mendes, Rebson de Morais. (2026). *Meu Artigo — AI-Assisted Scientific Research Workflow and Governance Tool* (v1.0.0-rc.5.1) [Software]. Zenodo. [https://doi.org/10.5281/zenodo.24516640](https://doi.org/10.5281/zenodo.24516640)

**RC.4:** Mendes, Rebson de Morais. (2026). *Meu Artigo — AI-Assisted Scientific Research Workflow and Governance Tool* (v1.0.0-rc.4) [Software]. Zenodo. [https://doi.org/10.5281/zenodo.24453186](https://doi.org/10.5281/zenodo.24453186)

**RC.3:** Mendes, Rebson de Morais. (2026). *Meu Artigo — AI-Assisted Scientific Research Workflow and Governance Tool* (v1.0.0-rc.3) [Software]. Zenodo. [https://doi.org/10.5281/zenodo.24452285](https://doi.org/10.5281/zenodo.24452285)

Cite the specific software version used in your research. See [CITATION.cff](CITATION.cff), the [current GitHub release](https://github.com/rebsonm/MeuArtigoSkill/releases/tag/v1.0.0-rc.6.1), and [GitHub–Zenodo controls](docs/GITHUB-ZENODO-VERSION-PARITY.md). The Zenodo record currently uses the label v6; its description identifies RC.6.1. Exact archive byte parity has not yet been verified.

Software is licensed under the Apache License 2.0 (Apache-2.0), subject to [LICENSE](LICENSE), [NOTICE](NOTICE) and [SECURITY.md](SECURITY.md). Academic PDFs and other third-party source texts retain their original licenses. For rights-holder corrections contact rebsonm@gmail.com.

**Additional guides:** [Start here](docs/COMECE-AQUI.md) · [ChatGPT](docs/CHATGPT.md) · [Research routes](docs/ROTAS-METODOLOGICAS.md) · [Release guide](docs/GUIA-DE-RELEASES.md) · [Open validation issues](docs/VALIDACOES-PENDENTES.md).
