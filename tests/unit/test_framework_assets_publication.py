# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Reservation and publication, over a fake filesystem that records every call."""

import unittest
from pathlib import Path

from tests.fakes.filesystem import FakeFileSystem
from tools.framework_assets import publication
from tools.framework_assets.inventory import Admitted, Entries

ORIGINAL = "0682c5f2076f099c34cfdd15a9e063849ed437a49677e6fcc5b4198c76575be5"
NEW = "11507a0e2f5e69d5dfa40a62a1bd7b6ee57e6bcd85c67c9b8431b36fff21c437"
NAME = "skills/workflow-planning/SKILL.md"
SOURCE = Path("/source")
TARGET = Path("/target")
DESTINATION = TARGET / NAME
TEMPORARY = Path(str(DESTINATION) + ".harness-tmp")
WRITES = {"mkdir", "create_exclusive", "replace", "link", "unlink"}


def same(test: unittest.TestCase, actual: object, expected: list[object]) -> None:
    """Compare with a typed expected list."""
    test.assertEqual(actual, expected)


def entries(*rows: tuple[str, str]) -> Entries:
    """Build a typed ownership inventory from (name, digest) rows."""
    result: Entries = {}
    for name, checksum in rows:
        result.setdefault(name, set()).add(checksum)
    return result


class Fixture(unittest.TestCase):
    """Empty source and target trees on a fake filesystem."""

    def setUp(self) -> None:
        """Create the trees."""
        self.fs = FakeFileSystem()
        self.fs.add_dir(SOURCE)
        self.fs.add_dir(TARGET)

    def writes(self) -> list[tuple[object, ...]]:
        """Return the recorded writing calls in order."""
        return [call for call in self.fs.calls if call[0] in WRITES]


class ReservationTests(Fixture):
    """Exercise exclusive directory reservation."""

    def reserve(self, admitted: Admitted) -> None:
        """Reserve with the fixture."""
        publication.reserve(self.fs, SOURCE, TARGET, admitted)

    def test_reservation_creates_missing_directories_in_parent_order(self) -> None:
        """Reserve parents first, then by depth and name; never files.

        Scenario: skill-asset-guard/reserve-directories/unit/positive
        """
        self.reserve({})
        same(self, self.writes(), [])
        self.fs.add_file(SOURCE / NAME)
        self.fs.add_file(SOURCE / "skills/workflow-planning/assets/forms/form.md")
        self.fs.add_file(SOURCE / "skills/workflow-data/x/y/z.md")
        self.fs.add_dir(SOURCE / "skills/ordinary/folder")
        self.reserve({})
        expected = [
            "skills",
            "skills/workflow-data",
            "skills/workflow-planning",
            "skills/workflow-data/x",
            "skills/workflow-planning/assets",
            "skills/workflow-data/x/y",
            "skills/workflow-planning/assets/forms",
        ]
        same(
            self,
            self.writes(),
            [("mkdir", TARGET / name, 0o777, False, False) for name in expected],
        )
        self.assertNotIn(str(DESTINATION), self.fs.names())

    def test_reservation_rejects_changed_admitted_identity(self) -> None:
        """Reject an admitted directory that changed identity, kind or vanished.

        Scenario: skill-asset-guard/reserve-directories/unit/negative
        """
        self.fs.add_dir(SOURCE / "skills/workflow-planning")
        skills = self.fs.add_dir(TARGET / "skills")
        inode = self.fs.nodes[skills].inode
        message = "^reserved directory changed before publication: /target/skills$"
        for admitted in ((1, inode + 1), (1, inode - 1), (0, inode), (2, inode)):
            with (
                self.subTest(admitted=admitted),
                self.assertRaisesRegex(ValueError, message),
            ):
                self.reserve({skills: admitted})
        del self.fs.nodes[skills]
        self.fs.add_file(skills)
        self.fs.nodes[skills].inode = inode
        with self.assertRaisesRegex(ValueError, message):
            self.reserve({skills: (1, inode)})
        del self.fs.nodes[skills]
        with self.assertRaisesRegex(ValueError, message):
            self.reserve({skills: (1, inode)})
        same(self, self.writes(), [])

    def test_reservation_reuses_unchanged_admitted_directories(self) -> None:
        """Reuse unchanged admitted directories; create only the missing ones."""
        self.fs.add_dir(SOURCE / "skills/workflow-planning/assets")
        skills = self.fs.add_dir(TARGET / "skills")
        package = self.fs.add_dir(TARGET / "skills/workflow-planning")
        admitted = {path: (1, self.fs.nodes[path].inode) for path in (skills, package)}
        self.reserve(admitted)
        same(self, self.writes(), [("mkdir", package / "assets", 0o777, False, False)])

    def test_reservation_directory_race_propagates_without_adoption(self) -> None:
        """An intervening directory makes the exclusive mkdir fail."""
        self.fs.add_dir(SOURCE / "skills/workflow-planning")
        raced = TARGET / "skills/workflow-planning"
        self.fs.before("mkdir", raced, lambda: self.fs.add_dir(raced))
        with self.assertRaises(FileExistsError):
            self.reserve({})


class PublicationTests(Fixture):
    """Exercise publication through an exclusive temporary file."""

    def publish(self, owned: Entries, name: str = NAME) -> None:
        """Publish one file with the fixture."""
        publication.publish(self.fs, SOURCE, TARGET, name, owned)

    def test_copy_rejects_nonrelative_or_traversing_filename_without_io(self) -> None:
        """Reject unsafe names before any filesystem call."""
        for name in (
            "",
            ".",
            "/outside",
            "../outside",
            "skills/workflow-planning/../outside",
            "skills/./file",
            "a//b",
            "a/",
        ):
            with (
                self.subTest(name=name),
                self.assertRaisesRegex(ValueError, "^unsafe relative filename$"),
            ):
                self.publish(entries(), name)
        same(self, self.fs.calls, [])

    def test_publish_new_file_uses_exclusive_link_and_cleans_temporary(self) -> None:
        """Publish a new file by link, never replacing an intervening path.

        Scenario: skill-asset-guard/publish-skill-file/unit/positive
        """
        self.fs.add_file(SOURCE / NAME, b"new")
        self.publish(entries((NAME, NEW)))
        same(
            self,
            self.writes(),
            [
                ("mkdir", DESTINATION.parent, 0o777, True, True),
                ("create_exclusive", TEMPORARY, 0o644, False),
                ("link", TEMPORARY, DESTINATION),
                ("unlink", TEMPORARY),
            ],
        )
        self.assertEqual(self.fs.calls[-1], ("exists", TEMPORARY))
        self.assertEqual(self.fs.data(DESTINATION), b"new")
        self.assertNotIn(str(TEMPORARY), self.fs.names())

    def test_publish_into_existing_parent(self) -> None:
        """An existing parent directory is reused."""
        self.fs.add_file(SOURCE / NAME, b"new")
        self.fs.add_dir(DESTINATION.parent)
        self.publish(entries())
        self.assertEqual(self.fs.data(DESTINATION), b"new")

    def test_parent_redirected_during_mkdir_is_rejected(self) -> None:
        """Re-check the parents after creating them."""
        self.fs.add_file(SOURCE / NAME, b"new")

        def redirect() -> None:
            self.fs.add_link(TARGET / "skills", "/source/skills")

        self.fs.before("mkdir", DESTINATION.parent, redirect)
        with self.assertRaisesRegex(
            ValueError, "^unsafe destination parent: /target/skills$"
        ):
            self.publish(entries())
        same(self, [call[0] for call in self.writes()], ["mkdir"])

    def test_publish_rejects_changed_file_before_creating_temporary(self) -> None:
        """Check owned bytes before creating a temporary file."""
        self.fs.add_file(SOURCE / NAME, b"new")
        self.fs.add_file(DESTINATION, b"edit")
        for owned in (entries((NAME, ORIGINAL)), entries()):
            with (
                self.subTest(owned=owned),
                self.assertRaisesRegex(
                    ValueError,
                    "^changed reserved skill file before publication: "
                    + str(DESTINATION)
                    + "$",
                ),
            ):
                self.publish(owned)
        self.assertNotIn("create_exclusive", self.fs.methods())

    def test_publish_link_race_propagates_and_cleans_owned_temporary(self) -> None:
        """Clean only the owned temporary after an exclusive-link race."""
        self.fs.add_file(SOURCE / NAME, b"new")
        self.fs.before(
            "link", TEMPORARY, lambda: self.fs.add_file(DESTINATION, b"foreign")
        )
        with self.assertRaises(FileExistsError):
            self.publish(entries((NAME, NEW)))
        self.assertEqual(self.fs.data(DESTINATION), b"foreign")
        self.assertEqual(self.writes()[-1], ("unlink", TEMPORARY))
        self.assertNotIn(str(TEMPORARY), self.fs.names())

    def test_publish_existing_file_rechecks_then_replaces_owned_bytes(self) -> None:
        """Recheck ownership before replacing an existing owned file."""
        self.fs.add_file(SOURCE / NAME, b"new")
        self.fs.add_file(DESTINATION)
        self.publish(entries((NAME, ORIGINAL)))
        same(
            self,
            [call for call in self.writes() if call[0] != "mkdir"],
            [
                ("create_exclusive", TEMPORARY, 0o644, False),
                ("replace", TEMPORARY, DESTINATION),
            ],
        )
        self.assertEqual(self.fs.methods().count("read_bytes"), 3)
        self.assertEqual(self.fs.data(DESTINATION), b"new")
        self.assertNotIn(str(TEMPORARY), self.fs.names())

    def test_publish_detects_edit_between_ownership_checks(self) -> None:
        """Preserve an edit made while the temporary was written.

        Scenario: skill-asset-guard/publish-skill-file/unit/negative
        """
        self.fs.add_file(SOURCE / NAME, b"new")
        self.fs.add_file(DESTINATION)

        def edit() -> None:
            self.fs.nodes[DESTINATION].data = b"user edit"

        self.fs.before("create_exclusive", TEMPORARY, edit)
        with self.assertRaisesRegex(
            ValueError,
            "^reserved skill changed during publication: " + str(DESTINATION) + "$",
        ):
            self.publish(entries((NAME, ORIGINAL)))
        self.assertNotIn("replace", self.fs.methods())
        self.assertEqual(self.writes()[-1], ("unlink", TEMPORARY))
        self.assertEqual(self.fs.data(DESTINATION), b"user edit")

    def test_temporary_collision_is_not_deleted(self) -> None:
        """Leave an unexplained temporary collision untouched."""
        self.fs.add_file(SOURCE / NAME, b"new")
        self.fs.add_file(TEMPORARY, b"foreign temporary")
        with self.assertRaises(FileExistsError):
            self.publish(entries())
        self.assertNotIn("unlink", self.fs.methods())
        self.assertEqual(self.fs.data(TEMPORARY), b"foreign temporary")

    def test_write_failure_cleans_own_temporary_and_does_not_publish(self) -> None:
        """A failed temporary write publishes nothing and leaves no temporary.

        Scenario: skill-asset-guard/publish-skill-file/unit/negative
        """
        self.fs.add_file(SOURCE / NAME, b"new")
        self.fs.before("create_exclusive", TEMPORARY, OSError("disk full"))
        with self.assertRaisesRegex(OSError, "disk full"):
            self.publish(entries())
        self.assertNotIn("link", self.fs.methods())
        self.assertNotIn(str(DESTINATION), self.fs.names())
        self.assertNotIn(str(TEMPORARY), self.fs.names())

    def test_missing_source_creates_no_temporary(self) -> None:
        """An unreadable source fails before the temporary exists."""
        with self.assertRaises(FileNotFoundError):
            self.publish(entries())
        self.assertNotIn("create_exclusive", self.fs.methods())


if __name__ == "__main__":
    unittest.main()
