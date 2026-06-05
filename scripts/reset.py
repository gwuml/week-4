#!/usr/bin/env python3
"""Reset deterministic enterprise state while preserving grades by default."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys

from apexlib import ARTIFACT_DIR, GENERATED_DIR, ROOT, ensure_artifact_dirs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="core")
    parser.add_argument("--reset-scores", action="store_true")
    parser.add_argument("--scores-only", action="store_true")
    parser.add_argument("--clean", action="store_true")
    parser.add_argument("--seed", default=None)
    parser.add_argument("--variant", default=None)
    args = parser.parse_args()
    if args.clean:
        for path in [GENERATED_DIR, ARTIFACT_DIR / "reports", ARTIFACT_DIR / "submissions", ARTIFACT_DIR / "teams"]:
            if path.exists():
                shutil.rmtree(path)
        ensure_artifact_dirs()
        print("cleaned generated state")
        return 0
    if args.scores_only:
        args.reset_scores = True
        for path in [ARTIFACT_DIR / "submissions", ARTIFACT_DIR / "reports" / "scoreboard.json"]:
            if path.is_dir():
                shutil.rmtree(path)
                path.mkdir(parents=True, exist_ok=True)
                (path / ".gitkeep").write_text("", encoding="utf-8")
            elif path.exists():
                path.unlink()
        print("scoreboard and grading state reset")
        return 0
    if GENERATED_DIR.exists():
        shutil.rmtree(GENERATED_DIR)
    ensure_artifact_dirs()
    if args.reset_scores:
        for path in [ARTIFACT_DIR / "submissions", ARTIFACT_DIR / "reports" / "scoreboard.json"]:
            if path.is_dir():
                shutil.rmtree(path)
                path.mkdir(parents=True, exist_ok=True)
                (path / ".gitkeep").write_text("", encoding="utf-8")
            elif path.exists():
                path.unlink()
    command = [sys.executable, str(ROOT / "scripts" / "seed.py")]
    if args.seed:
        command.extend(["--seed", args.seed])
    if args.variant:
        command.extend(["--variant", args.variant])
    return subprocess.call(command, cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
