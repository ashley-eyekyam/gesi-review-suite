"""
Phase 6 brand_loader tests.

Tests the brand loading utility with workspace override merge per D-07/D-08/D-09:
- load_brand() returns package brand.yaml values
- load_brand(workspace_path) merges OVERRIDEABLE_FIELDS from custom-brand.yaml
- Non-overrideable fields preserved
- Parse errors silently fall back to package brand
"""

from __future__ import annotations

import pathlib
import sys

import pytest
import yaml

_THIS_DIR = pathlib.Path(__file__).parent
_PACKAGE_ROOT = _THIS_DIR.parent
_SCRIPTS_DIR = _PACKAGE_ROOT / "scripts"
_BRAND_DIR = _PACKAGE_ROOT / "brand"

sys.path.insert(0, str(_SCRIPTS_DIR))

from brand_loader import OVERRIDEABLE_FIELDS, load_brand  # noqa: E402


class TestBrandLoaderDefaults:
    """Tests for load_brand() with no workspace override."""

    def test_load_brand_returns_primary_colour(self):
        """load_brand() returns the primary_colour from package brand.yaml."""
        brand = load_brand()
        assert brand["primary_colour"] == "#0F766E"

    def test_load_brand_returns_all_keys(self):
        """load_brand() returns all expected brand.yaml keys."""
        brand = load_brand()
        expected_keys = {
            "page_size",
            "primary_colour",
            "secondary_colour",
            "accent_colour",
            "neutral_dark",
            "neutral_mid",
            "neutral_light",
            "heading_font",
            "body_font",
            "table_font",
            "chart_style",
        }
        for key in expected_keys:
            assert key in brand, f"Missing key: {key}"

    def test_load_brand_heading_font(self):
        """load_brand() returns heading_font 'Noto Sans'."""
        brand = load_brand()
        assert brand["heading_font"] == "Noto Sans"

    def test_overrideable_fields_set(self):
        """OVERRIDEABLE_FIELDS contains exactly the six allowed fields."""
        assert isinstance(OVERRIDEABLE_FIELDS, frozenset)
        expected = {
            "org_name",
            "org_short_name",
            "logo_path",
            "primary_colour",
            "secondary_colour",
            "accent_colour",
        }
        assert OVERRIDEABLE_FIELDS == expected, (
            f"Expected {sorted(expected)}, got {sorted(OVERRIDEABLE_FIELDS)}"
        )


class TestBrandLoaderNoOverride:
    """Tests for load_brand() with workspace that has no custom-brand.yaml."""

    def test_load_brand_no_custom_file_returns_default(self, tmp_path):
        """load_brand(workspace with no brand dir) returns package defaults."""
        ws = tmp_path / "no-brand"
        ws.mkdir()
        brand = load_brand(str(ws))
        assert brand["primary_colour"] == "#0F766E"

    def test_load_brand_empty_brand_dir_returns_default(self, tmp_path):
        """load_brand(workspace with brand dir but no custom file) returns defaults."""
        ws = tmp_path / "empty-brand"
        (ws / "brand").mkdir(parents=True)
        brand = load_brand(str(ws))
        assert brand["primary_colour"] == "#0F766E"


class TestBrandLoaderWithOverride:
    """Tests for load_brand() with workspace custom-brand.yaml."""

    def test_load_brand_applies_override(self, tmp_path):
        """Workspace custom-brand.yaml overrides primary_colour."""
        ws = tmp_path / "with-brand"
        brand_dir = ws / "brand"
        brand_dir.mkdir(parents=True)
        (brand_dir / "custom-brand.yaml").write_text(
            "primary_colour: '#FF0000'\n"
        )
        brand = load_brand(str(ws))
        assert brand["primary_colour"] == "#FF0000"

    def test_load_brand_preserves_non_overrideable(self, tmp_path):
        """Non-overrideable fields (heading_font) come from package brand."""
        ws = tmp_path / "with-brand2"
        brand_dir = ws / "brand"
        brand_dir.mkdir(parents=True)
        (brand_dir / "custom-brand.yaml").write_text(
            "primary_colour: '#FF0000'\nheading_font: 'Arial'\n"
        )
        brand = load_brand(str(ws))
        assert brand["primary_colour"] == "#FF0000"
        # heading_font is NOT overrideable — should remain package value
        assert brand["heading_font"] == "Noto Sans"

    def test_load_brand_multi_field_override(self, tmp_path):
        """Multiple OVERRIDEABLE_FIELDS can be set in custom-brand.yaml."""
        ws = tmp_path / "multi-override"
        brand_dir = ws / "brand"
        brand_dir.mkdir(parents=True)
        (brand_dir / "custom-brand.yaml").write_text(
            "org_name: 'Test Org'\n"
            "primary_colour: '#00FF00'\n"
            "secondary_colour: '#0000FF'\n"
        )
        brand = load_brand(str(ws))
        assert brand["org_name"] == "Test Org"
        assert brand["primary_colour"] == "#00FF00"
        assert brand["secondary_colour"] == "#0000FF"

    def test_load_brand_none_value_not_applied(self, tmp_path):
        """None values in override are skipped — package default preserved."""
        ws = tmp_path / "none-override"
        brand_dir = ws / "brand"
        brand_dir.mkdir(parents=True)
        (brand_dir / "custom-brand.yaml").write_text(
            "primary_colour: null\norg_name: null\n"
        )
        brand = load_brand(str(ws))
        assert brand["primary_colour"] == "#0F766E"


class TestBrandLoaderParseErrors:
    """Tests for silent fallback on YAML parse errors."""

    def test_load_brand_invalid_yaml_falls_back(self, tmp_path):
        """Invalid YAML in custom-brand.yaml silently falls back to package brand."""
        ws = tmp_path / "bad-yaml"
        brand_dir = ws / "brand"
        brand_dir.mkdir(parents=True)
        (brand_dir / "custom-brand.yaml").write_text(
            "primary_colour: [unclosed\n  - list\n"
        )
        brand = load_brand(str(ws))
        assert brand["primary_colour"] == "#0F766E"

    def test_load_brand_empty_file_falls_back(self, tmp_path):
        """Empty custom-brand.yaml silently falls back to package brand."""
        ws = tmp_path / "empty-file"
        brand_dir = ws / "brand"
        brand_dir.mkdir(parents=True)
        (brand_dir / "custom-brand.yaml").write_text("")
        brand = load_brand(str(ws))
        assert brand["primary_colour"] == "#0F766E"
