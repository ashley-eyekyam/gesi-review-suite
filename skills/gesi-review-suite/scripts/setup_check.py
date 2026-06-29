#!/usr/bin/env python3
"""Guided one-time setup check for the GESI Review Suite environment.

Detects Python version, checks required packages, and optionally installs
missing packages. Designed for non-technical development practitioners.

Usage:
  python3 setup_check.py           # check only
  python3 setup_check.py --install # check and auto-install missing packages
  python3 setup_check.py --quiet   # summary only
  python3 setup_check.py --help    # full help
"""

from __future__ import annotations

import argparse
import subprocess
import sys


REQUIRED_PACKAGES: dict[str, str] = {
    "docx": "python-docx>=1.2",
    "pptx": "python-pptx>=1.0",
    "openpyxl": "openpyxl>=3.1",
    "jsonschema": "jsonschema>=4.10",
    "yaml": "PyYAML>=6.0",
    "pytest": "pytest>=9.0",
}


def check_python_version() -> bool:
    """Return True if Python >= 3.12, else print error and return False."""
    major, minor = sys.version_info[:2]
    ver = f"Python {major}.{minor}.{sys.version_info.micro}"
    if (major, minor) >= (3, 12):
        print(f"  {ver} — OK")
        return True
    else:
        print(f"  {ver} — TOO OLD (requires 3.12+)")
        return False


def check_packages(quiet: bool = False) -> dict[str, bool]:
    """Check each required package. Returns {import_name: installed}."""
    results: dict[str, bool] = {}
    for import_name, pip_name in REQUIRED_PACKAGES.items():
        try:
            mod = __import__(import_name)
            version = getattr(mod, "__version__", "unknown")
            if not quiet:
                print(f"  {pip_name} {version} — OK")
            results[import_name] = True
        except ImportError:
            if not quiet:
                print(f"  {pip_name} — MISSING")
            results[import_name] = False
    return results


def install_missing(missing: list[str]) -> bool:
    """Install missing packages. Returns True if all succeeded."""
    all_ok = True
    for import_name in missing:
        pip_spec = REQUIRED_PACKAGES[import_name]
        print(f"  Installing {pip_spec}...")
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", pip_spec],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            __import__(import_name)
            print(f"  {pip_spec} — INSTALLED")
        except (subprocess.CalledProcessError, ImportError):
            print(f"  {pip_spec} — FAILED to install")
            all_ok = False
    return all_ok


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Guided one-time setup check for the GESI Review Suite.",
    )
    parser.add_argument(
        "--install", "-i",
        action="store_true",
        default=False,
        help="Automatically install missing packages.",
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        default=False,
        help="Suppress per-package detail; print only summary.",
    )
    args = parser.parse_args()

    all_passed = True

    # Check Python version
    if not args.quiet:
        print("=== Python Version ===")
    python_ok = check_python_version()
    if not python_ok:
        sys.exit(1)

    # Check packages
    if not args.quiet:
        print("\n=== Required Packages ===")
    package_results = check_packages(quiet=args.quiet)
    missing = [name for name, ok in package_results.items() if not ok]

    if missing:
        if args.install:
            if not args.quiet:
                print("\n=== Installing Missing Packages ===")
            install_ok = install_missing(missing)
            if install_ok:
                # Re-check after install
                package_results = check_packages(quiet=True)
                still_missing = [name for name, ok in package_results.items() if not ok]
                if still_missing:
                    all_passed = False
            else:
                all_passed = False
        elif sys.stdin.isatty():
            if not args.quiet:
                print("")
            answer = input("Install missing packages? [y/N]: ").strip().lower()
            if answer in ("y", "yes"):
                if not args.quiet:
                    print("\n=== Installing Missing Packages ===")
                install_ok = install_missing(missing)
                if install_ok:
                    package_results = check_packages(quiet=True)
                    still_missing = [n for n, ok in package_results.items() if not ok]
                    if still_missing:
                        all_passed = False
                else:
                    all_passed = False
            else:
                print("Run with --install to auto-install missing packages.")
                all_passed = False
        else:
            print("Some packages are missing. Run with --install to auto-install.")
            all_passed = False
    else:
        if not args.quiet:
            print("\nAll required packages are present.")

    # Summary
    print("")
    if all_passed:
        print("All checks passed — GESI Review Suite environment is ready.")
        sys.exit(0)
    else:
        package_results = check_packages(quiet=True)
        still_missing = [n for n, ok in package_results.items() if not ok]
        print(f"{len(still_missing)} package(s) still missing. See details above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
