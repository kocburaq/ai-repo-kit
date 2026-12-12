#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from ai_repo_kit.install_ops import uninstall


def main() -> int:
    parser = argparse.ArgumentParser(description="Safely remove AI Repo Kit-owned files")
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--purge-memory", action="store_true", help="Also remove project memory (destructive)")
    args = parser.parse_args()
    try:
        result = uninstall(args.target, dry_run=args.dry_run, purge_memory=args.purge_memory)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(result.render())
    return 1 if result.warnings else 0


if __name__ == "__main__":
    raise SystemExit(main())
