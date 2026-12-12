#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import statistics
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import sys

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ai_repo_kit.constants import INDEX_PATH
from ai_repo_kit.indexer import connect_index, index_repository
from ai_repo_kit.install_ops import install
from ai_repo_kit.search import find_context


def timed(callable_):
    start = time.perf_counter()
    value = callable_()
    return time.perf_counter() - start, value


def median(values: list[float]) -> float:
    return statistics.median(values) if values else 0.0


def copy_ignore(directory: str, names: list[str]) -> set[str]:
    ignored = {name for name in names if name in {".git", "__pycache__"}}
    if Path(directory).name == ".ai" and "cache" in names:
        ignored.add("cache")
    return ignored


def main() -> int:
    parser = argparse.ArgumentParser(description="Reproducible local AI Repo Kit mechanical benchmark")
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--query", required=True)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.repeat <= 0:
        parser.error("--repeat must be positive")
    source = args.repo.expanduser().resolve()
    if not source.is_dir():
        parser.error(f"repository does not exist: {source}")

    with tempfile.TemporaryDirectory(prefix="ai-repo-kit-benchmark-") as temp:
        working = Path(temp) / "repo"
        shutil.copytree(source, working, symlinks=True, ignore=copy_ignore)
        if not (working / ".ai/CONFIG.json").exists():
            install(working)
        full_times: list[float] = []
        incremental_times: list[float] = []
        search_times: list[float] = []
        last_stats = None
        last_result = None
        for _ in range(args.repeat):
            index_path = working / INDEX_PATH
            if index_path.exists():
                index_path.unlink()
            elapsed, last_stats = timed(lambda: index_repository(working))
            full_times.append(elapsed)
            elapsed, _ = timed(lambda: index_repository(working))
            incremental_times.append(elapsed)
            elapsed, last_result = timed(lambda: find_context(working, args.query))
            search_times.append(elapsed)
        connection = connect_index(working / INDEX_PATH)
        indexed_files = int(connection.execute("SELECT COUNT(*) FROM files").fetchone()[0])
        connection.close()
        payload = {
            "repo": str(source),
            "query": args.query,
            "repeat": args.repeat,
            "seconds": {
                "full_index_samples": full_times,
                "full_index_median": median(full_times),
                "incremental_samples": incremental_times,
                "incremental_median": median(incremental_times),
                "search_samples": search_times,
                "search_median": median(search_times),
            },
            "files": {"scanned_last_full": last_stats.scanned, "indexed": indexed_files, "returned": len({item.path for item in last_result.matches})},
            "context": {"returned_lines": last_result.returned_lines, "estimated_tokens": last_result.estimated_tokens, "estimate_note": last_result.token_estimate_note},
            "limitations": ["Temporary copy excludes .git, so filesystem discovery is measured.", "Token count is an estimate, not billing data.", "Agent task accuracy and completion time require the manual A/B procedure."],
        }
        rendered = json.dumps(payload, indent=2, ensure_ascii=False)
        print(rendered)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
