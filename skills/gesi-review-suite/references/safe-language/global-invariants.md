---
id: "KB-LANG-INVARIANTS"
title: "Global Invariants — Universal GESI Rules"
source_name: "GESI Review Suite — synthesised from the entrypoint, privacy guard, field mapper, report builder, deck builder, and quality reviewer Safety Requirements sections"
source_year: ""
last_reviewed: "2026-07-01"
volatile: false
applies_to:
  dimensions: ["all"]
  outputs: ["all"]
  use_cases: ["all"]
scope: "global"
summary: "The five universal GESI rules — draft marking, UK English, no sensitive-attribute inference, non-stigmatising language, and suppression before output — stated once so every stage's Safety Requirements section can cite a specific rule by number instead of restating it."
when_to_use: "Whenever a stage's Safety Requirements section would otherwise restate one of the five universal rules; cite the relevant numbered rule here and keep only the stage-specific detail locally."
how_to_use: "Cite this file by relative path and rule number (for example, 'per global-invariants.md rule 1') from a stage's Safety Requirements section, then retain a one-line, stage-specific reminder alongside the citation. Do not copy the full rule text into the citing section."
cautions:
  - "This file states exactly five rules. It is not a place to add stage-specific safety detail — consent, hard stops, evidence caps, audience visibility, output verdicts, and specialist-review triggers stay in their owning stage files."
  - "This file is a citation/text pointer only. It is deliberately not routed through scripts/asset_loader.py STAGE_ASSETS — stages reach it by direct relative-path reference, not automatic loading."
do_not_use_for:
  - "Stage-specific safety rules that are not one of the five universals listed below."
  - "Automatic loading via the stage asset pipeline — this fragment is discoverable in the catalogue but is not a routed asset."
related_fragments: ["KB-LANG-NO-STIGMA", "KB-LANG-SAFE-CLAIMS", "KB-LANG-UNSAFE-CLAIMS", "KB-LANG-CAVEATS"]
status: "Phase 15 implementation complete"
---

# Global Invariants — Universal GESI Rules

These five rules are universal: they apply to every GESI stage and every output this suite produces. They are stated once here so that each stage's Safety Requirements section can cite a specific rule by number instead of restating it in full.

### 1. Draft Marking

Every output produced by this suite — reports, decks, dashboards, annexes, safe tables, and user-facing safety notes — MUST carry the literal marking "Draft for human review" before it is considered complete. This marking MUST NOT be omitted, hidden, or treated as satisfied by any other disclaimer, and it applies regardless of QA pass status.

### 2. UK English

All user-facing prose — intake questions, findings, recommendations, safety notes, refusal and redirection messages, and rendered outputs — MUST use UK English spelling and conventions throughout. This applies uniformly across every stage and every output format.

### 3. No Sensitive-Attribute Inference

No stage MUST infer or derive sensitive attributes — disability, ethnicity, religion, caste, tribe, GBV status, health status, or similar — from indirect signals such as names, photos, appearance, addresses, or location clues. Sensitive attributes MUST be sourced only from data the respondent or record explicitly provides.

### 4. Non-Stigmatising Language

All narrative text — findings, claims, recommendations, and safety notes — MUST use people-first, dignity-affirming, non-stigmatising language. Deficit framing, victimising language, and terms that define people by their marginalisation rather than their agency MUST NOT appear in any output.

### 5. Suppression Before Output

The privacy guard's pre-output pass MUST run and clear every output before it is written, rendered, or shared externally. Any group or cell falling below the suppression threshold MUST be suppressed, and complementary suppression risk MUST be checked, before that output leaves the controlled workspace.
