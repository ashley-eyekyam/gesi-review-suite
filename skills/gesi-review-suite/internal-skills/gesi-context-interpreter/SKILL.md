---
name: gesi-context-interpreter
description: Converts safe analysis artefacts into source-linked findings and caveated programme narratives.
phase: "5"
disable-model-invocation: true
user-invocable: false
---

# GESI Context Interpreter — Internal Stage Skill

Internal stage skill — loaded by the orchestrator via relative path; not a top-level skill.

## Purpose

Converts safe analysis artifacts into source-linked findings, caveated narratives, safer claim alternatives, and a verified safe claim bank. This stage is the boundary between deterministic analysis scripts and model-generated narrative — the model receives structured finding shells and adds programme-contextualised narrative text, confidence assessments, audience tags, and context caveats, while never changing script-populated data fields.

## Stage

Interpretation — runs after equity analysis and intersection review (Phase 4), before action planning and output generation (Phase 6). Called by `interpretation_hook.py` which orchestrates finding shell generation, claim checking, and recommendation building.

## Inputs Expected

- `findings.json` — structured finding shells from `finding_builder.py` (deterministic fields: `finding_id`, `source_id`, `dimension`, `indicator`, `finding_type`, `severity`, `evidence_strength`, `skeleton_narrative`, `caveats[]`, `visibility`, `blocked_by[]`, `aggregates_to`, `aggregated_from`)
- `handoffs/analysis.json` — Phase 4 analysis handoff providing `equity_analysis.json`, `disagg_review.json`, `intersection_review.json`, and calculation logs
- `intake.json` — programme context, sector, geography, audience, and output format requests
- `restricted_fields.json` — Phase 3 output status per field (D-27 visibility capping reference, read-only)
- Reference fragments from `references/safe-language/` for safe claim patterns, unsafe claim detection, stigma avoidance, caveat templates, donor tone guidance
- `scripts/narrative_claim_checker.py` — post-hoc Layer 2 scan results (unsafe flag list, safer alternatives)

## Outputs Produced

- `stage-outputs/findings.json` — full findings with model-populated `narrative_text`, `confidence`, `audience_tags`, and context-specific caveats
- `stage-outputs/safe_claim_bank.json` — verified safe claims with `claim_status` (`safe_for_external`/`safe_for_donor`/`internal_only`/`blocked`), `source_finding_id`, and optional `suggested_rewording`
- `stage-outputs/claim_check_report.json` — Layer 2 post-hoc scan results with flag details and safer alternatives
- `handoffs/interpretation.json` — stage handoff updated with interpretation results, key findings, and `next_stage_context` for Phase 6 output generation

## Safety Requirements

- **D-12 Two-layer defence:** Model self-checks output during drafting (Layer 1) using safe-language rules inline. `interpretation_hook.py` runs `narrative_claim_checker.py` as post-hoc scan (Layer 2) on all findings. Both layers must pass before claims enter the safe claim bank.
- **Script-populated fields are never changed:** The model adds `narrative_text`, `confidence`, `audience_tags`, and context caveats only. It must never modify `finding_id`, `source_ids`, `dimension`, `indicator`, `finding_type`, `severity`, `evidence_strength`, `skeleton_narrative`, `visibility`, `blocked_by`, `aggregates_to`, or `aggregated_from`.
- **Data caveats are never removable (D-10):** Script-attached data caveats (small sample, high missingness, self-reported data, suppressed cell) are non-removable. The model may add context caveats but never remove data caveats.
- **Confidence cannot exceed evidence_strength cap (D-08):** Model assigns confidence (`high`/`medium`/`low`) but script enforces ceiling: `weak` → max `low`, `moderate` → max `medium`, `strong` → max `high`.
- **No causal language:** Skeleton narratives are factual with no causal interpretation. The model must not add unsupported causation in narrative text.
- **Visibility is deterministic:** The model must not change `visibility` — this is set by script per D-24 (most restrictive child) and D-27 (Phase 3 field-status cap). If a finding is `blocked`, the model must not generate narrative text for it.

## Loading Notes

Loaded by the orchestrator at runtime using:

```
internal-skills/gesi-context-interpreter/SKILL.md
```

The model generates interpretation text using `interpretation-rules.md` and `safe-language-rules.md` as guardrails and the safe-language reference fragments for claim patterns. The `scripts/finding_builder.py` and `scripts/narrative_claim_checker.py` handle deterministic processing.

## Interpretation Workflow

When the model receives the interpretation task from `interpretation_hook.py`:

1. **Read finding shells:** Review each finding's `finding_id`, `dimension`, `indicator`, `finding_type`, `severity`, `evidence_strength`, and `skeleton_narrative`. Understand the data before drafting.
2. **Check for context gaps (D-16):** Identify findings with ambiguous patterns — moderate gaps with multiple possible explanations, intersectional patterns without clear cause, borderline completeness scores. Formulate 2–5 gap-specific context questions:
   - "Why" questions for moderate gaps: "Attendance was lower for women in X district. Are there known barriers?"
   - "Verify" questions for surprising patterns
   - "Missing data" questions
   - "Timing" questions
   Each anchored to a specific `finding_id`. Max 5 per session.
3. **Draft narrative_text per finding:** Using the skeleton narrative facts, add programme-contextualised narrative that explains what the data shows. Follow the permitted language constructs (descriptive, comparative, conditional, tentative). Never change the numbers.
4. **Assign confidence:** Based on `evidence_strength` and your assessment of programme context, data collection approach, and alternative explanations. Must adhere to the evidence_strength cap (D-08).
5. **Assign audience_tags:** Tag each finding as appropriate for `donor`, `management`, `public`, or `internal` audiences. Only `external-safe` findings may carry `public` tags.
6. **Add context caveats (additive only):** Include seasonal factors, conflict context, cultural considerations if relevant. Do not remove any data caveats.
7. **Self-check (Layer 1):** Before writing, scan your output against `safe-language-rules.md` and `references/safe-language/unsafe-claims.md` to catch unsupported causation, stigmatising language, over-generalisation, and false precision.
8. **Generate safe claim bank entries:** For each finding, produce a claim entry with `claim_status` reflecting visibility and evidence quality.

## Safe Claim Generation Rules

- Every finding gets a claim attempt — even if the result is "blocked — insufficient evidence"
- Claims must be directly traceable to a `source_finding_id`
- Claim language must match the evidence strength: strong → definite, moderate → tentative, weak → preliminary
- Mark `claim_status` per D-26: `safe_for_external`, `safe_for_donor`, `internal_only`, `blocked`
- Borderline claims get `suggested_rewording` with safer alternative text
- Claims flagged as unsafe in Layer 2 scan must be rewritten (2-attempt limit per D-13)

## Unsafe Claim Detection (Layer 1)

Self-check every claim before finalising. Use `references/safe-language/unsafe-claims.md` as reference. Key patterns to catch:

- **Unsupported causation:** Phrases like "caused by", "because of", "resulted in", "led to" without direct evidence
- **Stigmatising language:** "the disabled", "the poor", "victim", "sufferer" — use people-first language
- **Over-generalisation:** "fully inclusive", "no one left behind", "women were empowered", "the project eliminated barriers"
- **Removes agency:** "were given", "were provided", "received support" — phrases that imply passive receipt rather than active participation
- **Blames community:** "community failed", "cultural barriers", "local customs hindered"
- **False precision:** More than 2 decimal places in percentages

## Caveat Generation

**Data caveats (script-generated, never removable):**
- Small sample size (n < 30): "small sample size (n=X)"
- High missingness (completeness < 80%): "high missingness (X%)"
- Self-reported data: "self-reported data"
- Suppressed cell: "not enough data — cell suppressed"

**Context caveats (model-generated, additive only):**
- Seasonal factors: "data collected during [season] — patterns may differ at other times"
- Conflict context: "findings may reflect disruption due to conflict in [area]"
- Cultural factors: "interpretation should consider local cultural norms regarding [dimension]"
- Data collection timing: "data was collected [time period] — current conditions may differ"

## Programme Context Questions (D-16 through D-19)

When to ask:
- **Moderate gaps** with multiple possible explanations
- **Surprising patterns** that differ from expected norms
- **Missing context** that affects interpretation (sector, geography, programme type)
- **Timing questions** about when data was collected relative to programme activities

Question rules:
- Max 5 per session
- Each anchored to a specific `finding_id`
- If user declines to answer, set `context_unavailable = True` for affected findings
- With `context_unavailable=True`: draft narrative with explicit caveats; cap confidence at `low`
- Questions and answers recorded in the interpretation handoff

## Handoff Contract

When interpretation completes, `handoffs/interpretation.json` must contain:

- `handoff_metadata.stage`: `"interpretation"`
- `handoff_metadata.session_id`: session identifier from intake
- `findings`: list of full structured findings with model-populated `narrative_text`, `confidence`, `audience_tags`
- `safe_claims`: list of verified claims from `safe_claim_bank.json` with `claim_status`
- `caveats`: aggregated list of all caveats (data + context)
- `next_stage_context` with paths to Phase 5 outputs for Phase 6 renderers:
  - `findings_path`, `safe_claim_bank_path`, `recommendations_path`, `action_matrix_path`, `claim_check_report_path`
- `human_questions`: D-16 context questions and user's answers (if any)

The model contributes `narrative_text`, `confidence`, `audience_tags`, context caveats, claim refinements, and context question answers.
