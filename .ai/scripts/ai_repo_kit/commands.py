from __future__ import annotations

import argparse
import json
from pathlib import Path

from .doctor import render_doctor, run_doctor
from .indexer import index_repository
from .search import find_context, render_text
from .sync import render_sync, sync_context
from .validation import validate_repository


def _repo_from_script(script: str) -> Path:
    return Path(script).resolve().parents[2]


def index_main(repo: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build or incrementally update the local AI Repo Kit index")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()
    repo = repo or _repo_from_script(__file__)
    try:
        stats = index_repository(repo)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    if args.format == "json":
        print(json.dumps(stats.to_dict(), indent=2, sort_keys=True))
    else:
        print("Index complete: " + ", ".join(f"{key}={value}" for key, value in stats.to_dict().items()))
    return 1 if stats.errors else 0


def search_main(repo: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="Return bounded, task-specific repository context")
    parser.add_argument("query", help="Keyword, path fragment, or symbol name")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--max-files", type=int, default=10)
    parser.add_argument("--max-lines", type=int, default=240)
    parser.add_argument("--max-tokens", type=int, default=4000)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()
    for name in ("limit", "max_files", "max_lines", "max_tokens"):
        if getattr(args, name) <= 0:
            parser.error(f"--{name.replace('_', '-')} must be positive")
    repo = repo or _repo_from_script(__file__)
    try:
        result = find_context(repo, args.query, limit=args.limit, max_files=args.max_files, max_lines=args.max_lines, max_tokens=args.max_tokens)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False) if args.format == "json" else render_text(result))
    return 0


def sync_main(repo: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect Git changes, update the index, and identify stale memory")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()
    repo = repo or _repo_from_script(__file__)
    try:
        result = sync_context(repo)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False) if args.format == "json" else render_sync(result))
    return 1 if result.index.errors else 0


def validate_main(repo: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate AI Repo Kit files, memory, references, and index")
    parser.parse_args()
    repo = repo or _repo_from_script(__file__)
    report = validate_repository(repo)
    print(report.render())
    return 0 if report.ok else 1


def doctor_main(repo: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="Diagnose the local AI Repo Kit installation")
    parser.parse_args()
    repo = repo or _repo_from_script(__file__)
    checks = run_doctor(repo)
    print(render_doctor(checks))
    return 1 if any(check.status == "error" for check in checks) else 0
