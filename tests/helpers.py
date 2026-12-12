from __future__ import annotations

import json
from pathlib import Path

from ai_repo_kit.install_ops import install


def installed_project(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    result = install(root)
    assert not result.warnings
    return root


def write_config(repo: Path, **changes) -> None:
    path = repo / ".ai" / "CONFIG.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(changes)
    path.write_text(json.dumps(data), encoding="utf-8")
