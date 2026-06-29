# GESI Review Suite

**Structured Gender Equality and Social Inclusion (GESI) analysis for development-sector projects — packaged as an offline Claude Skill bundle.**

Owner: Eyekyam Risk Resolutions · Licence: proprietary (see [`LICENSE`](./LICENSE))

> Decision-support only. Every output is produced as a **draft for human review** — a competent practitioner must review and sign off before any figure or finding is used or published.

## What this is

The GESI Review Suite helps development-sector practitioners turn mixed project inputs — datasets, reports, PDFs, spreadsheets, presentations, and narrative evidence — into safe, rigorous, donor-ready inclusion outputs. It answers, defensibly: who was reached, who was missed, what evidence is strong enough to report, what is unsafe to report, and what programme changes are needed.

The suite exposes a single auto-discovered skill backed by a privacy-gated, multi-stage analysis pipeline (14 internal stages, loaded by relative path). The privacy guard always runs before mapping, analysis, interpretation, and output, and every critical figure is produced by deterministic Python — never estimated by the model.

It supports, among other workflows:

- Donor reporting inclusion annexes
- Equity gap reviews for programme adaptation
- Proposal evidence and impact inclusion packs
- Baseline, midline, and endline GESI reviews
- Client presentation packs

## Where the package lives

The uploadable skill bundle is under [`skills/gesi-review-suite/`](./skills/gesi-review-suite/). Start with its [`SKILL.md`](./skills/gesi-review-suite/SKILL.md) entrypoint, and see the in-skill [`README.md`](./skills/gesi-review-suite/README.md) and [`docs/`](./skills/gesi-review-suite/docs/) for full usage instructions, architecture, and the authoritative stage and test counts.

## Installation

The suite is published as a Claude plugin marketplace. Install it into Claude Code or Claude Cowork, both of which read the same [`marketplace.json`](./.claude-plugin/marketplace.json) — there is no format difference between the two surfaces.

### Claude Code (CLI)

From within Claude Code, add the marketplace and install the plugin:

```text
/plugin marketplace add ashley-eyekyam/gesi-review-suite
/plugin install gesi-review-suite@gesi-review-suite
```

If the skill does not appear immediately, run `/reload-plugins`.

### Claude Cowork

Claude Cowork adds a GitHub marketplace through the desktop interface rather than the CLI. Open **Customize → Plugins → Add from GitHub**, enter `ashley-eyekyam/gesi-review-suite`, then click **Install**. (Reported install path, not independently verified — the same `marketplace.json` serves both Claude Code and Cowork, so no format change is required.)

### Prerequisites (local script use)

Installing the plugin needs nothing beyond Claude Code or Cowork. Running the analytical Python scripts directly on your own machine additionally requires the Python dependencies:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

After installing, exactly one skill (`gesi-review-suite`) should appear. The 14 internal analysis stages are loaded by that skill and are not independently invokable — they will not show up as separate skills.

## Safety and privacy

- The privacy guard runs before mapping, analysis, interpretation, and outputs.
- All outputs are marked "Draft for human review".
- Hard stops block unsafe requests, PII leaks, and unsuppressed small cells.
- Human specialist review is required in sensitive or weak-evidence contexts.
- Private planning artefacts and runtime session data are kept out of this repository (see [`.gitignore`](./.gitignore)).

## Development

The test suite lives in [`skills/gesi-review-suite/tests/`](./skills/gesi-review-suite/tests/) — 531 tests collected (530 passed, 1 skipped). Continuous integration runs the suite, a single-skill exposure guard, and a package-hygiene check (including a planted-PII negative test) on every push and pull request.

## Contact

- Ashley — ashley@eyekyam.com
- Organisation — Eyekyam Risk Resolutions
