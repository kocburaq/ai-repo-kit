from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from ai_repo_kit.constants import INDEX_PATH
from ai_repo_kit.indexer import index_repository
from ai_repo_kit.validation import validate_repository
from tests.helpers import installed_project, write_config


class SecurityTests(unittest.TestCase):
    def test_custom_exclude_is_honored(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = installed_project(Path(temp))
            write_config(repo, exclude=["private/"])
            private = repo / "private"
            private.mkdir()
            (private / "secret.py").write_text("SECRET = 'not indexed'\n", encoding="utf-8")
            (repo / "public.py").write_text("PUBLIC = True\n", encoding="utf-8")
            index_repository(repo)
            connection = sqlite3.connect(repo / INDEX_PATH)
            paths = {row[0] for row in connection.execute("SELECT path FROM files")}
            connection.close()
            self.assertIn("public.py", paths)
            self.assertNotIn("private/secret.py", paths)

    def test_possible_secret_in_memory_is_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = installed_project(Path(temp))
            (repo / ".ai/STATE.md").write_text("api_key = 'abcdefghijklmnopqrstuvwxyz123456'\n", encoding="utf-8")
            report = validate_repository(repo)
            self.assertTrue(any("Possible secret" in item for item in report.errors))

    def test_symlink_outside_repo_is_not_indexed(self) -> None:
        with tempfile.TemporaryDirectory() as temp, tempfile.TemporaryDirectory() as outside_temp:
            repo = installed_project(Path(temp))
            outside = Path(outside_temp) / "outside.py"
            outside.write_text("def outside(): pass\n", encoding="utf-8")
            link = repo / "linked.py"
            try:
                link.symlink_to(outside)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks are unavailable without platform privileges")
            index_repository(repo)
            connection = sqlite3.connect(repo / INDEX_PATH)
            paths = {row[0] for row in connection.execute("SELECT path FROM files")}
            connection.close()
            self.assertNotIn("linked.py", paths)

    def test_large_file_limit(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = installed_project(Path(temp))
            write_config(repo, max_file_bytes=20)
            (repo / "large.py").write_text("x = '" + "a" * 100 + "'\n", encoding="utf-8")
            stats = index_repository(repo)
            self.assertGreater(stats.skipped, 0)


if __name__ == "__main__":
    unittest.main()
