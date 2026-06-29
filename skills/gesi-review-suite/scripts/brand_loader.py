"""
Brand loading utility with workspace override merge.

Implements D-07/D-08/D-09 from Phase 6:
- PACKAGE_BRAND_PATH: canonical location of package brand.yaml
- OVERRIDEABLE_FIELDS: frozenset of fields the workspace may override
- load_brand(): loads package brand.yaml, optionally merges workspace
  custom-brand.yaml for OVERRIDEABLE_FIELDS only.
"""

from __future__ import annotations

import pathlib

import yaml

PACKAGE_BRAND_PATH = pathlib.Path(__file__).resolve().parents[1] / "brand" / "brand.yaml"

OVERRIDEABLE_FIELDS: frozenset[str] = frozenset({
    "org_name",
    "org_short_name",
    "logo_path",
    "primary_colour",
    "secondary_colour",
    "accent_colour",
})


def load_brand(workspace_path: str | None = None) -> dict:
    """Load brand configuration with optional workspace override merge.

    Always reads PACKAGE_BRAND_PATH as the source of truth for all fields.
    When workspace_path is provided, checks for a workspace-level
    custom-brand.yaml and merges only OVERRIDEABLE_FIELDS from it.

    Workspace values take priority for OVERRIDEABLE_FIELDS.
    All other fields (fonts, layout, chart style) come from the package.

    Args:
        workspace_path: Optional path to workspace root. If provided and a
            brand/custom-brand.yaml exists within, OVERRIDEABLE_FIELDS are
            merged on top of the package brand values.

    Returns:
        dict: Resolved brand configuration with all keys from brand.yaml.
    """
    brand = yaml.safe_load(PACKAGE_BRAND_PATH.read_text(encoding="utf-8"))

    if workspace_path:
        ws = pathlib.Path(workspace_path).expanduser().resolve()
        custom_path = ws / "brand" / "custom-brand.yaml"
        if custom_path.exists():
            try:
                overrides = yaml.safe_load(custom_path.read_text(encoding="utf-8")) or {}
                for field in OVERRIDEABLE_FIELDS:
                    if field in overrides and overrides[field] is not None:
                        brand[field] = overrides[field]
            except Exception:
                # Silently fall back to package brand on any parse error
                pass

    return brand
