from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path

from .constants import INDEX_PATH, MANIFEST_PATH, VERSION


@dataclass
class Check:
    name: str
    status: str
    detail: str
    remedy: str | None = None


def run_doctor(repo: Path) -> list[Check]:
    repo = repo.resolve()
    checks: list[Check] = []
    python_ok = sys.version_info >= (3, 10)
    checks.append(Check("Python", "ok" if python_ok else "error", sys.version.split()[0], None if python_ok else "Install Python 3.10 or newer."))
    for command, required in (("git", False), ("rg", False)):
        found = shutil.which(command)
        checks.append(Check(command, "ok" if found else "warning", found or "not found", None if found else f"Install {command}; the fallback remains usable."))
    tree_sitter = importlib.util.find_spec("tree_sitter_language_pack") is not None
    checks.append(Check("Tree-sitter language pack", "ok" if tree_sitter else "optional", "available" if tree_sitter else "not installed", None if tree_sitter else "Optional: pip install 'ai-repo-kit[tree-sitter]'"))
    writable = os.access(repo, os.W_OK) and os.access(repo / ".ai", os.W_OK)
    checks.append(Check("File permissions", "ok" if writable else "error", "writable" if writable else "not writable", None if writable else "Grant write access to the project and .ai directory."))
    index = repo / INDEX_PATH
    if index.exists():
        try:
            connection = sqlite3.connect(index)
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            connection.close()
            checks.append(Check("SQLite index", "ok" if integrity == "ok" else "error", integrity, "Re-run index_repo.py after removing the corrupt cache." if integrity != "ok" else None))
        except sqlite3.DatabaseError as exc:
            checks.append(Check("SQLite index", "error", str(exc), "Remove .ai/cache/index.sqlite3 and re-run index_repo.py."))
    else:
        checks.append(Check("SQLite index", "warning", "not created", "Run python .ai/scripts/index_repo.py"))
    manifest = repo / MANIFEST_PATH
    if manifest.exists():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            installed = str(data.get("kit_version", "unknown"))
            checks.append(Check("Kit version", "ok" if installed == VERSION else "warning", f"installed={installed}, scripts={VERSION}", "Run update.py from the desired kit release." if installed != VERSION else None))
        except (OSError, json.JSONDecodeError) as exc:
            checks.append(Check("Installation manifest", "error", str(exc), "Reinstall AI Repo Kit after backing up .ai project memory."))
    else:
        checks.append(Check("Installation manifest", "warning", "not found", "Run install.py from the AI Repo Kit checkout."))
    return checks


def render_doctor(checks: list[Check]) -> str:
    lines = ["AI Repo Kit doctor"]
    for check in checks:
        lines.append(f"  [{check.status}] {check.name}: {check.detail}")
        if check.remedy:
            lines.append(f"    remedy: {check.remedy}")
    return "\n".join(lines)
