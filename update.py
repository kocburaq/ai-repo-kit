#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from ai_repo_kit.install_ops import update


def main() -> int:
    parser = argparse.ArgumentParser(description="Update AI Repo Kit infrastructure while preserving project memory")
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--backup", action="store_true")
    args = parser.parse_args()
    try:
        result = update(args.target, dry_run=args.dry_run, backup=args.backup)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(result.render())
    return 1 if result.warnings else 0


if __name__ == "__main__":
    raise SystemExit(main())
