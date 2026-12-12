from __future__ import annotations

import json
import shutil
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .constants import MANIFEST_PATH, MEMORY_FILES, PACKAGE_ROOT, TEMPLATE_ROOT, VERSION
from .files import atomic_write, normalize, sha256_file


@dataclass
class OperationResult:
    action: str
    target: Path
    created: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    preserved: list[str] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    dry_run: bool = False

    @property
    def ok(self) -> bool:
        return not self.warnings

    def render(self) -> str:
        heading = f"AI Repo Kit {self.action} {'plan' if self.dry_run else 'result'} for {self.target}"
        lines = [heading]
        for label, values in (
            ("created", self.created), ("updated", self.updated), ("removed", self.removed),
            ("preserved", self.preserved), ("conflicts", self.conflicts), ("warnings", self.warnings),
        ):
            if values:
                lines.append(f"  {label}: {len(values)}")
                lines.extend(f"    - {item}" for item in values)
        if len(lines) == 1:
            lines.append("  no changes")
        return "\n".join(lines)


def _validate_target(target: Path) -> Path:
    target = target.expanduser().resolve()
    if not target.exists():
        raise FileNotFoundError(f"Target does not exist: {target}")
    if not target.is_dir():
        raise NotADirectoryError(f"Target is not a directory: {target}")
    return target


def _template_files() -> Iterable[tuple[Path, str, str]]:
    for source in sorted(TEMPLATE_ROOT.rglob("*")):
        if source.is_file() and "__pycache__" not in source.parts and source.suffix != ".pyc":
            relative = normalize(source.relative_to(TEMPLATE_ROOT))
            kind = "memory" if relative in MEMORY_FILES or relative.startswith((".ai/modules/", ".ai/archive/")) else "infrastructure"
            yield source, relative, kind
    for source in sorted(PACKAGE_ROOT.rglob("*.py")):
        if "__pycache__" in source.parts:
            continue
        relative = normalize(Path(".ai/scripts/ai_repo_kit") / source.relative_to(PACKAGE_ROOT))
        yield source, relative, "infrastructure"


def _load_manifest(target: Path) -> dict:
    path = target / MANIFEST_PATH
    if not path.exists():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _backup(path: Path, target: Path) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    relative = path.relative_to(target)
    destination = target / ".ai" / "backups" / stamp / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, destination)
    return normalize(destination.relative_to(target))


def _write_manifest(target: Path, files: dict[str, dict], dry_run: bool) -> None:
    if dry_run:
        return
    data = {
        "schema_version": 1,
        "kit_version": VERSION,
        "installed_at": datetime.now(timezone.utc).isoformat(),
        "python": sys.version.split()[0],
        "files": files,
    }
    atomic_write(target / MANIFEST_PATH, json.dumps(data, indent=2, sort_keys=True) + "\n")


def install(target: Path, *, dry_run: bool = False, backup: bool = False) -> OperationResult:
    target = _validate_target(target)
    result = OperationResult("installation", target, dry_run=dry_run)
    previous = _load_manifest(target)
    previous_files = previous.get("files", {}) if isinstance(previous.get("files"), dict) else {}
    manifest_files = dict(previous_files)

    for source, relative, kind in _template_files():
        destination = target / relative
        source_hash = sha256_file(source)
        if destination.exists():
            if (kind == "memory" or relative in {"AGENTS.md", "CLAUDE.md"}) and relative not in previous_files:
                result.conflicts.append(relative)
                continue
            current_hash = sha256_file(destination)
            if current_hash == source_hash:
                manifest_files[relative] = {"sha256": current_hash, "kind": kind}
                result.preserved.append(relative)
                continue
            # Existing memory and top-level agent instructions always belong to the target project.
            if kind == "memory" or relative in {"AGENTS.md", "CLAUDE.md"}:
                result.conflicts.append(relative)
                continue
            old_hash = previous_files.get(relative, {}).get("sha256")
            if old_hash and old_hash != current_hash:
                result.conflicts.append(relative)
                continue
            if backup and not dry_run:
                _backup(destination, target)
            if not dry_run:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
            result.updated.append(relative)
        else:
            if not dry_run:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
            result.created.append(relative)
        manifest_files[relative] = {"sha256": source_hash, "kind": kind}

    _write_manifest(target, manifest_files, dry_run)
    if not dry_run:
        result.created.append(MANIFEST_PATH) if not previous else result.updated.append(MANIFEST_PATH)
    return result


def update(target: Path, *, dry_run: bool = False, backup: bool = False) -> OperationResult:
    target = _validate_target(target)
    manifest = _load_manifest(target)
    result = OperationResult("update", target, dry_run=dry_run)
    if not manifest:
        result.warnings.append("No installation manifest found; run install.py first")
        return result
    old_files = manifest.get("files", {}) if isinstance(manifest.get("files"), dict) else {}
    new_files: dict[str, dict] = dict(old_files)
    expected = {relative: (source, kind) for source, relative, kind in _template_files()}

    for relative, (source, kind) in expected.items():
        destination = target / relative
        new_hash = sha256_file(source)
        if kind == "memory":
            result.preserved.append(relative)
            continue
        if destination.exists():
            if relative not in old_files:
                result.conflicts.append(relative)
                continue
            current_hash = sha256_file(destination)
            old_hash = old_files.get(relative, {}).get("sha256")
            if current_hash == new_hash:
                result.preserved.append(relative)
            elif old_hash and current_hash != old_hash:
                result.conflicts.append(relative)
                continue
            else:
                if backup and not dry_run:
                    _backup(destination, target)
                if not dry_run:
                    shutil.copy2(source, destination)
                result.updated.append(relative)
        else:
            if not dry_run:
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
            result.created.append(relative)
        new_files[relative] = {"sha256": new_hash, "kind": kind}

    # Remove obsolete infrastructure only when it was not modified by the user.
    for relative, metadata in old_files.items():
        if relative in expected or metadata.get("kind") == "memory":
            continue
        destination = target / relative
        if not destination.exists():
            new_files.pop(relative, None)
        elif sha256_file(destination) == metadata.get("sha256"):
            if not dry_run:
                destination.unlink()
            new_files.pop(relative, None)
            result.removed.append(relative)
        else:
            result.conflicts.append(relative)

    _write_manifest(target, new_files, dry_run)
    if not dry_run:
        result.updated.append(MANIFEST_PATH)
    return result


def uninstall(target: Path, *, dry_run: bool = False, purge_memory: bool = False) -> OperationResult:
    target = _validate_target(target)
    manifest = _load_manifest(target)
    result = OperationResult("uninstallation", target, dry_run=dry_run)
    files = manifest.get("files", {}) if isinstance(manifest.get("files"), dict) else {}
    if not files:
        result.warnings.append("No valid installation manifest found; nothing was removed")
        return result

    for relative, metadata in sorted(files.items(), reverse=True):
        destination = target / relative
        kind = metadata.get("kind")
        if kind == "memory" and not purge_memory:
            result.preserved.append(relative)
            continue
        if not destination.exists():
            continue
        current_hash = sha256_file(destination)
        if current_hash != metadata.get("sha256") and not (kind == "memory" and purge_memory):
            result.conflicts.append(relative)
            continue
        if not dry_run:
            destination.unlink()
        result.removed.append(relative)

    manifest_path = target / MANIFEST_PATH
    if manifest_path.exists() and not dry_run:
        manifest_path.unlink()
    result.removed.append(MANIFEST_PATH)
    if not dry_run:
        for directory in sorted((target / ".ai").rglob("*"), reverse=True):
            if directory.is_dir():
                try:
                    directory.rmdir()
                except OSError:
                    pass
        try:
            (target / ".ai").rmdir()
        except OSError:
            pass
    return result
