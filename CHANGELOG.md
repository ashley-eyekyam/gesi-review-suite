# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [1.0.2] — 2026-07-02

Workflow-enforcement hardening for Cowork and other chat-first runtimes. The suite's mandatory setup and safety steps — creating the session workspace, confirming what was understood from your request, and running the privacy scan before any analysis begins — were previously worded as descriptive notes rather than enforced instructions. A real alpha test surfaced the failure mode: given a rich, detailed brief up front, the model could treat those steps as already satisfied and move straight to analysis. This release closes that gap by rewriting every mandatory step as a front-loaded, non-skippable instruction that must actually be carried out and evidenced, not merely described. No analytical behaviour, script, schema, or test changed — the 14-stage pipeline, scripts, schemas, and the frozen 531-test suite (530 passed, 1 skipped) are all unchanged.

### Fixed

- The entrypoint now opens with a non-skippable setup preamble that explicitly names and overrides the "a detailed brief means setup can be skipped" shortcut, and checks for an existing workspace before assuming a fresh session — a rich upfront prompt can no longer cause the workspace, the intake confirmation, or the privacy scan to be bypassed.
- Every mandatory step that runs a script or loads a file now emits a one-line compliance receipt quoting a value obtainable only by actually performing the step — a session identifier, a workspace path, an artefact count, or a value read back from disk — in place of bare adjective claims such as "done" or "passed" that could be stated without the work being done.
- The privacy stage now states plainly that an in-conversation or narrative privacy check does not satisfy the pre-analysis safety gate: only the privacy guard's on-disk safety artefacts do, evidenced by their file paths and a review status read back from disk. An unsafe run can no longer be presented as compliant.
- The workflow-checkpoints reference is now framed honestly as a checklist the model itself must act on rather than a set of platform hooks that fire automatically, and its worked example is now a literal, runnable command — removing a false expectation that the runtime would enforce these steps on the model's behalf.

### Added

- A Cowork-compatibility note recording that Cowork shares the same execution model as Claude Code, with a subordinate fallback that uses the file-writing tool should a command ever be unavailable, so the mandatory steps still complete on chat-first runtimes.
- An in-chat review step that presents each generated deliverable for your confirmation before it is written to disk.
- A one-line progress note at each major stage boundary, so it is always clear which stage is running and what follows.

## [1.0.1] — 2026-07-01

Skill doctrine refinement: aligned public descriptions, deduplicated repeated safety rules to a single source of truth, tightened internal invocation hygiene, and consolidated the version home. This release resolves non-breaking findings from a `writing-great-skills`-lens audit of the v1.0/v1.1 bundle (spanning Phases 13–15 of the v1.2 milestone). No analytical behaviour, script, schema, or test changed — the analysis payload and the frozen 531-test suite (530 passed, 1 skipped) are unchanged, and the 14-stage pipeline is unchanged.

### Added

- `references/safe-language/global-invariants.md`, stating the five universal GESI rules exactly once (draft marking, UK English, no sensitive-attribute inference, non-stigmatising language, suppression before output). The six Safety/Human-Review sections that previously restated these rules now cite this file by relative path with a one-line stage-specific reminder.

### Changed

- Pruned and aligned the public description strings across the entrypoint `SKILL.md` and `marketplace.json` (top-level and plugin), collapsing entrypoint synonym soup while keeping the two manifest descriptions as short taglines.
- Demoted and deduplicated the duplicated Safety-section rule prose in six internal stage skills (entrypoint, privacy guard, field mapper, report builder, deck builder, quality reviewer) to single-source-of-truth pointers at `global-invariants.md`, retaining every stage-specific hard-stop, suppression, and specialist-review requirement verbatim.
- Stripped development-phase sediment and tightened invocation hygiene across the internal stage skills and the entrypoint (loading-notes phrasing standardised, dev-phase residue removed).
- Made `marketplace.json`'s plugin `version` the single canonical version home, bumped to `1.0.1`, and removed the now-redundant `SKILL.md metadata.version` and `manifest.yaml version` fields. This is a conscious reversal of v1.1's MAN-01 decision to omit the `marketplace.json` version field — the manifest version is functional (read by the plugin marketplace), whereas the `SKILL.md`/`manifest.yaml` fields were purely cosmetic and nothing in the codebase reads them. This closes the v1.1 audit's WARN-01 finding (fragmented version provenance).

## [1.0.0] — 2026-06-29

Initial public release.

### Added

- Initial public packaging of the GESI Review Suite as a single-skill Claude plugin: a `marketplace.json` manifest exposing exactly one skill (`gesi-review-suite`).
- Public open-source hygiene at the repository root: `README.md`, `LICENSE`, this `CHANGELOG.md`, `.gitignore`, and `.gitattributes`.
- Continuous integration that runs the full test suite (531 tests collected; 530 passed, 1 skipped), a single-skill exposure guard, and a package-hygiene check with a planted-PII negative test.

### Notes

- The analysis payload under `skills/gesi-review-suite/` (the 14 internal stages, scripts, tests, and assets) is unchanged from the v1.0 bundle; this release adds only the public packaging, hygiene, and CI layer around it.
