from __future__ import annotations

import json
import hashlib
import tempfile
import unittest
from pathlib import Path

from ai_repo_kit.constants import MANIFEST_PATH
from ai_repo_kit.install_ops import install, update


class UpdateTests(unittest.TestCase):
    def test_update_never_adopts_unowned_existing_agent_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            (target / "AGENTS.md").write_text("project-owned rules\n", encoding="utf-8")
            (target / "CLAUDE.md").write_text("project-owned claude rules\n", encoding="utf-8")
            install(target)
            result = update(target)
            self.assertEqual((target / "AGENTS.md").read_text(encoding="utf-8"), "project-owned rules\n")
            self.assertEqual((target / "CLAUDE.md").read_text(encoding="utf-8"), "project-owned claude rules\n")
            self.assertIn("AGENTS.md", result.conflicts)
            self.assertIn("CLAUDE.md", result.conflicts)

    def test_update_preserves_project_memory(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            install(target)
            memory = target / ".ai/PROJECT.md"
            memory.write_text("# Verified project\n", encoding="utf-8")
            result = update(target)
            self.assertEqual(memory.read_text(encoding="utf-8"), "# Verified project\n")
            self.assertIn(".ai/PROJECT.md", result.preserved)

    def test_modified_infrastructure_is_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            install(target)
            script = target / ".ai/scripts/index_repo.py"
            script.write_text("# local customization\n", encoding="utf-8")
            result = update(target)
            self.assertIn(".ai/scripts/index_repo.py", result.conflicts)
            self.assertEqual(script.read_text(encoding="utf-8"), "# local customization\n")

    def test_obsolete_owned_file_is_removed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            install(target)
            obsolete = target / ".ai/scripts/obsolete.py"
            obsolete.write_text("old\n", encoding="utf-8")
            digest = hashlib.sha256(obsolete.read_bytes()).hexdigest()
            manifest_path = target / MANIFEST_PATH
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["files"][".ai/scripts/obsolete.py"] = {"sha256": digest, "kind": "infrastructure"}
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            result = update(target)
            self.assertFalse(obsolete.exists())
            self.assertIn(".ai/scripts/obsolete.py", result.removed)

    def test_backup_keeps_previous_owned_infrastructure(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            install(target)
            script = target / ".ai/scripts/index_repo.py"
            previous_release = "# simulated previous release\n"
            script.write_text(previous_release, encoding="utf-8")
            manifest_path = target / MANIFEST_PATH
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["files"][".ai/scripts/index_repo.py"]["sha256"] = hashlib.sha256(script.read_bytes()).hexdigest()
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            result = update(target, backup=True)
            backups = list((target / ".ai/backups").glob("*/.ai/scripts/index_repo.py"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(encoding="utf-8"), previous_release)
            self.assertIn(".ai/scripts/index_repo.py", result.updated)


if __name__ == "__main__":
    unittest.main()
