---
id: "KB-LANG-DONOR-TONE"
title: "Donor-Facing Language Conventions"
source_name: "PRD GESI Review Suite — synthesised from donor reporting good practice"
source_year: ""
last_reviewed: "2026-06-25"
volatile: true
applies_to:
  dimensions: ["sex-and-gender", "age", "disability", "caste-tribe-ethnicity-race", "poverty-income-vulnerability"]
  outputs: ["donor-annex", "full-review-report", "proposal-evidence-pack", "management-brief"]
  use_cases: ["donor-reporting", "proposal-evidence-pack"]
scope: "global"
summary: "Donor-facing GESI outputs require professional, evidence-based, transparent language that acknowledges limitations while presenting findings confidently. Donor tone avoids advocacy language, personal opinion, jargon, and over-promising while remaining clear, accessible, and constructively critical. Includes D-26 claim status mapping for determining audience-appropriate disclosure. Phase 5 implementation complete."
when_to_use: "When preparing GESI outputs for external submission to donors; when reviewing report tone for appropriateness to a donor audience; when distinguishing between internal (management brief) and external (donor) register"
how_to_use: "Apply professional UK English with formal but accessible register; use evidence-grounded language with appropriate hedging; acknowledge data limitations transparently; frame findings constructively; avoid development sector jargon that donors may not recognise; match specificity of claims to evidence quality; refer to claim_status to determine what is appropriate for each audience"
cautions:
  - "Donor tone must not mask genuine findings — transparency about limitations is a professional obligation, not an option"
  - "Do not use donor-facing language as an opportunity to soften negative findings — honest reporting protects the organisation's credibility"
  - "Avoid using donor acronyms or frameworks that do not apply to the specific donor relationship"
  - "The claim_status field from the safe claim bank is the authoritative guide to what can be shared with each audience — do not exceed the status level for any finding"
do_not_use_for:
  - "Removing or minimising findings to please a donor audience"
  - "Using donor-facing register for internal documents that require more direct and critical analysis"
  - "Publishing findings with claim_status 'internal_only' or 'blocked' in external-facing documents"
related_fragments: ["KB-LANG-SAFE-CLAIMS", "KB-LANG-RECS", "KB-LANG-CAVEATS", "KB-LANG-UNSAFE-CLAIMS"]
status: "Phase 5 implementation complete"
---

# Donor-Facing Language Conventions

Donor-facing GESI reports and annexes are professional external documents that represent the implementing organisation to a funder. The language register should be formal but accessible — clear enough for a non-specialist programme officer to read, and precise enough to satisfy a specialist technical reviewer. The following conventions apply to all donor-facing GESI outputs.

## Donor Report Framing Rules

**Professional register:**
- Use UK English throughout
- Avoid contractions (use "does not", "cannot", "is not" — not "doesn't", "can't", "isn't")
- Use complete sentences, not bullet fragments
- Organise information with clear headings and structured tables
- Define technical terms the first time they appear (e.g., "the Washington Group Short Set on Functioning (WG-SS)")
- Use consistent terminology throughout the document

**Evidence-based language:**
- Ground every claim in a data source: "Data shows..." not "It is clear that..."
- Attribute all findings: "Participation data indicates..." not "Obviously..."
- Qualify claims proportionately to evidence strength (strong → definite, moderate → tentative, weak → preliminary)
- Acknowledge limitations upfront in a dedicated limitations section, not buried in footnotes
- Include caveats inline with findings, not just in an appendix

**Constructive critical framing:**
- When findings are negative (equity gaps, missing data, low representation), present them constructively: acknowledge the finding, identify likely causes (as supported by evidence), and connect to recommendations
- Avoid defensive framing: "The programme achieved..." even when results are mixed, use balanced language
- Avoid unexplained criticism: every negative finding should have an evidence-supported explanation or a recommendation attached
- Use "strengths and areas for attention" framing rather than "successes and failures"

**What to avoid:**
- Advocacy language not grounded in evidence: "shockingly low representation" (use "representation was lower than expected given the target community composition")
- Development sector jargon: "MEL", "ToC", "MEAL" (write full terms on first mention)
- Over-promising: "the programme has achieved gender equality" (evidence cannot support this claim for a single-programme intervention)
- Excessive hedging that prevents any clear finding: every claim hedged to meaninglessness
- Undocumented claims: any factual statement requires a source reference

## Management Brief Framing Rules

**Purpose:** Internal briefing for programme management — more direct and action-oriented than donor reports, but still professional.

**Register:** Professional UK English, slightly less formal than donor reports. Contractions acceptable. Sector-specific acronyms can be used with first-mention expansion.

**Tone:**
- Action-oriented: "The following actions are required" rather than "It is recommended that consideration be given to..."
- Prioritised: Organise findings and recommendations by urgency and severity
- Direct about problems: Negative findings can be stated more directly than in external documents, but still professionally
- Internal caveats: More detailed data quality concerns can be shared (including internal-only findings)

**Allowed content:** `external-safe` + `internal-only` findings. `internal-review` findings should be flagged for discussion. `blocked` findings referenced only as "data unavailable for this dimension."

## Public Communication Rules

**Purpose:** External-facing summaries, public briefs, or presentations — most restrictive audience.

**Allowed content:** Only findings with `claim_status = safe_for_external` may appear in public communications. All other findings are excluded.

**Tone:**
- Accessible language, minimal technical terminology
- Stronger emphasis on positive findings and programme achievements
- Negative findings presented as "areas under continuing attention"
- Data limitations may be summarised but not detailed
- No internal processes, methodology debates, or suppressed data references

**Strict rule:** No `internal_only`, `blocked`, or `specialist_review_required` findings appear in public-facing documents.

## Claim Status Mapping (D-26)

The `claim_status` field in `safe_claim_bank.json` determines which audience can receive each finding:

| claim_status | Donor Report | Management Brief | Public Communication | Internal Review |
|--------------|-------------|-----------------|---------------------|-----------------|
| `safe_for_external` | ✅ Yes | ✅ Yes | ✅ Yes | ✅ Yes |
| `safe_for_donor` | ✅ Yes | ✅ Yes | ⛔ No | ✅ Yes |
| `internal_only` | ⛔ No | ✅ Yes | ⛔ No | ✅ Yes |
| `blocked` | ⛔ No | ⛔ No | ⛔ No | ⛔ No (discuss verbally) |

**Rules for report writers:**
1. Before assembling any output, check each claim's `status` against the target audience
2. Do not include any claim whose `claim_status` does not permit the target audience
3. For donor reports: include `safe_for_external` and `safe_for_donor` claims only
4. For management briefs: include `external-safe`, `safe_for_donor`, and `internal_only` claims
5. For public communications: include `safe_for_external` claims only
6. `blocked` claims never appear in any written output — they are internal reference only

**Claim status derivation:**
- `safe_for_external`: Finding is `external-safe`, claim passed Layer 1 and Layer 2 checks, evidence strength is moderate or strong, no specialist review concerns
- `safe_for_donor`: Finding is `external-safe` or `internal-only`, claim passed all checks, but the content (e.g., data quality limitation, moderate gap) is appropriate for donor audiences with caveats
- `internal_only`: Finding is `internal-only` (per D-24 or D-27), or evidence strength is weak, or context is unavailable (D-19), or claim was flagged and rewritten in Layer 2
- `blocked`: Finding is `blocked`, or claim was flagged unsafe in Layer 2 and could not be made safe after 2 rewriting attempts, or evidence is absent (suppressed cell)
