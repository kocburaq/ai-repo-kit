from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ai_repo_kit.install_ops import install, uninstall


class UninstallTests(unittest.TestCase):
    def test_uninstall_preserves_source_and_memory(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            (target / "app.py").write_text("value = 1\n", encoding="utf-8")
            install(target)
            state = target / ".ai/STATE.md"
            state.write_text("# User state\n", encoding="utf-8")
            result = uninstall(target)
            self.assertTrue((target / "app.py").exists())
            self.assertTrue(state.exists())
            self.assertFalse((target / ".ai/scripts/index_repo.py").exists())
            self.assertIn(".ai/STATE.md", result.preserved)

    def test_modified_infrastructure_is_not_deleted(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            install(target)
            script = target / ".ai/scripts/doctor.py"
            script.write_text("# customized\n", encoding="utf-8")
            result = uninstall(target)
            self.assertTrue(script.exists())
            self.assertIn(".ai/scripts/doctor.py", result.conflicts)

    def test_purge_memory_removes_memory(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            install(target)
            uninstall(target, purge_memory=True)
            self.assertFalse((target / ".ai/PROJECT.md").exists())


if __name__ == "__main__":
    unittest.main()
