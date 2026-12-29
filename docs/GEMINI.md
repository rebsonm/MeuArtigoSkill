# Using Meu Artigo with Gemini — hybrid candidate

The current published RC.6.1 remains ChatGPT-only. The hybrid candidate adds a
separate Gemini Skill ZIP generated from the same source revision and scientific
protocol as the ChatGPT plugin. It is not a separate scientific fork or an
approved release.

## Candidate installation

Build both profiles from the same checkout:
`python scripts/build_plugin_bundle.py` and `python scripts/build_gemini_bundle.py`.
Verify the Gemini ZIP and compare it against the ChatGPT ZIP using
`python scripts/build_gemini_bundle.py --verify <gemini-zip> --compare-plugin <plugin-zip>`.
Use the ZIP with root SKILL.md in Gemini's eligible Skills interface, not the
ChatGPT plugin archive or a raw GitHub source download. See
[Google's instructions](https://support.google.com/gemini/answer/17094296).
No live host acceptance is claimed. For local Gemini CLI use the authorized
source checkout and actual execution capabilities; the web ZIP excludes
network-dependent Python by direct and transitive import analysis.

## Shared project and protocol

Start or resume the exact same canonical project with verified Drive folder ID,
CONTINUIDADE.md, PROTOCOLO.md and the one authoritative 21-tab XLSX. Never create a
Google Sheets shadow, a second root or active CSV mirrors as a host workaround.
Read [hybrid host contract](../references/hybrid-host-contract.md) and
[platform preflight](../references/platform-capability-preflight.md).
The same decisions, evidence, seven gates and C.A.D.A. apply across hosts.
If a capability is absent, report the actual blocker, stage only with
authorization, and never claim scientific or persistence verification.
