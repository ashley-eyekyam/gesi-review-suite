"""
test_brand_override.py — Tests for brand_loader.py workspace override behaviour.

Tests D-07/D-08/D-09 specification:
- OVERRIDEABLE_FIELDS: org_name, org_short_name, logo_path, primary_colour,
  secondary_colour, accent_colour (exactly 6 fields)
- Fonts and layout defaults always come from the package brand.yaml
- Workspace custom-brand.yaml merges only overrideable fields
- Corrupt workspace YAML results in silent fallback to package brand
"""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))

import brand_loader  # noqa: E402


def test_workspace_brand_override_applies(tmp_path):
    """Workspace custom-brand.yaml should override allowed fields."""
    brand_dir = tmp_path / "brand"
    brand_dir.mkdir()
    custom_yaml = brand_dir / "custom-brand.yaml"
    custom_yaml.write_text(
        "primary_colour: '#FF0000'\norg_name: 'Test Org'\n",
        encoding="utf-8",
    )

    brand = brand_loader.load_brand(str(tmp_path))
    assert brand["primary_colour"] == "#FF0000"
    assert brand["org_name"] == "Test Org"


def test_workspace_brand_non_overrideable_stays_package(tmp_path):
    """heading_font is NOT in OVERRIDEABLE_FIELDS — workspace cannot override it."""
    brand_dir = tmp_path / "brand"
    brand_dir.mkdir()
    custom_yaml = brand_dir / "custom-brand.yaml"
    custom_yaml.write_text(
        "heading_font: 'Comic Sans'\n",
        encoding="utf-8",
    )

    brand = brand_loader.load_brand(str(tmp_path))
    # heading_font must still be the package default (Noto Sans)
    assert brand["heading_font"] == "Noto Sans"


def test_brand_fallback_when_no_workspace(tmp_path):
    """When no workspace brand directory exists, package defaults apply."""
    # tmp_path has no brand/ subdirectory
    brand = brand_loader.load_brand(str(tmp_path))
    assert brand["primary_colour"] == "#0F766E"


def test_brand_fallback_on_corrupt_yaml(tmp_path):
    """Corrupt YAML in custom-brand.yaml must trigger silent fallback to package."""
    brand_dir = tmp_path / "brand"
    brand_dir.mkdir()
    custom_yaml = brand_dir / "custom-brand.yaml"
    custom_yaml.write_text(":::invalid yaml:::\n", encoding="utf-8")

    brand = brand_loader.load_brand(str(tmp_path))
    # Silent fallback — package default should apply
    assert brand["primary_colour"] == "#0F766E"


def test_brand_load_no_args():
    """load_brand() without workspace_path should return package brand defaults."""
    brand = brand_loader.load_brand()
    assert brand["primary_colour"] == "#0F766E"
    assert "secondary_colour" in brand
    assert "heading_font" in brand


def test_overrideable_fields_set():
    """OVERRIDEABLE_FIELDS must contain exactly 6 fields per D-09."""
    fields = brand_loader.OVERRIDEABLE_FIELDS
    assert "org_name" in fields
    assert "primary_colour" in fields
    assert "heading_font" not in fields
    assert len(fields) == 6
