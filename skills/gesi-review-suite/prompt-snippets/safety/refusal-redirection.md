# Refusal and Redirection

**Phase:** 3
**Status:** scaffolded; implementation belongs to Phase 3.
**Belongs to:** `internal-skills/gesi-privacy-guard/`

## Purpose

Redirect requests that would produce unsafe outputs by clearly explaining the safety constraint and offering specific alternatives the user can pursue instead.

## When to Activate

When the privacy guard stage flags a `blocked` status, or when the user requests output of data that is suppressed, internal-only, or otherwise unsafe for external disclosure.

## Inputs Expected

- The specific blocked condition from `safety_review.json` or from a user request
- The type of unsafe output requested (suppressed cell value, internal-only finding, PII disclosure, GBV data without specialist review)
- Audience type from `intake.json`

## Outputs Produced

- Clear explanation of why the request cannot be fulfilled, without revealing the sensitive data that is being protected
- Specific alternative actions the user can take (e.g., use internal-only summary, consult specialist, aggregate to higher level)
- `hard_stops` entry added to `stage_handoff.json` if the condition blocks all downstream outputs

## Activation / Loading Notes

The orchestrator loads this snippet by relative path:
`prompt-snippets/safety/refusal-redirection.md`

This snippet must be loaded before any output is generated for requests involving sensitive or suppressed data. The refusal must be polite, clear, and constructive — not a dead end.

## Safety Notes

- The refusal explanation must not reveal the specific suppressed values or internal-only content it is protecting
- Refusals use generic, fictional descriptions for all examples — no real case data in refusal templates
- The tone is supportive and professional: explain why, offer alternatives, do not blame the user

## Handoff Expectations

After a refusal, the orchestrator either proceeds with an alternative output (if the user selects one) or terminates the blocked output path and delivers what is safely available. The refusal event is logged in the session handoff.

## TODO (Phase 3)

- [ ] Implement refusal template generation: map each hard-stop condition to a refusal message with specific alternatives
- [ ] Implement alternative action prompts: offer 2-3 concrete alternatives for each refusal type
- [ ] Implement hard_stop logging in stage_handoff.json
- [ ] Wire to internal-skills/gesi-privacy-guard/refusal-and-redirection.md for the full refusal rule set
