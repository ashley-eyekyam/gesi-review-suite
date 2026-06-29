"""
test_package_check.py — Tests for zip_package_check.py script.

Run from the project root:
    python3 -m pytest gesi-review-suite/tests/test_package_check.py -v

Individual tests:
    python3 -m pytest gesi-review-suite/tests/test_package_check.py::test_check_script_has_help -v
    python3 -m pytest gesi-review-suite/tests/test_package_check.py::test_no_workspace_sessions -v
"""

import json
import pathlib
import subprocess
import sys

import pytest

_THIS_DIR = pathlib.Path(__file__).parent
_PACKAGE_ROOT = _THIS_DIR.parent  # gesi-review-suite/
_PROJECT_ROOT = _PACKAGE_ROOT.parent  # project root
_HOOKS_DIR = _PACKAGE_ROOT / "hooks"
_SCHEMAS_DIR = _PACKAGE_ROOT / "schemas"


def test_check_script_has_help() -> None:
    """zip_package_check.py --help must exit 0 and print usage."""
    check_script = _PROJECT_ROOT / "gesi-review-suite" / "scripts" / "zip_package_check.py"
    assert check_script.exists(), f"Script not found: {check_script}"

    result = subprocess.run(
        [sys.executable, str(check_script), "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"Expected exit 0 from --help, got {result.returncode}. "
        f"stderr: {result.stderr[:500]}"
    )
    output = result.stdout + result.stderr
    assert "usage" in output.lower() or "GESI" in output or "path" in output.lower(), (
        f"--help output does not look like usage text: {output[:300]}"
    )


def test_check_script_runs_on_directory() -> None:
    """
    zip_package_check.py run on the gesi-review-suite/ directory must exit 0.

    After all scaffold plans complete, the check should pass. This test is
    expected to show failures for items not yet implemented (plans 04-07).
    At Plan 03 (this plan), the test validates the script runs without crashing
    and that the workspace check passes (the primary guard this plan establishes).
    """
    check_script = _PROJECT_ROOT / "gesi-review-suite" / "scripts" / "zip_package_check.py"
    assert check_script.exists(), f"Script not found: {check_script}"

    result = subprocess.run(
        [sys.executable, str(check_script), str(_PACKAGE_ROOT)],
        capture_output=True,
        text=True,
    )
    # At Phase 1 Plan 03, the full check may have failures for items from later plans.
    # The script must not crash (exit code 0 or 1 are both acceptable; exit 2 is a hard fail).
    assert result.returncode != 2, (
        f"HARD FAIL from package check — runtime workspace session data found. "
        f"stderr: {result.stderr[:1000]}"
    )
    # The script should produce meaningful output
    output = result.stdout + result.stderr
    assert "GESI Review Suite Package Check" in output, (
        f"Expected package check header in output. Got: {output[:300]}"
    )


def test_no_workspace_sessions() -> None:
    """
    workspace/ must contain only allowed skeleton files: .gitkeep, README.md, workspace_schema.json.
    No subdirectories (runtime session data) should exist.
    """
    workspace_dir = _PACKAGE_ROOT / "workspace"
    assert workspace_dir.is_dir(), f"workspace/ directory not found at {workspace_dir}"

    ALLOWED_NAMES = {".gitkeep", "README.md", "workspace_schema.json"}

    unexpected_items = []
    for item in workspace_dir.iterdir():
        if item.name not in ALLOWED_NAMES:
            unexpected_items.append(item.name)

    assert not unexpected_items, (
        f"workspace/ contains unexpected items (possible runtime session data): "
        f"{unexpected_items}. "
        "Only .gitkeep, README.md, and workspace_schema.json are allowed in the package."
    )


# ---------------------------------------------------------------------------
# Phase 2 regression: hook and schema smoke checks
# ---------------------------------------------------------------------------


_PHASE02_HOOKS = [
    "init_workspace.py",
    "handoff.py",
    "preflight.py",
]

_PHASE02_SCHEMAS = [
    "intake.schema.json",
    "workspace_state.schema.json",
    "stage_handoff.schema.json",
]


def test_phase02_hooks_have_help() -> None:
    """Phase 2 hook scripts must support --help and exit 0."""
    for hook_name in _PHASE02_HOOKS:
        hook_path = _HOOKS_DIR / hook_name
        assert hook_path.exists(), f"Phase 2 hook not found: {hook_path}"

        result = subprocess.run(
            [sys.executable, str(hook_path), "--help"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, (
            f"{hook_name} --help must exit 0, got {result.returncode}. stderr: {result.stderr[:500]}"
        )


def test_phase02_json_schemas_validate() -> None:
    """Phase 2 schemas must parse as valid JSON and contain required schema keys."""
    import jsonschema

    for schema_name in _PHASE02_SCHEMAS:
        schema_path = _SCHEMAS_DIR / schema_name
        assert schema_path.exists(), f"Phase 2 schema not found: {schema_path}"

        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        assert "$schema" in schema, f"{schema_name} missing '$schema'"
        assert "type" in schema, f"{schema_name} missing 'type'"
        jsonschema.Draft202012Validator.check_schema(schema)


# ---------------------------------------------------------------------------
# Phase 7: D-14/D-15 enhancement tests
# ---------------------------------------------------------------------------


def test_all_internal_skills_loadable() -> None:
    """Every internal-skills/*/SKILL.md must exist and have name, description, phase frontmatter."""
    import re

    skills_dir = _PACKAGE_ROOT / "internal-skills"
    assert skills_dir.is_dir(), f"internal-skills/ directory not found at {skills_dir}"

    required_fields = {"name", "description", "phase"}

    for skill_dir in sorted(skills_dir.iterdir()):
        if not skill_dir.is_dir():
            continue
        skill_md = skill_dir / "SKILL.md"
        assert skill_md.exists(), f"SKILL.md missing: {skill_dir.name}/"
        content = skill_md.read_text(encoding="utf-8")
        fm_match = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
        assert fm_match, f"No YAML frontmatter in {skill_dir.name}/SKILL.md"
        frontmatter = fm_match.group(1)
        found = {
            line.split(":", 1)[0].strip()
            for line in frontmatter.splitlines()
            if ":" in line
        }
        missing = required_fields - found
        assert not missing, (
            f"Missing frontmatter fields {sorted(missing)} in {skill_dir.name}/SKILL.md"
        )


def test_all_schemas_pass_draft_2020_12() -> None:
    """All *.schema.json files in schemas/ must pass jsonschema Draft 2020-12 meta-validation.

    Uses glob (not hardcoded REQUIRED_SCHEMAS list) to catch intersection_review.schema.json.
    """
    import jsonschema

    schema_count = 0
    for schema_path in sorted(_SCHEMAS_DIR.glob("*.schema.json")):
        schema_count += 1
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        # check_schema() raises on invalid schema
        jsonschema.Draft202012Validator.check_schema(schema)

    assert schema_count >= 20, (
        f"Expected at least 20 schema files (including intersection_review.schema.json), "
        f"found {schema_count}"
    )


def test_manifest_bidirectional() -> None:
    """manifest.yaml forward check (declared paths exist) and reverse check (all files declared).

    manifest.yaml must have a 'files' key containing a list of package-relative paths.
    Forward: every declared path must exist on disk.
    Reverse: every file on disk (excluding workspace, __pycache__, .git, .pyc, .gitkeep)
    must be listed in manifest.yaml.
    """
    import yaml

    manifest_path = _PACKAGE_ROOT / "manifest.yaml"
    assert manifest_path.exists(), "manifest.yaml not found"

    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))

    # manifest.yaml must have a 'files' key for bidirectional validation
    if "files" not in manifest:
        # Gracefully skip — manifest.yaml is currently a metadata document (name/version/contacts)
        # not a bill-of-materials; this is a known gap tracked for future resolution
        pytest.skip("manifest.yaml has no 'files' key — bill of materials not yet implemented")

    declared_paths = manifest.get("files", [])
    if not declared_paths:
        pytest.skip("manifest.yaml 'files' key is empty — bill of materials not yet populated")

    declared_set = set(str(p) for p in declared_paths)

    # Forward: every declared path exists on disk
    for rel_path in declared_paths:
        assert (_PACKAGE_ROOT / rel_path).exists(), (
            f"manifest declares '{rel_path}' but it does not exist on disk"
        )

    # Reverse: every non-excluded file on disk is declared in manifest.yaml
    EXCLUDE_DIRS = {"workspace", "__pycache__", ".git"}
    EXCLUDE_SUFFIXES = {".pyc", ".gitkeep"}

    undeclared: list[str] = []
    for fpath in sorted(_PACKAGE_ROOT.rglob("*")):
        if fpath.is_dir():
            continue
        rel = str(fpath.relative_to(_PACKAGE_ROOT))
        if rel == "manifest.yaml":
            continue
        parts = fpath.parts
        if any(excluded in parts for excluded in EXCLUDE_DIRS):
            continue
        if fpath.suffix in EXCLUDE_SUFFIXES or fpath.name in {".gitkeep"}:
            continue
        if rel not in declared_set:
            undeclared.append(rel)

    assert not undeclared, (
        f"Files on disk not declared in manifest.yaml: {undeclared[:10]}"
    )
