from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from ai_repo_kit.constants import MANIFEST_PATH
from ai_repo_kit.install_ops import install


class InstallTests(unittest.TestCase):
    def test_install_empty_project(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            result = install(target)
            self.assertTrue((target / "AGENTS.md").is_file())
            self.assertTrue((target / ".ai/scripts/index_repo.py").is_file())
            self.assertTrue((target / ".ai/scripts/ai_repo_kit/indexer.py").is_file())
            manifest = json.loads((target / MANIFEST_PATH).read_text(encoding="utf-8"))
            self.assertEqual(manifest["kit_version"], "0.1.0")
            self.assertFalse(result.warnings)

    def test_existing_source_and_agent_files_are_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            (target / "app.py").write_text("print('keep')\n", encoding="utf-8")
            (target / "AGENTS.md").write_text("project rules\n", encoding="utf-8")
            result = install(target)
            self.assertEqual((target / "app.py").read_text(encoding="utf-8"), "print('keep')\n")
            self.assertEqual((target / "AGENTS.md").read_text(encoding="utf-8"), "project rules\n")
            self.assertIn("AGENTS.md", result.conflicts)

    def test_reinstall_preserves_filled_memory(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            install(target)
            state = target / ".ai/STATE.md"
            state.write_text("# Real state\n", encoding="utf-8")
            result = install(target)
            self.assertEqual(state.read_text(encoding="utf-8"), "# Real state\n")
            self.assertIn(".ai/STATE.md", result.conflicts)

    def test_dry_run_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            result = install(target, dry_run=True)
            self.assertFalse((target / ".ai").exists())
            self.assertTrue(result.created)

    def test_spaces_and_turkish_characters(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "Türkçe proje alanı"
            target.mkdir()
            install(target)
            self.assertTrue((target / ".ai/PROJECT.md").exists())

    def test_missing_target_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(FileNotFoundError):
                install(Path(temp) / "missing")


if __name__ == "__main__":
    unittest.main()
