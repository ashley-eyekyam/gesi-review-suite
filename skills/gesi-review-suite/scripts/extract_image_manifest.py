"""scripts/extract_image_manifest.py — Build an image manifest for image files.

Status: Phase 3 implementation complete.

Scans workspace inputs/ for image files (PNG, JPG, JPEG, WebP), extracts
EXIF metadata and basic properties, and builds a manifest for downstream
stages. No face detection, gender inference, or appearance-based
classification is performed.
"""

import argparse
import json
import pathlib
import sys
from typing import Any


SUPPORTED_IMAGE_FORMATS = [".png", ".jpg", ".jpeg", ".webp"]

# Allowed EXIF tags (camera/date only — never inferred identity)
ALLOWED_EXIF_TAGS = {
    271: "Make",          # Camera make
    272: "Model",         # Camera model
    306: "DateTime",      # Date/time of capture
    36867: "DateTimeOriginal",  # Original capture date
    36868: "DateTimeDigitized",  # Digitization date
}


def extract(source_path: str) -> dict:
    """Build an image manifest entry for a single image file.

    Args:
        source_path: Path to the image file.

    Returns:
        Dict with keys:
            source_path, format, status, width, height, mode, file_size_bytes,
            exif_metadata (dict), inference_performed (bool),
            extraction_warnings (list), reason (str|None).
    """
    result: dict[str, Any] = {
        "source_path": source_path,
        "format": None,
        "status": "accepted",
        "width": None,
        "height": None,
        "mode": None,
        "file_size_bytes": None,
        "exif_metadata": {},
        "inference_performed": False,
        "extraction_warnings": [],
        "reason": None,
    }

    path = pathlib.Path(source_path)

    if not path.exists():
        result["status"] = "failed"
        result["reason"] = "file not found"
        return result

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_IMAGE_FORMATS:
        result["status"] = "unsupported"
        result["reason"] = f"unsupported image format: {suffix}"
        return result

    result["format"] = suffix
    result["file_size_bytes"] = path.stat().st_size

    try:
        from PIL import Image

        with Image.open(path) as img:
            result["width"] = img.width
            result["height"] = img.height
            result["mode"] = img.mode

            # Restricted EXIF — camera/date only
            exif_data = img.getexif()
            allowed_exif = {}
            for tag_id, tag_name in ALLOWED_EXIF_TAGS.items():
                if tag_id in exif_data:
                    allowed_exif[tag_name] = str(exif_data[tag_id])
            if allowed_exif:
                result["exif_metadata"] = allowed_exif

    except Exception as exc:
        result["status"] = "failed"
        result["reason"] = f"image metadata extraction failed: {exc}"
        result["extraction_warnings"].append(str(exc))

    # Never perform inference
    result["inference_performed"] = False

    return result


def extract_batch(workspace_path: str) -> list:
    """Build image manifest entries for all images in a workspace inputs/ directory.

    Args:
        workspace_path: Absolute or relative path to the session workspace folder.

    Returns:
        List of manifest entry dicts, one per image file found.
    """
    workspace = pathlib.Path(workspace_path)
    inputs_dir = workspace / "inputs"
    results = []

    if not inputs_dir.exists():
        return results

    for f in sorted(inputs_dir.iterdir()):
        if f.suffix.lower() in SUPPORTED_IMAGE_FORMATS:
            results.append(extract(str(f)))

    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build an image manifest for image files in a workspace.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python extract_image_manifest.py --input photo.png\n"
            "  python extract_image_manifest.py --workspace /path/to/workspace "
            "--output image_manifest.json\n"
        ),
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", help="Path to a single image file")
    group.add_argument("--workspace", help="Path to session workspace (scans all images in inputs/)")
    parser.add_argument("--output", default=None,
                        help="Optional path to write image manifest JSON (default: stdout)")

    args = parser.parse_args()

    if args.input:
        result = extract(args.input)
        output = json.dumps(result, indent=2)
    else:
        results = extract_batch(args.workspace)
        output = json.dumps(results, indent=2)

    if args.output:
        pathlib.Path(args.output).write_text(output)
        print(f"Image manifest written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
