# Install Check

> **Guided setup available.** For a one-step interactive setup, run the guided check:
>
> ```bash
> python3 gesi-review-suite/scripts/setup_check.py --install
> ```
>
> This script detects your Python version, checks all required packages, installs missing ones, and confirms your environment is ready. Use the manual checklist below if you prefer to verify each step yourself.

## Environment Requirements

Verify the following before using the GESI Review Suite:

### Python Version

- [ ] Python 3.12 or higher is installed
  ```bash
  python3 --version
  # Expected: Python 3.12.x
  ```

### Required Packages

- [ ] `python-docx` — DOCX template generation and validation
- [ ] `python-pptx` — PPTX template generation and validation
- [ ] `openpyxl` — XLSX template generation and validation
- [ ] `jsonschema` — JSON Schema validation for all data structures
- [ ] `PyYAML` — YAML parsing for brand, reference, and lookup files
- [ ] `pytest` — running package tests

### Install All Required Packages

From the `gesi-review-suite/` package root:

```bash
pip install python-docx>=1.2 python-pptx>=1.0 openpyxl>=3.1 jsonschema>=4.10 PyYAML>=6.0 pytest>=9.0
```

Or if a `requirements.txt` is present:

```bash
pip install -r requirements.txt
```

### Verify Individual Packages

```bash
python3 -c "import docx; print('python-docx OK:', docx.__version__)"
python3 -c "import pptx; print('python-pptx OK:', pptx.__version__)"
python3 -c "import openpyxl; print('openpyxl OK:', openpyxl.__version__)"
python3 -c "import jsonschema; print('jsonschema OK:', jsonschema.__version__)"
python3 -c "import yaml; print('PyYAML OK:', yaml.__version__)"
python3 -c "import pytest; print('pytest OK:', pytest.__version__)"
```

## Smoke Test

Run the package check script from the **project root** (the directory containing `gesi-review-suite/`):

```bash
python3 gesi-review-suite/scripts/zip_package_check.py gesi-review-suite
```

This checks:
- Required files and directories are present
- SKILL.md frontmatter is valid
- manifest.yaml is valid
- Brand YAML files are parseable
- The workspace directory contains no session data (hard fail if runtime data found)

**Exit codes:**
- `0` — All checks passed; package is valid
- `1` — One or more checks failed (non-critical)
- `2` — HARD FAIL: runtime workspace data found in package

## Phase 2 Hook Checks

Verify the Phase 2 hooks work:

```bash
python3 gesi-review-suite/hooks/preflight.py --help
python3 gesi-review-suite/hooks/init_workspace.py --help
python3 gesi-review-suite/hooks/handoff.py --help
```

Each must exit 0 and print usage information.

## Generate Starter Binary Templates

To generate all required DOCX, PPTX, and XLSX starter template files:

```bash
python3 gesi-review-suite/scripts/create_starters.py
```

This creates all named binary files under `templates/docx/`, `templates/pptx/`, and `templates/xlsx/`, plus mixed-evidence demo files under `assets/sample-data/mixed-evidence-demo/`.

## Run Package Tests

```bash
# From the project root:
python3 -m pytest gesi-review-suite/tests/test_schema_stubs.py -v       # validates all 19 JSON Schema stubs
python3 -m pytest gesi-review-suite/tests/test_package_check.py -v      # tests the package check script
python3 -m pytest gesi-review-suite/tests/test_intake_contracts.py -v   # intake schema and question tests
python3 -m pytest gesi-review-suite/tests/test_workspace_init.py -v     # workspace creation and resume tests
python3 -m pytest gesi-review-suite/tests/test_handoff_store.py -v      # handoff store contract tests
python3 -m pytest gesi-review-suite/tests/test_workflow_routing.py -v   # workflow routing and context pack tests
python3 -m pytest gesi-review-suite/tests/test_orchestrator_safety_ordering.py -v  # safety ordering tests
python3 -m pytest gesi-review-suite/tests/test_phase02_integration.py -v  # full Phase 2 integration tests
```

## Runtime Workspace Safety

**Runtime workspaces are created outside the uploadable package.** When you start a review, the workspace is created at `workspace/<session-id>/` in your current working directory — not inside `gesi-review-suite/workspace/`.

The `gesi-review-suite/workspace/` directory contains only:
- `.gitkeep` — empty placeholder
- `README.md` — safety warning
- `workspace_schema.json` — JSON Schema stub

Never include runtime session data when zipping the package. The `zip_package_check.py` script hard-fails (exit code 2) if session data is detected.
