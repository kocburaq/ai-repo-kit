from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

from .config import ConfigError, load_config
from .constants import INDEX_PATH, REQUIRED_FILES
from .files import normalize


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    checks: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def render(self) -> str:
        lines = [f"Validation: {'PASS' if self.ok else 'FAIL'}"]
        lines.extend(f"  [ok] {item}" for item in self.checks)
        lines.extend(f"  [warning] {item}" for item in self.warnings)
        lines.extend(f"  [error] {item}" for item in self.errors)
        return "\n".join(lines)


SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"(?i)(?:api[_-]?key|secret|password|token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-/.+=]{16,}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]


def _check_references(repo: Path, report: ValidationReport) -> None:
    pattern = re.compile(r"`([^`\n]+(?:/|\\)[^`\n]+)`")
    missing: set[str] = set()
    for document in (repo / ".ai").glob("*.md"):
        try:
            text = document.read_text(encoding="utf-8")
        except OSError:
            continue
        for value in pattern.findall(text):
            candidate = value.split(":", 1)[0].replace("\\", "/")
            if candidate.startswith(("http", "python ", "git ", "npm ")) or any(char in candidate for char in "*?<>|"):
                continue
            if not (repo / candidate).exists():
                missing.add(f"{normalize(document.relative_to(repo))} -> {candidate}")
    report.warnings.extend(f"Invalid file reference: {item}" for item in sorted(missing))


def _check_index(repo: Path, report: ValidationReport) -> None:
    path = repo / INDEX_PATH
    if not path.exists():
        report.warnings.append("Index does not exist; run index_repo.py")
        return
    try:
        connection = sqlite3.connect(path)
        rows = list(connection.execute("SELECT path,size,mtime_ns FROM files"))
        stale = 0
        for relative, size, mtime_ns in rows:
            source = repo / relative
            if not source.exists():
                stale += 1
                continue
            stat = source.stat()
            if stat.st_size != size or stat.st_mtime_ns != mtime_ns:
                stale += 1
        connection.close()
        if stale:
            report.warnings.append(f"Index contains {stale} stale file record(s)")
        else:
            report.checks.append(f"Index is current for {len(rows)} indexed file(s)")
    except (OSError, sqlite3.DatabaseError) as exc:
        report.errors.append(f"Index database is invalid: {exc}")


def validate_repository(repo: Path) -> ValidationReport:
    repo = repo.resolve()
    report = ValidationReport()
    missing = sorted(relative for relative in REQUIRED_FILES if not (repo / relative).is_file())
    if missing:
        report.errors.extend(f"Required file missing: {item}" for item in missing)
    else:
        report.checks.append("All required infrastructure files exist")
    try:
        config = load_config(repo)
        report.checks.append("CONFIG.json is valid")
    except ConfigError as exc:
        report.errors.append(str(exc))
        config = None
    for path in (repo / ".ai").glob("*.json"):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            report.errors.append(f"Invalid JSON {normalize(path.relative_to(repo))}: {exc}")
    if config:
        for filename, limit in config.get("memory_limits", {}).items():
            path = repo / ".ai" / filename
            if path.exists() and path.stat().st_size > int(limit):
                report.warnings.append(f"Memory limit exceeded: .ai/{filename} ({path.stat().st_size} > {limit} bytes)")
    for path in (repo / ".ai").glob("*.md"):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if any(pattern.search(text) for pattern in SECRET_PATTERNS):
            report.errors.append(f"Possible secret in {normalize(path.relative_to(repo))}")
        if "<!-- FILL DURING BOOTSTRAP -->" in text:
            report.warnings.append(f"Project memory not bootstrapped: {normalize(path.relative_to(repo))}")
    _check_references(repo, report)
    _check_index(repo, report)
    return report
