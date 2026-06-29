# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [1.0.0] — 2026-06-29

Initial public release.

### Added

- Initial public packaging of the GESI Review Suite as a single-skill Claude plugin: a `marketplace.json` manifest exposing exactly one skill (`gesi-review-suite`).
- Public open-source hygiene at the repository root: `README.md`, `LICENSE`, this `CHANGELOG.md`, `.gitignore`, and `.gitattributes`.
- Continuous integration that runs the full test suite (531 tests collected; 530 passed, 1 skipped), a single-skill exposure guard, and a package-hygiene check with a planted-PII negative test.

### Notes

- The analysis payload under `skills/gesi-review-suite/` (the 14 internal stages, scripts, tests, and assets) is unchanged from the v1.0 bundle; this release adds only the public packaging, hygiene, and CI layer around it.
