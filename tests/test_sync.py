from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from ai_repo_kit.sync import git_changes, sync_context
from tests.helpers import installed_project


@unittest.skipUnless(shutil.which("git"), "Git is not installed")
class SyncTests(unittest.TestCase):
    def _git_repo(self, root: Path) -> Path:
        repo = installed_project(root)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "core.autocrlf", "false"], check=True)
        (repo / "service.py").write_text("def old():\n    return 1\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "initial"], check=True)
        return repo

    def test_staged_unstaged_and_untracked_changes(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = self._git_repo(Path(temp))
            (repo / "service.py").write_text("def changed():\n    return 2\n", encoding="utf-8")
            (repo / "new_test.py").write_text("def test_changed():\n    pass\n", encoding="utf-8")
            changes = git_changes(repo)
            status = {item.path: item.status for item in changes}
            self.assertIn("service.py", status)
            self.assertIn("new_test.py", status)
            self.assertEqual(status["new_test.py"], "??")

    def test_sync_updates_index_and_suggests_memory(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = self._git_repo(Path(temp))
            (repo / "api_service.py").write_text("def endpoint():\n    return {}\n", encoding="utf-8")
            result = sync_context(repo)
            self.assertGreater(result.index.added, 0)
            self.assertIn("ARCHITECTURE.md", result.suggested_memory_updates)
            self.assertTrue((repo / ".ai/cache/last-sync.json").exists())


if __name__ == "__main__":
    unittest.main()
