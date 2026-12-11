# Contextual bibliographic screening — RC.6.1

Triggered by any request for human eligibility, calibration, or screening decisions on one or multiple bibliographic records. Scientific information necessary to decide is not operational clutter. Applies equally to MINIMAL and FULL; supersedes presentation shortcuts only. Preserve the registered question, protocol, actual eligibility criteria, evidence scope and human review requirements.

## Decision surface

For every record, place together in one visual card/section, with no unrelated content separating evidence and controls:

1. Stable Record_ID (may be compact), ordinal if used, **complete title**, author(s), year, publication type and database/source when available. DOI, stable source URL or explicit unavailable status. Never invent a locator.
2. A short substantive description (normally 2–4 sentences) of the problem, objective, method/context and findings where the source supports them. Identify the actual basis: title only, metadata, original abstract, or full text actually read. If insufficient, disclose gaps and prefer additional authorized retrieval or deferral; never synthesize an imaginary abstract. Keep source access next to the decision.
3. Explicit relevance to the research question and actual eligibility criteria: what matches, what is missing, and any exclusion criterion supported by evidence. Distinguish verified evidence from inference. For preliminary screening, do not turn missing abstract information into definitive exclusion unless the protocol warrants it.
4. A clearly labeled **AI recommendation** (Include / Borderline–deepen / Exclude / Defer, or exact project enum) and short case-specific rationale; mention the main uncertainty. Show previous proposal separately if it differs; never silently change it or label it a researcher decision. No automatic preselection. A recommendation is advisory, never an independent human review or final eligibility.
5. The actual researcher classification options and a visible editable justification field in that very panel. A researcher may disagree, defer or request additional evidence. Require actual attributable reasoning when the protocol/governance requires it (including exclusions). No generated rationale attributed to the researcher. Preserve optional rationale verbatim. No data from a different article may be bound to this control.

Show the batch progress and the research question once, with a short eligibility reminder; do not repeat the entire protocol on every card. Use one explicit Submit batch button when host supports native controls; submit only choices actually made and their exact rationales keyed by stable Record_ID. Blank records stay pending; explicit defer remains distinct from exclusion. Never submit on radio selection. No gate approvals or persistence by UI action alone. If host cannot implement genuinely functional per-record controls, use a plain-text card with complete decision context and options immediately after each description; accept one structured/free-text response for all articles. Never replace it with a name-only form or decorative controls.

## Pre-send review

Check each panel independently: can a researcher make an informed judgment without scrolling to another section, guessing an article's identity or reconstructing an earlier AI recommendation? If no, repair before display. The researcher must not need to consult a separate summary merely to associate a classification with its article. If evidence is unavailable, state exactly what is missing and offer retrieve/defer. Do not manufacture evidence to meet a format.

The optional read-only `scripts/rc61_screening_check.py` validates a proposed presentation projection, not the actual rendered host UI, source accuracy, scientific judgment or persistence. No new canonical schema is required. A host test remains mandatory to verify real control placement and behavior.
