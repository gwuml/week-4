#!/usr/bin/env python3
"""Build a student-safe package without instructor answers or seed secrets."""

from __future__ import annotations

import argparse
import shutil

from apexlib import ARTIFACT_DIR, ROOT, copy_tree_filtered, write_zip_from_dir


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=str(ARTIFACT_DIR / "student-package" / "apex-range-student.zip"))
    args = parser.parse_args()
    package_parent = ARTIFACT_DIR / "student-package"
    if package_parent.exists():
        shutil.rmtree(package_parent)
    package_root = package_parent / "root"
    excludes = {
        "artifacts",
        "instructor",
        "seeds",
        "generated",
        ".pytest_cache",
        ".venv",
        "node_modules",
        "__pycache__",
    }
    copy_tree_filtered(ROOT, package_root, excludes)
    nested = package_root / "artifacts" / "student-package"
    if nested.exists():
        shutil.rmtree(nested)
    write_zip_from_dir(package_root, __import__("pathlib").Path(args.output))
    shutil.rmtree(package_root)
    print(f"student package written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
