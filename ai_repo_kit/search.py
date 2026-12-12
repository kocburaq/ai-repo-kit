from __future__ import annotations

import json
import shutil
import sqlite3
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .config import load_config
from .constants import INDEX_PATH
from .files import matches_exclude, normalize, read_text_safely


@dataclass
class ContextMatch:
    path: str
    start_line: int
    end_line: int
    score: int
    reasons: list[str] = field(default_factory=list)
    symbol: str | None = None
    kind: str | None = None
    dependencies: list[str] = field(default_factory=list)
    tests: list[str] = field(default_factory=list)
    snippet: list[str] = field(default_factory=list)


@dataclass
class SearchResult:
    query: str
    matches: list[ContextMatch]
    files_considered: int
    returned_lines: int
    estimated_tokens: int
    token_estimate_note: str = "Estimated as approximately 4 UTF-8 characters per token; not model billing data."

    def to_dict(self) -> dict:
        return {
            "query": self.query,
            "matches": [asdict(item) for item in self.matches],
            "files_considered": self.files_considered,
            "returned_lines": self.returned_lines,
            "estimated_tokens": self.estimated_tokens,
            "token_estimate_note": self.token_estimate_note,
        }


def _rg_hits(repo: Path, query: str, indexed: set[str], excludes: list[str]) -> list[tuple[str, int, str]] | None:
    if not shutil.which("rg"):
        return None
    try:
        process = subprocess.run(
            ["rg", "--json", "--hidden", "--max-count", "5", "--fixed-strings", "--", query, "."],
            cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if process.returncode not in {0, 1}:
        return None
    hits: list[tuple[str, int, str]] = []
    for line in process.stdout.splitlines():
        try:
            event = json.loads(line)
            if event.get("type") != "match":
                continue
            data = event["data"]
            relative = normalize(data["path"]["text"])
            if relative not in indexed or matches_exclude(relative, excludes):
                continue
            text = data["lines"]["text"].rstrip("\r\n")
            hits.append((relative, int(data["line_number"]), text))
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            continue
    return hits


def _python_hits(repo: Path, query: str, rows: list[sqlite3.Row], max_bytes: int) -> list[tuple[str, int, str]]:
    lowered = query.casefold()
    hits: list[tuple[str, int, str]] = []
    for row in rows:
        text = read_text_safely(repo / row["path"], max_bytes)
        if text is None:
            continue
        count = 0
        for number, line in enumerate(text.splitlines(), 1):
            if lowered in line.casefold():
                hits.append((row["path"], number, line))
                count += 1
                if count >= 5:
                    break
    return hits


def _test_paths(path: str, all_paths: list[str]) -> list[str]:
    stem = Path(path).stem.casefold()
    variants = {stem, stem.removeprefix("test_"), stem.removesuffix("_test")}
    result = []
    for candidate in all_paths:
        name = Path(candidate).stem.casefold()
        if ("test" in candidate.casefold() or name.startswith("test_")) and any(value and value in name for value in variants):
            result.append(candidate)
    return result[:5]


def find_context(
    repo: Path,
    query: str,
    *,
    limit: int = 20,
    max_files: int = 10,
    max_lines: int = 240,
    max_tokens: int = 4000,
) -> SearchResult:
    repo = repo.resolve()
    config = load_config(repo)
    index_path = repo / INDEX_PATH
    if not index_path.exists():
        raise FileNotFoundError(f"Index not found: {index_path}. Run index_repo.py first.")
    connection = sqlite3.connect(index_path)
    connection.row_factory = sqlite3.Row
    try:
        file_rows = list(connection.execute("SELECT * FROM files ORDER BY path"))
        indexed = {row["path"] for row in file_rows}
        all_paths = sorted(indexed)
        matches: dict[tuple[str, int, str | None], ContextMatch] = {}
        like = f"%{query}%"
        for row in connection.execute(
            "SELECT f.path,s.name,s.kind,s.start_line,s.end_line FROM symbols s JOIN files f ON f.id=s.file_id WHERE s.name LIKE ? COLLATE NOCASE",
            (like,),
        ):
            exact = row["name"].casefold() == query.casefold()
            score = 100 if exact else 85
            key = (row["path"], int(row["start_line"]), row["name"])
            matches[key] = ContextMatch(row["path"], row["start_line"], row["end_line"], score, [f"symbol {'exactly matches' if exact else 'contains'} query"], row["name"], row["kind"])
        for row in file_rows:
            if query.casefold() in row["path"].casefold():
                key = (row["path"], 1, None)
                matches.setdefault(key, ContextMatch(row["path"], 1, min(int(row["line_count"]), 20), 65, ["file path contains query"]))
        import_paths: set[str] = set()
        for row in connection.execute(
            "SELECT f.path,i.value FROM imports i JOIN files f ON f.id=i.file_id WHERE i.value LIKE ? COLLATE NOCASE",
            (like,),
        ):
            import_paths.add(row["path"])
            key = (row["path"], 1, None)
            item = matches.setdefault(key, ContextMatch(row["path"], 1, 1, 70, [], None, None))
            item.score = max(item.score, 70)
            item.reasons.append(f"static import matches: {row['value']}")

        content_hits = _rg_hits(repo, query, indexed, config["exclude"])
        if content_hits is None:
            content_hits = _python_hits(repo, query, file_rows, int(config["max_file_bytes"]))
        context_lines = max(0, int(config["search"].get("context_lines", 3)))
        for relative, line_number, _ in content_hits:
            key = (relative, line_number, None)
            item = matches.get(key)
            if item:
                item.reasons.append("source line contains query")
                item.score += 5
            else:
                matches[key] = ContextMatch(relative, max(1, line_number - context_lines), line_number + context_lines, 50, ["source line contains query"])

        dependencies: dict[str, list[str]] = {}
        for row in connection.execute("SELECT f.path,i.value FROM imports i JOIN files f ON f.id=i.file_id ORDER BY i.value"):
            dependencies.setdefault(row["path"], []).append(row["value"])

        ordered = sorted(matches.values(), key=lambda item: (-item.score, item.path, item.start_line))
        selected: list[ContextMatch] = []
        selected_files: set[str] = set()
        used_lines = 0
        used_chars = 0
        for item in ordered:
            if len(selected) >= limit:
                break
            if item.path not in selected_files and len(selected_files) >= max_files:
                continue
            source = repo / item.path
            text = read_text_safely(source, int(config["max_file_bytes"]))
            if text is None:
                continue
            lines = text.splitlines()
            start = max(1, min(item.start_line, len(lines) or 1))
            end = max(start, min(item.end_line, len(lines))) if lines else start
            remaining_lines = max_lines - used_lines
            remaining_chars = max_tokens * 4 - used_chars
            if remaining_lines <= 0 or remaining_chars <= 0:
                break
            end = min(end, start + remaining_lines - 1)
            snippet: list[str] = []
            for number in range(start, end + 1):
                rendered = f"{number}: {lines[number - 1]}" if number <= len(lines) else ""
                if used_chars + sum(len(x) + 1 for x in snippet) + len(rendered) + 1 > max_tokens * 4:
                    break
                snippet.append(rendered)
            if not snippet:
                continue
            item.start_line = start
            item.end_line = start + len(snippet) - 1
            item.snippet = snippet
            item.dependencies = dependencies.get(item.path, [])[:10]
            item.tests = _test_paths(item.path, all_paths)
            selected.append(item)
            selected_files.add(item.path)
            used_lines += len(snippet)
            used_chars += sum(len(value) + 1 for value in snippet)
        return SearchResult(query, selected, len(file_rows), used_lines, (used_chars + 3) // 4)
    finally:
        connection.close()


def render_text(result: SearchResult) -> str:
    lines = [
        f"Context for: {result.query}",
        f"Matches: {len(result.matches)} | files considered: {result.files_considered} | lines: {result.returned_lines} | estimated tokens: {result.estimated_tokens}",
        f"Note: {result.token_estimate_note}",
    ]
    for item in result.matches:
        symbol = f" {item.kind} {item.symbol}" if item.symbol else ""
        lines.append(f"\n{item.path}:{item.start_line}-{item.end_line}{symbol} [score {item.score}]")
        lines.append("  Why: " + "; ".join(dict.fromkeys(item.reasons)))
        if item.dependencies:
            lines.append("  Static imports: " + ", ".join(item.dependencies))
        if item.tests:
            lines.append("  Related tests: " + ", ".join(item.tests))
        lines.extend("  " + value for value in item.snippet)
    return "\n".join(lines)
