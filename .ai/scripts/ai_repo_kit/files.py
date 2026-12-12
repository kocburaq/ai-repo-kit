from __future__ import annotations

import fnmatch
import hashlib
import os
import shutil
import subprocess
from pathlib import Path
from typing import Iterable

from .constants import SOURCE_EXTENSIONS


def normalize(path: Path | str) -> str:
    value = str(path).replace("\\", "/")
    while value.startswith("./"):
        value = value[2:]
    return value.lstrip("/")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def is_inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except (OSError, ValueError):
        return False


def matches_exclude(relative: str, patterns: Iterable[str]) -> bool:
    value = normalize(relative)
    parts = value.split("/")
    for raw in patterns:
        pattern = normalize(raw)
        if raw.endswith("/"):
            directory = pattern.rstrip("/")
            if value == directory or value.startswith(directory + "/") or directory in parts:
                return True
        elif fnmatch.fnmatch(value, pattern) or fnmatch.fnmatch(Path(value).name, pattern):
            return True
    return False


def _git_files(repo: Path, include_untracked: bool) -> list[str] | None:
    if not shutil.which("git") or not (repo / ".git").exists():
        return None
    args = ["git", "-C", str(repo), "ls-files", "-z", "--cached"]
    if include_untracked:
        args.extend(["--others", "--exclude-standard"])
    try:
        result = subprocess.run(args, check=True, capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return [item.decode("utf-8", "surrogateescape") for item in result.stdout.split(b"\0") if item]


def discover_files(repo: Path, excludes: Iterable[str], include_untracked: bool = True, prefer_git: bool = True) -> list[Path]:
    repo = repo.resolve()
    git_files = _git_files(repo, include_untracked) if prefer_git else None
    candidates = (repo / item for item in git_files) if git_files is not None else repo.rglob("*")
    result: list[Path] = []
    for path in candidates:
        try:
            relative = normalize(path.relative_to(repo))
            if matches_exclude(relative, excludes) or not path.is_file() or path.is_symlink():
                continue
            if not is_inside(path, repo):
                continue
            result.append(path)
        except (OSError, ValueError):
            continue
    return sorted(set(result), key=lambda p: normalize(p.relative_to(repo)))


def language_for(path: Path) -> str:
    return SOURCE_EXTENSIONS.get(path.suffix.lower(), "text")


def read_text_safely(path: Path, max_bytes: int) -> str | None:
    try:
        if path.stat().st_size > max_bytes:
            return None
        data = path.read_bytes()
        if b"\0" in data[:8192]:
            return None
        return data.decode("utf-8", errors="replace")
    except OSError:
        return None


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(content, encoding="utf-8", newline="\n")
    os.replace(temp, path)
