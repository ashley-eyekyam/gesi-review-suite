#!/usr/bin/env python3
"""
check_single_skill.py — Fail-closed single-skill exposure guard.

Asserts that the GESI Review Suite child package exposes exactly one skill. The
SKILL.md topology under skills/gesi-review-suite/ must be exactly 1 top-level +
14 internal = 15 SKILL.md, with every internal SKILL.md at least
MIN_INTERNAL_PATH_PARTS path components deep. Any other count would expose more
or fewer skills than the single intended `gesi-review-suite` skill, so the guard
fails closed (non-zero exit) on any mismatch.

The search root is resolved from __file__ (this script lives at .github/scripts/),
NOT from the current working directory. In the Phase 10 layout the child package
root is not the git repo root, so a cwd-relative search would count the wrong
tree. This mirrors the fail-closed exit-code contract of the byte-frozen
scripts/zip_package_check.py without importing or modifying it.

Exit codes:
  0 = topology correct (exactly 1 + 14 = 15 SKILL.md, internal depth satisfied)
  1 = any mismatch / missing file (fail closed)

Usage:
  python .github/scripts/check_single_skill.py
  (no arguments — the package root is resolved from __file__, independent of cwd)
"""

import json
import sys
from pathlib import Path

# Child package root, cwd-independent: .github/scripts/ -> up two -> child root.
ROOT = Path(__file__).resolve().parents[2]
SKILL_DIR = ROOT / "skills" / "gesi-review-suite"
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"

# Expected SKILL.md topology (verified against the frozen payload).
EXPECTED_TOTAL_SKILLS = 15
EXPECTED_INTERNAL_SKILLS = 14
# internal-skills/<stage>/SKILL.md relative to ROOT is 5 parts; >= 4 is the floor.
MIN_INTERNAL_PATH_PARTS = 4

PASS_EXIT = 0
FAIL_EXIT = 1


def find_skill_files() -> list[Path]:
    """Every SKILL.md under the skill dir, sorted for deterministic output."""
    return sorted(SKILL_DIR.rglob("SKILL.md"))


def check_topology() -> list[str]:
    """Return human-readable failure messages (an empty list means pass)."""
    failures: list[str] = []

    top_level = SKILL_DIR / "SKILL.md"
    if not top_level.exists():
        failures.append("missing top-level SKILL.md at skills/gesi-review-suite/SKILL.md")

    all_md = find_skill_files()
    internal = [p for p in all_md if "internal-skills" in p.parts]

    if len(all_md) != EXPECTED_TOTAL_SKILLS:
        failures.append(f"expected {EXPECTED_TOTAL_SKILLS} SKILL.md, found {len(all_md)}")
    if len(internal) != EXPECTED_INTERNAL_SKILLS:
        failures.append(
            f"expected {EXPECTED_INTERNAL_SKILLS} internal SKILL.md, found {len(internal)}"
        )

    shallow = [
        p for p in internal
        if len(p.relative_to(ROOT).parts) < MIN_INTERNAL_PATH_PARTS
    ]
    if shallow:
        failures.append(
            f"{len(shallow)} internal SKILL.md shallower than the depth floor "
            f"({MIN_INTERNAL_PATH_PARTS} parts): "
            + ", ".join(str(p.relative_to(ROOT)) for p in shallow)
        )

    return failures


def check_marketplace_skills_path() -> list[str]:
    """Optional D-04 sanity check: marketplace.json skills[0] resolves on disk."""
    failures: list[str] = []
    if not MARKETPLACE.exists():
        failures.append("missing marketplace.json at .claude-plugin/marketplace.json")
        return failures
    try:
        data = json.loads(MARKETPLACE.read_text(encoding="utf-8"))
        first = data["plugins"][0]["skills"][0]
    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
        failures.append(f"marketplace.json skills[0] not readable: {exc}")
        return failures
    if not (ROOT / first).resolve().is_dir():
        failures.append(
            f"marketplace.json skills[0] ('{first}') does not resolve to a directory"
        )
    return failures


def main() -> int:
    """Run the checks, print a per-check PASS/FAIL line, fail closed on any message."""
    checks = [
        ("SKILL.md topology (1 + 14 = 15, internal depth >= floor)", check_topology),
        ("marketplace.json skills[0] path exists", check_marketplace_skills_path),
    ]
    any_failed = False
    for label, check in checks:
        messages = check()
        if messages:
            any_failed = True
            print(f"FAIL  {label}")
            for message in messages:
                print(f"        - {message}")
        else:
            print(f"PASS  {label}")
    return FAIL_EXIT if any_failed else PASS_EXIT


if __name__ == "__main__":
    sys.exit(main())
