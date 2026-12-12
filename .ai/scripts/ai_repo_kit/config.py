from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .constants import DEFAULT_EXCLUDES

DEFAULT_CONFIG: dict[str, Any] = {
    "schema_version": 1,
    "max_file_bytes": 2_000_000,
    "exclude": DEFAULT_EXCLUDES,
    "memory_limits": {
        "STATE.md": 30000,
        "REPO_MAP.md": 50000,
        "HANDOFF.md": 30000,
    },
    "search": {
        "default_limit": 20,
        "default_max_files": 10,
        "default_max_lines": 240,
        "default_max_tokens": 4000,
        "context_lines": 3,
    },
    "index": {"include_untracked": True, "prefer_git": True},
}


class ConfigError(ValueError):
    pass


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config(repo: Path) -> dict[str, Any]:
    path = repo / ".ai" / "CONFIG.json"
    if not path.exists():
        return deep_merge(DEFAULT_CONFIG, {})
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"Invalid configuration at {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigError(f"Configuration must contain a JSON object: {path}")
    config = deep_merge(DEFAULT_CONFIG, raw)
    if not isinstance(config.get("exclude"), list) or not all(isinstance(x, str) for x in config["exclude"]):
        raise ConfigError("CONFIG.json field 'exclude' must be a list of strings")
    if not isinstance(config.get("max_file_bytes"), int) or config["max_file_bytes"] <= 0:
        raise ConfigError("CONFIG.json field 'max_file_bytes' must be a positive integer")
    return config
