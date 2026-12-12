from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ai_repo_kit.validation import validate_repository
from tests.helpers import installed_project


class ValidateTests(unittest.TestCase):
    def test_fresh_install_is_structurally_valid(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = installed_project(Path(temp))
            report = validate_repository(repo)
            self.assertTrue(report.ok)
            self.assertTrue(any("not bootstrapped" in item for item in report.warnings))

    def test_invalid_json_is_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = installed_project(Path(temp))
            (repo / ".ai/CONFIG.json").write_text("{invalid", encoding="utf-8")
            report = validate_repository(repo)
            self.assertFalse(report.ok)
            self.assertTrue(any("Invalid configuration" in item for item in report.errors))

    def test_missing_required_file_is_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = installed_project(Path(temp))
            (repo / ".ai/PROJECT.md").unlink()
            report = validate_repository(repo)
            self.assertFalse(report.ok)
            self.assertTrue(any("Required file missing" in item for item in report.errors))

    def test_memory_size_limit_is_warning(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            repo = installed_project(Path(temp))
            (repo / ".ai/STATE.md").write_text("x" * 31000, encoding="utf-8")
            report = validate_repository(repo)
            self.assertTrue(any("Memory limit exceeded" in item for item in report.warnings))


if __name__ == "__main__":
    unittest.main()
