from __future__ import annotations

import json
import re
import shutil
import sqlite3
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from .constants import INDEX_PATH
from .files import atomic_write, normalize
from .indexer import IndexStats, index_repository


@dataclass
class Change:
    path: str
    status: str
    old_path: str | None = None


@dataclass
class SyncResult:
    changes: list[Change]
    affected_modules: list[str]
    suggested_memory_updates: list[str]
    stale_references: list[str]
    index: IndexStats

    def to_dict(self) -> dict:
        return {
            "changes": [asdict(item) for item in self.changes],
            "affected_modules": self.affected_modules,
            "suggested_memory_updates": self.suggested_memory_updates,
            "stale_references": self.stale_references,
            "index": self.index.to_dict(),
        }


def git_changes(repo: Path) -> list[Change]:
    if not shutil.which("git") or not (repo / ".git").exists():
        return []
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), "status", "--porcelain=v1", "-z", "--untracked-files=all"],
            capture_output=True, check=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    entries = result.stdout.split(b"\0")
    changes: list[Change] = []
    index = 0
    while index < len(entries):
        raw = entries[index]
        index += 1
        if not raw:
            continue
        text = raw.decode("utf-8", "surrogateescape")
        status, path = text[:2], normalize(text[3:])
        old_path = None
        if "R" in status or "C" in status:
            if index < len(entries) and entries[index]:
                old_path = normalize(entries[index].decode("utf-8", "surrogateescape"))
                index += 1
        changes.append(Change(path, status, old_path))
    return changes


def _stale_references(repo: Path) -> list[str]:
    references: list[str] = []
    memory_dir = repo / ".ai"
    pattern = re.compile(r"`([^`\n]+(?:/|\\)[^`\n]+|[^`\n]+\.[A-Za-z0-9]{1,8})`")
    for document in memory_dir.glob("*.md"):
        try:
            text = document.read_text(encoding="utf-8")
        except OSError:
            continue
        for value in pattern.findall(text):
            candidate = value.split(":", 1)[0].replace("\\", "/")
            if candidate.startswith(("http", "python ", "git ", "npm ")) or any(char in candidate for char in "*?<>|"):
                continue
            path = repo / candidate
            if not path.exists():
                references.append(f"{normalize(document.relative_to(repo))}: {candidate}")
    return sorted(set(references))


def _suggestions(changes: list[Change]) -> list[str]:
    suggestions = {"STATE.md", "HANDOFF.md"} if changes else set()
    for change in changes:
        lowered = change.path.casefold()
        if any(part in lowered for part in ("package.json", "pyproject.toml", "requirements", "cargo.toml", "go.mod")):
            suggestions.add("PROJECT.md")
            suggestions.add("DEPENDENCIES.json")
        if any(part in lowered for part in ("test", "spec", "pytest", "jest")):
            suggestions.add("TESTING.md")
        if change.status.strip() in {"A", "D", "R"} or "R" in change.status:
            suggestions.add("REPO_MAP.md")
        if any(part in lowered for part in ("api", "schema", "model", "service", "controller")):
            suggestions.add("ARCHITECTURE.md")
    return sorted(suggestions)


def sync_context(repo: Path) -> SyncResult:
    repo = repo.resolve()
    changes = git_changes(repo)
    stats = index_repository(repo)
    modules = sorted({change.path.split("/", 1)[0] for change in changes if change.path and not change.path.startswith(".ai/")})
    result = SyncResult(changes, modules, _suggestions(changes), _stale_references(repo), stats)
    cache_path = repo / ".ai" / "cache" / "last-sync.json"
    payload = {"synced_at": datetime.now(timezone.utc).isoformat(), **result.to_dict()}
    atomic_write(cache_path, json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return result


def render_sync(result: SyncResult) -> str:
    lines = [f"Changes: {len(result.changes)}", f"Affected modules: {', '.join(result.affected_modules) or 'none'}"]
    for item in result.changes:
        rename = f" (from {item.old_path})" if item.old_path else ""
        lines.append(f"  {item.status} {item.path}{rename}")
    lines.append("Suggested memory updates: " + (", ".join(result.suggested_memory_updates) or "none"))
    if result.stale_references:
        lines.append("Stale documentation references:")
        lines.extend(f"  - {item}" for item in result.stale_references)
    lines.append("Index: " + ", ".join(f"{key}={value}" for key, value in result.index.to_dict().items()))
    lines.append("Semantic documentation changes are suggestions only; no architectural claims were generated.")
    return "\n".join(lines)
