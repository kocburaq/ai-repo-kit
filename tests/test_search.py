from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ai_repo_kit.indexer import index_repository
from ai_repo_kit.search import find_context, render_text
from tests.helpers import installed_project


class SearchTests(unittest.TestCase):
    def _repo(self, root: Path) -> Path:
        repo = installed_project(root)
        (repo / "auth.py").write_text(
            "import hashlib\n\ndef authenticate_user(name: str) -> bool:\n    # authentication entry point\n    return bool(hashlib.sha256(name.encode()).digest())\n",
            encoding="utf-8",
        )
        tests = repo / "tests"
        tests.mkdir(exist_ok=True)
        (tests / "test_auth.py").write_text("from auth import authenticate_user\n\ndef test_auth():\n    assert authenticate_user('a')\n", encoding="utf-8")
        index_repository(repo)
        return repo

    def test_symbol_search_with_reason_and_test(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = self._repo(Path(temp))
            result = find_context(repo, "authenticate_user")
            match = next(item for item in result.matches if item.symbol == "authenticate_user")
            self.assertIn("symbol exactly matches query", match.reasons)
            self.assertIn("tests/test_auth.py", match.tests)

    def test_keyword_and_path_search(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = self._repo(Path(temp))
            keyword = find_context(repo, "authentication")
            self.assertTrue(any(item.path == "auth.py" for item in keyword.matches))
            path = find_context(repo, "auth.py")
            self.assertTrue(any("file path contains query" in item.reasons for item in path.matches))

    def test_output_limits_are_applied(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = self._repo(Path(temp))
            result = find_context(repo, "auth", limit=1, max_files=1, max_lines=2, max_tokens=20)
            self.assertLessEqual(len(result.matches), 1)
            self.assertLessEqual(result.returned_lines, 2)
            self.assertLessEqual(result.estimated_tokens, 20)

    def test_readable_output_discloses_estimate(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = self._repo(Path(temp))
            rendered = render_text(find_context(repo, "authenticate_user"))
            self.assertIn("Estimated as approximately", rendered)
            self.assertIn("Why:", rendered)


if __name__ == "__main__":
    unittest.main()
