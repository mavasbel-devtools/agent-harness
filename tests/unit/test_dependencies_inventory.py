# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Canonical paths, separated destinations and tree inventories."""

import unittest
from pathlib import Path

from tests.fakes.dependencies_filesystem import DependencyFileSystem
from tools.dependencies import inventory
from tools.dependencies.model import DependencyError

CONFIG = Path("/config")
ROOT = CONFIG / ".agent-harness-dependencies"
TREE = Path("/tree")
CONTENTS = "d1b2a59fbea7e20077af9f91b27e95e865061b270be03ff539ab3b73587882e8"


def same(test: unittest.TestCase, actual: object, expected: object) -> None:
    """Compare two values."""
    test.assertEqual(actual, expected)


class PathTests(unittest.TestCase):
    """Absolute canonical paths and separate destinations."""

    def setUp(self) -> None:
        """Create the configuration directory."""
        self.fs = DependencyFileSystem()
        self.fs.add_dir(CONFIG)

    def test_relative_paths_are_rejected(self) -> None:
        """A relative path is never accepted.

        Scenario: dependency-provisioning/print-drawio-command/unit/negative
        """
        with self.assertRaisesRegex(
            DependencyError, "^use an absolute, canonical path without symlinks$"
        ):
            inventory.absolute_path(self.fs, "relative")
        same(self, self.fs.calls, [])

    def test_canonical_paths_and_separate_destinations(self) -> None:
        """Accept separate canonical paths; reject aliases, overlaps and links."""
        self.assertEqual(
            inventory.locations(self.fs, "/config", "/skill"),
            (CONFIG, ROOT, Path("/skill")),
        )
        self.assertEqual(
            inventory.absolute_path(self.fs, "/missing/x"), Path("/missing/x")
        )
        self.fs.add_link(Path("/alias"), "/config")
        self.fs.add_link(Path("/zlink"), "/config")
        for alias in ("/alias", "/zlink"):
            with (
                self.subTest(alias=alias),
                self.assertRaisesRegex(DependencyError, "canonical"),
            ):
                inventory.absolute_path(self.fs, alias)
        with self.assertRaisesRegex(DependencyError, "canonical"):
            inventory.locations(self.fs, "/config", "/alias/skill")
        with self.assertRaisesRegex(
            DependencyError, "^OpenCode configuration directory does not exist$"
        ):
            inventory.locations(self.fs, "/missing", "/skill")
        separate = "^dependency and skill destinations must be separate directories$"
        for skill in ("/config", "/", str(ROOT), str(ROOT / "nested")):
            with (
                self.subTest(skill=skill),
                self.assertRaisesRegex(DependencyError, separate),
            ):
                inventory.locations(self.fs, "/config", skill)
        for skill in ("/config/skill", "/a/skill", "/config/.agent-harness"):
            with self.subTest(skill=skill):
                self.assertEqual(
                    inventory.locations(self.fs, "/config", skill)[2], Path(skill)
                )
        self.fs.add_link(ROOT, "/elsewhere")
        with self.assertRaisesRegex(
            DependencyError, "^dependency destination is a symlink$"
        ):
            inventory.locations(self.fs, "/config", "/skill")

    def test_missing_configuration_is_checked_before_separation(self) -> None:
        """A missing configuration directory is reported first."""
        with self.assertRaisesRegex(DependencyError, "does not exist"):
            inventory.locations(self.fs, "/missing", "/missing")


class SnapshotTests(unittest.TestCase):
    """Inventories record files, folders and internal links only."""

    def setUp(self) -> None:
        """Create an empty tree."""
        self.fs = DependencyFileSystem()
        self.fs.add_dir(TREE)

    def test_snapshot_files_directories_and_internal_links(self) -> None:
        """Files by digest, folders, and links by their target text."""
        self.fs.add_file(TREE / "folder/file", b"contents")
        self.fs.add_link(TREE / "link", "folder/file")
        self.fs.add_link(TREE / "folder/up", "../link")
        same(
            self,
            inventory.snapshot(self.fs, TREE),
            {
                "folder": {"directory": True},
                "folder/file": {"sha256": CONTENTS},
                "folder/up": {"link": "../link"},
                "link": {"link": "folder/file"},
            },
        )
        same(
            self,
            inventory.snapshot(self.fs, Path("/")).get("tree/link"),
            {"link": "folder/file"},
        )

    def test_links_leaving_the_tree_and_special_files_are_rejected(self) -> None:
        """A link out of the tree or to the tree itself, and a FIFO, fail."""
        outside = "^installation contains a symlink outside its directory$"
        for target in ("/outside", "/tree"):
            self.fs.add_link(TREE / "escape", target)
            with (
                self.subTest(target=target),
                self.assertRaisesRegex(DependencyError, outside),
            ):
                inventory.snapshot(self.fs, TREE)
        self.fs.unlink(TREE / "escape")
        self.fs.add_fifo(TREE / "pipe")
        with self.assertRaisesRegex(
            DependencyError, "^installation contains a non-regular filesystem entry$"
        ):
            inventory.snapshot(self.fs, TREE)

    def test_absent_linked_or_file_directory_is_rejected(self) -> None:
        """Only a physical directory can be inventoried."""
        physical = "^expected a physical dependency or skill directory$"
        self.fs.add_file(Path("/file"))
        self.fs.add_link(Path("/linked"), "/tree")
        for path in ("/absent", "/file", "/linked"):
            with (
                self.subTest(path=path),
                self.assertRaisesRegex(DependencyError, physical),
            ):
                inventory.snapshot(self.fs, Path(path))

    def test_unreadable_subdirectory_is_skipped_like_os_walk(self) -> None:
        """Listing errors below the top are ignored, as os.walk does by default."""
        self.fs.add_file(TREE / "closed/hidden", b"x")
        self.fs.nodes[TREE / "closed"].perm = 0o300
        same(self, inventory.snapshot(self.fs, TREE), {"closed": {"directory": True}})


if __name__ == "__main__":
    unittest.main()
