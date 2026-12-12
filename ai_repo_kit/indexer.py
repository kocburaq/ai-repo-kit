from __future__ import annotations

import ast
import hashlib
import json
import re
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .config import load_config
from .constants import INDEX_PATH
from .files import discover_files, language_for, normalize, read_text_safely, sha256_file

SCHEMA_VERSION = 1


@dataclass(frozen=True)
class Symbol:
    name: str
    kind: str
    start_line: int
    end_line: int
    parent: str | None = None


@dataclass
class IndexStats:
    scanned: int = 0
    added: int = 0
    updated: int = 0
    unchanged: int = 0
    deleted: int = 0
    moved: int = 0
    skipped: int = 0
    errors: int = 0

    def to_dict(self) -> dict[str, int]:
        return asdict(self)


def connect_index(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY,
            path TEXT NOT NULL UNIQUE,
            language TEXT NOT NULL,
            size INTEGER NOT NULL,
            mtime_ns INTEGER NOT NULL,
            sha256 TEXT NOT NULL,
            line_count INTEGER NOT NULL,
            indexed_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS symbols (
            id INTEGER PRIMARY KEY,
            file_id INTEGER NOT NULL REFERENCES files(id) ON DELETE CASCADE,
            name TEXT NOT NULL,
            kind TEXT NOT NULL,
            start_line INTEGER NOT NULL,
            end_line INTEGER NOT NULL,
            parent TEXT
        );
        CREATE INDEX IF NOT EXISTS symbols_name_idx ON symbols(name);
        CREATE TABLE IF NOT EXISTS imports (
            id INTEGER PRIMARY KEY,
            file_id INTEGER NOT NULL REFERENCES files(id) ON DELETE CASCADE,
            value TEXT NOT NULL,
            confidence TEXT NOT NULL DEFAULT 'static'
        );
        CREATE INDEX IF NOT EXISTS imports_value_idx ON imports(value);
        CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """
    )
    connection.execute("INSERT OR REPLACE INTO metadata(key, value) VALUES('schema_version', ?)", (str(SCHEMA_VERSION),))
    return connection


def _python_parse(text: str) -> tuple[list[Symbol], list[str]]:
    tree = ast.parse(text)
    symbols: list[Symbol] = []
    imports: list[str] = []

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.parents: list[str] = []

        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            symbols.append(Symbol(node.name, "class", node.lineno, getattr(node, "end_lineno", node.lineno), self.parents[-1] if self.parents else None))
            self.parents.append(node.name)
            self.generic_visit(node)
            self.parents.pop()

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            kind = "method" if self.parents else "function"
            symbols.append(Symbol(node.name, kind, node.lineno, getattr(node, "end_lineno", node.lineno), self.parents[-1] if self.parents else None))
            self.parents.append(node.name)
            self.generic_visit(node)
            self.parents.pop()

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_Import(self, node: ast.Import) -> None:
            imports.extend(alias.name for alias in node.names)

        def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
            prefix = "." * node.level + (node.module or "")
            imports.append(prefix)

    Visitor().visit(tree)
    return symbols, sorted(set(item for item in imports if item))


TREE_SITTER_TYPES = {
    "function_definition": "function", "function_declaration": "function",
    "method_definition": "method", "method_declaration": "method",
    "class_definition": "class", "class_declaration": "class",
    "struct_item": "class", "impl_item": "class", "type_declaration": "class",
}


def _tree_sitter_parse(text: str, language: str) -> tuple[list[Symbol], list[str]] | None:
    try:
        from tree_sitter_language_pack import get_parser  # type: ignore[import-not-found]

        parser = get_parser(language)
        tree = parser.parse(text.encode("utf-8"))
    except (ImportError, LookupError, RuntimeError, TypeError, AttributeError):
        return None
    symbols: list[Symbol] = []
    stack = [tree.root_node]
    while stack:
        node = stack.pop()
        kind = TREE_SITTER_TYPES.get(node.type)
        if kind:
            name_node = node.child_by_field_name("name")
            if name_node:
                name = text.encode("utf-8")[name_node.start_byte:name_node.end_byte].decode("utf-8", "replace")
                symbols.append(Symbol(name, kind, node.start_point[0] + 1, node.end_point[0] + 1))
        stack.extend(reversed(node.children))
    return symbols, _regex_imports(text, language)


SYMBOL_PATTERNS: dict[str, list[tuple[str, re.Pattern[str]]]] = {
    "javascript": [
        ("class", re.compile(r"^\s*(?:export\s+)?class\s+([A-Za-z_$][\w$]*)")),
        ("function", re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)")),
        ("function", re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\(")),
    ],
    "typescript": [],
    "java": [("class", re.compile(r"\b(?:class|interface|enum|record)\s+(\w+)")), ("method", re.compile(r"^\s*(?:public|protected|private|static|final|abstract|synchronized|native|\s)+[\w<>, ?\[\]]+\s+(\w+)\s*\("))],
    "go": [("function", re.compile(r"^\s*func\s+(?:\([^)]*\)\s*)?(\w+)\s*\(")), ("class", re.compile(r"^\s*type\s+(\w+)\s+struct\b"))],
    "rust": [("function", re.compile(r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?fn\s+(\w+)")), ("class", re.compile(r"^\s*(?:pub\s+)?(?:struct|enum|trait)\s+(\w+)"))],
    "c": [("function", re.compile(r"^\s*[\w*\s]+\s+(\w+)\s*\([^;]*\)\s*\{")), ("class", re.compile(r"^\s*(?:typedef\s+)?struct\s+(\w+)"))],
    "cpp": [("function", re.compile(r"^\s*[\w:*&<>~\s]+\s+(\w+(?:::\w+)*)\s*\([^;]*\)\s*(?:const\s*)?\{")), ("class", re.compile(r"^\s*(?:class|struct)\s+(\w+)"))],
}
SYMBOL_PATTERNS["typescript"] = SYMBOL_PATTERNS["javascript"] + [("class", re.compile(r"^\s*(?:export\s+)?interface\s+(\w+)"))]


def _regex_imports(text: str, language: str) -> list[str]:
    patterns = {
        "javascript": r"(?:from\s+|require\s*\(\s*)['\"]([^'\"]+)",
        "typescript": r"(?:from\s+|require\s*\(\s*)['\"]([^'\"]+)",
        "java": r"^\s*import\s+(?:static\s+)?([\w.]+)",
        "go": r"^\s*import\s+(?:\w+\s+)?[\"]([^\"]+)",
        "rust": r"^\s*(?:use|extern\s+crate)\s+([^;]+)",
        "c": r"^\s*#\s*include\s*[<\"]([^>\"]+)",
        "cpp": r"^\s*#\s*include\s*[<\"]([^>\"]+)",
    }
    pattern = patterns.get(language)
    return sorted(set(re.findall(pattern, text, re.MULTILINE))) if pattern else []


def _fallback_parse(text: str, language: str) -> tuple[list[Symbol], list[str]]:
    symbols: list[Symbol] = []
    for line_number, line in enumerate(text.splitlines(), 1):
        for kind, pattern in SYMBOL_PATTERNS.get(language, []):
            match = pattern.search(line)
            if match:
                symbols.append(Symbol(match.group(1), kind, line_number, line_number))
                break
    return symbols, _regex_imports(text, language)


def parse_source(text: str, language: str) -> tuple[list[Symbol], list[str]]:
    if language == "python":
        try:
            return _python_parse(text)
        except SyntaxError:
            return _fallback_parse(text, language)
    parsed = _tree_sitter_parse(text, language)
    return parsed if parsed is not None else _fallback_parse(text, language)


def _replace_file(connection: sqlite3.Connection, relative: str, path: Path, text: str, digest: str) -> None:
    stat = path.stat()
    language = language_for(path)
    symbols, imports = parse_source(text, language)
    timestamp = datetime.now(timezone.utc).isoformat()
    row = connection.execute("SELECT id FROM files WHERE path = ?", (relative,)).fetchone()
    if row:
        file_id = int(row["id"])
        connection.execute("DELETE FROM symbols WHERE file_id = ?", (file_id,))
        connection.execute("DELETE FROM imports WHERE file_id = ?", (file_id,))
        connection.execute(
            "UPDATE files SET language=?, size=?, mtime_ns=?, sha256=?, line_count=?, indexed_at=? WHERE id=?",
            (language, stat.st_size, stat.st_mtime_ns, digest, len(text.splitlines()), timestamp, file_id),
        )
    else:
        cursor = connection.execute(
            "INSERT INTO files(path, language, size, mtime_ns, sha256, line_count, indexed_at) VALUES(?,?,?,?,?,?,?)",
            (relative, language, stat.st_size, stat.st_mtime_ns, digest, len(text.splitlines()), timestamp),
        )
        file_id = int(cursor.lastrowid)
    connection.executemany(
        "INSERT INTO symbols(file_id,name,kind,start_line,end_line,parent) VALUES(?,?,?,?,?,?)",
        [(file_id, item.name, item.kind, item.start_line, item.end_line, item.parent) for item in symbols],
    )
    connection.executemany(
        "INSERT INTO imports(file_id,value,confidence) VALUES(?,?, 'static')",
        [(file_id, item) for item in imports],
    )


def index_repository(repo: Path, *, index_path: Path | None = None) -> IndexStats:
    repo = repo.resolve()
    config = load_config(repo)
    index_path = index_path or repo / INDEX_PATH
    connection = connect_index(index_path)
    stats = IndexStats()
    try:
        existing = {row["path"]: row for row in connection.execute("SELECT * FROM files")}
        paths = discover_files(
            repo, config["exclude"],
            include_untracked=bool(config["index"].get("include_untracked", True)),
            prefer_git=bool(config["index"].get("prefer_git", True)),
        )
        current = {normalize(path.relative_to(repo)): path for path in paths}
        stats.scanned = len(current)
        deleted_paths = set(existing) - set(current)
        new_paths = set(current) - set(existing)

        # A matching content hash turns one deletion + addition into a move.
        deleted_by_hash: dict[str, list[str]] = {}
        for relative in deleted_paths:
            deleted_by_hash.setdefault(existing[relative]["sha256"], []).append(relative)
        moved_new: set[str] = set()
        moved_old: set[str] = set()
        for relative in new_paths:
            path = current[relative]
            try:
                digest = sha256_file(path)
            except OSError:
                continue
            candidates = deleted_by_hash.get(digest)
            if candidates:
                old = candidates.pop()
                stat = path.stat()
                connection.execute(
                    "UPDATE files SET path=?, size=?, mtime_ns=?, indexed_at=? WHERE path=?",
                    (relative, stat.st_size, stat.st_mtime_ns, datetime.now(timezone.utc).isoformat(), old),
                )
                moved_new.add(relative)
                moved_old.add(old)
                stats.moved += 1

        for relative in deleted_paths - moved_old:
            connection.execute("DELETE FROM files WHERE path = ?", (relative,))
            stats.deleted += 1

        for relative, path in current.items():
            if relative in moved_new:
                continue
            row = existing.get(relative)
            try:
                stat = path.stat()
                if row and row["size"] == stat.st_size and row["mtime_ns"] == stat.st_mtime_ns:
                    stats.unchanged += 1
                    continue
                text = read_text_safely(path, int(config["max_file_bytes"]))
                if text is None:
                    if row:
                        connection.execute("DELETE FROM files WHERE path = ?", (relative,))
                    stats.skipped += 1
                    continue
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                if row and row["sha256"] == digest:
                    connection.execute("UPDATE files SET size=?, mtime_ns=? WHERE path=?", (stat.st_size, stat.st_mtime_ns, relative))
                    stats.unchanged += 1
                    continue
                _replace_file(connection, relative, path, text, digest)
                if row:
                    stats.updated += 1
                else:
                    stats.added += 1
            except (OSError, sqlite3.DatabaseError, UnicodeError):
                stats.errors += 1
        connection.execute("INSERT OR REPLACE INTO metadata(key,value) VALUES('last_indexed_at', ?)", (datetime.now(timezone.utc).isoformat(),))
        connection.execute("INSERT OR REPLACE INTO metadata(key,value) VALUES('last_stats', ?)", (json.dumps(stats.to_dict(), sort_keys=True),))
        connection.commit()
        return stats
    finally:
        connection.close()
