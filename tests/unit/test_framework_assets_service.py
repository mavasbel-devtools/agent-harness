# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The guard service loads the marker once per call, then runs one use case."""

from __future__ import annotations

import unittest
from pathlib import Path
from typing import TYPE_CHECKING

from tests.fakes.filesystem import FakeFileSystem
from tools.framework_assets.service import GuardService

if TYPE_CHECKING:
    from tools.framework_assets.ports import GuardUseCases

ORIGINAL = "0682c5f2076f099c34cfdd15a9e063849ed437a49677e6fcc5b4198c76575be5"
NAME = "skills/workflow-planning/SKILL.md"
SOURCE = Path("/source")
TARGET = Path("/target")
MARKER = TARGET / ".agent-harness-installed"
MARKER_READS: list[tuple[object, ...]] = [("lstat", MARKER), ("lstat", MARKER)]


class GuardServiceTests(unittest.TestCase):
    """Each use case reads the marker first and uses its ownership rows."""

    def setUp(self) -> None:
        """Create a source with one skill file and an owning marker."""
        self.fs = FakeFileSystem()
        self.fs.add_file(SOURCE / NAME, b"original")
        self.fs.add_file(MARKER, (ORIGINAL + "  " + NAME + "\n").encode())
        self.guard: GuardUseCases = GuardService(self.fs)

    def test_check_reads_marker_then_preflights_without_writes(self) -> None:
        """Check never writes and rejects an owned file that changed."""
        self.fs.add_file(TARGET / NAME, b"original")
        self.guard.check(SOURCE, TARGET)
        self.assertEqual(self.fs.calls[:2], MARKER_READS)
        self.assertNotIn("mkdir", self.fs.methods())
        self.fs.nodes[TARGET / NAME].data = b"edit"
        with self.assertRaisesRegex(ValueError, "^changed or unknown reserved"):
            self.guard.check(SOURCE, TARGET)

    def test_reserve_preflights_then_creates_directories(self) -> None:
        """Reserve uses the marker's ownership, then creates what is missing."""
        self.guard.reserve(SOURCE, TARGET)
        self.assertEqual(self.fs.calls[:2], MARKER_READS)
        self.assertIn(str(TARGET / "skills/workflow-planning"), self.fs.names())
        self.fs.add_file(TARGET / "skills/workflow-planning/user-note")
        with self.assertRaisesRegex(ValueError, "^changed or unknown reserved"):
            self.guard.reserve(SOURCE, TARGET)

    def test_copy_publishes_with_marker_ownership(self) -> None:
        """Copy replaces only bytes the marker owns."""
        self.fs.add_file(TARGET / NAME, b"original")
        self.fs.nodes[SOURCE / NAME].data = b"new"
        self.guard.copy(SOURCE, TARGET, NAME)
        self.assertEqual(self.fs.calls[:2], MARKER_READS)
        self.assertEqual(self.fs.data(TARGET / NAME), b"new")
        with self.assertRaisesRegex(ValueError, "^changed reserved skill file"):
            self.guard.copy(SOURCE, TARGET, NAME)


if __name__ == "__main__":
    unittest.main()
