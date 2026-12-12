from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from ai_repo_kit.constants import INDEX_PATH
from ai_repo_kit.indexer import index_repository
from tests.helpers import installed_project


class IndexTests(unittest.TestCase):
    def test_indexes_python_symbols_and_imports(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = installed_project(Path(temp))
            (repo / "app.py").write_text("import json\n\nclass Service:\n    def run(self):\n        return json.dumps({})\n", encoding="utf-8")
            stats = index_repository(repo)
            self.assertGreater(stats.added, 0)
            connection = sqlite3.connect(repo / INDEX_PATH)
            names = {row[0] for row in connection.execute("SELECT name FROM symbols")}
            imports = {row[0] for row in connection.execute("SELECT value FROM imports")}
            connection.close()
            self.assertIn("Service", names)
            self.assertIn("run", names)
            self.assertIn("json", imports)

    def test_incremental_indexing_and_update(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = installed_project(Path(temp))
            source = repo / "app.py"
            source.write_text("def first():\n    pass\n", encoding="utf-8")
            index_repository(repo)
            second = index_repository(repo)
            self.assertEqual(second.updated, 0)
            self.assertGreater(second.unchanged, 0)
            source.write_text("def second():\n    return 2\n", encoding="utf-8")
            third = index_repository(repo)
            self.assertEqual(third.updated, 1)

    def test_deleted_file_record_is_removed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = installed_project(Path(temp))
            source = repo / "gone.py"
            source.write_text("x = 1\n", encoding="utf-8")
            index_repository(repo)
            source.unlink()
            stats = index_repository(repo)
            self.assertEqual(stats.deleted, 1)

    def test_move_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = installed_project(Path(temp))
            source = repo / "old.py"
            source.write_text("def moved():\n    return True\n", encoding="utf-8")
            index_repository(repo)
            source.rename(repo / "new.py")
            stats = index_repository(repo)
            self.assertEqual(stats.moved, 1)

    def test_secret_and_large_files_are_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = installed_project(Path(temp))
            (repo / ".env").write_text("TOKEN=secret\n", encoding="utf-8")
            (repo / "model.bin").write_bytes(b"x" * 100)
            index_repository(repo)
            connection = sqlite3.connect(repo / INDEX_PATH)
            paths = {row[0] for row in connection.execute("SELECT path FROM files")}
            connection.close()
            self.assertNotIn(".env", paths)
            self.assertNotIn("model.bin", paths)

    def test_javascript_fallback_symbols(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = installed_project(Path(temp))
            (repo / "service.js").write_text("export class ApiClient {}\nexport function fetchHealth() { return true; }\n", encoding="utf-8")
            index_repository(repo)
            connection = sqlite3.connect(repo / INDEX_PATH)
            names = {row[0] for row in connection.execute("SELECT name FROM symbols")}
            connection.close()
            self.assertIn("ApiClient", names)
            self.assertIn("fetchHealth", names)


if __name__ == "__main__":
    unittest.main()
