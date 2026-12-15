# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The skill-asset guard through its inbound port, with an in-memory filesystem.

Each case asserts the order of writes recorded on the fake (architecture tree,
"Behaviour preservation", rule 3) and that a rejection writes nothing.
"""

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
DESTINATION = TARGET / NAME
TEMPORARY = Path(str(DESTINATION) + ".harness-tmp")
WRITES = {"mkdir", "create_exclusive", "replace", "link", "unlink", "write_text"}


def same(test: unittest.TestCase, actual: object, expected: list[object]) -> None:
    """Compare with a typed expected list."""
    test.assertEqual(actual, expected)


class GuardComponentTests(unittest.TestCase):
    """Check, reserve and copy over one fake tree."""

    def setUp(self) -> None:
        """Create a source release and a target owning one skill file."""
        self.fs = FakeFileSystem()
        self.fs.add_file(SOURCE / NAME, b"new")
        self.fs.add_file(SOURCE / "skills/workflow-planning/assets/form.md", b"new")
        self.fs.add_dir(TARGET)
        self.own(NAME)
        self.guard: GuardUseCases = GuardService(self.fs)

    def own(self, *names: str) -> None:
        """Record the original digest of each name in the marker."""
        rows = "".join(ORIGINAL + "  " + name + "\n" for name in names)
        marker = self.fs.nodes.get(MARKER)
        data = (marker.data if marker else b"") + rows.encode()
        self.fs.add_file(MARKER, data)

    def writes(self) -> list[tuple[object, ...]]:
        """Return the recorded writes in order."""
        return [call for call in self.fs.calls if call[0] in WRITES]

    def test_check_admits_owned_tree_without_writing(self) -> None:
        """An owned tree passes the check and nothing is written.

        Scenario: skill-asset-guard/check-ownership/component/positive
        """
        self.fs.add_file(DESTINATION)
        self.guard.check(SOURCE, TARGET)
        same(self, self.writes(), [])

    def test_check_rejects_changed_byte_without_writing(self) -> None:
        """An edited owned file fails the check and nothing is written.

        Scenario: skill-asset-guard/check-ownership/component/negative
        """
        self.fs.add_file(DESTINATION, b"originaL")
        with self.assertRaisesRegex(ValueError, "^changed or unknown reserved"):
            self.guard.check(SOURCE, TARGET)
        same(self, self.writes(), [])

    def test_reserve_creates_directories_only_after_full_preflight(self) -> None:
        """Every read of the preflight precedes the first mkdir.

        Scenario: skill-asset-guard/reserve-directories/component/positive
        """
        self.fs.add_file(TARGET / "templates/plan.md")
        self.own("templates/plan.md")
        self.guard.reserve(SOURCE, TARGET)
        methods = self.fs.methods()
        first = methods.index("mkdir")
        self.assertNotIn("walk", methods[first:])
        self.assertNotIn("read_bytes", methods[first:])
        same(
            self,
            self.writes(),
            [
                ("mkdir", TARGET / "skills", 0o777, False, False),
                ("mkdir", TARGET / "skills/workflow-planning", 0o777, False, False),
                (
                    "mkdir",
                    TARGET / "skills/workflow-planning/assets",
                    0o777,
                    False,
                    False,
                ),
            ],
        )

    def test_reserve_rejects_foreign_directory_before_any_mkdir(self) -> None:
        """A foreign file in a reserved package stops the reservation unwritten.

        Scenario: skill-asset-guard/reserve-directories/component/negative
        """
        self.fs.add_file(TARGET / "skills/workflow-planning/user-note")
        with self.assertRaisesRegex(ValueError, "user-note$"):
            self.guard.reserve(SOURCE, TARGET)
        same(self, self.writes(), [])

    def test_copy_links_a_new_file_then_removes_the_temporary(self) -> None:
        """A new file is published by exclusive create, link, then unlink.

        Scenario: skill-asset-guard/publish-skill-file/component/positive
        """
        self.guard.copy(SOURCE, TARGET, NAME)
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
        self.assertEqual(self.fs.data(DESTINATION), b"new")

    def test_copy_replaces_owned_bytes_after_recheck(self) -> None:
        """An owned file is re-hashed after the temporary exists, then replaced."""
        self.fs.add_file(DESTINATION)
        self.guard.copy(SOURCE, TARGET, NAME)
        methods = self.fs.methods()
        created = methods.index("create_exclusive")
        self.assertIn("read_bytes", methods[created:])
        same(
            self,
            [call[0] for call in self.writes()][1:],
            ["create_exclusive", "replace"],
        )
        self.assertEqual(self.fs.data(DESTINATION), b"new")

    def test_failed_replace_keeps_owned_bytes_and_removes_temporary(self) -> None:
        """A failing rename leaves the owned file and no temporary.

        Scenario: skill-asset-guard/publish-skill-file/component/negative
        """
        self.fs.add_file(DESTINATION)
        self.fs.before("replace", TEMPORARY, OSError("rename failed"))
        with self.assertRaisesRegex(OSError, "rename failed"):
            self.guard.copy(SOURCE, TARGET, NAME)
        self.assertEqual(self.fs.data(DESTINATION), b"original")
        self.assertNotIn(str(TEMPORARY), self.fs.names())
        same(self, [call[0] for call in self.writes()][-1:], ["unlink"])

    def test_owned_retired_templates_pass_the_check(self) -> None:
        """Recorded retired templates and their folders are accepted.

        Scenario: skill-asset-guard/retire-legacy-templates/component/positive
        """
        self.fs.add_file(TARGET / "templates/plans/plan.md")
        self.own("templates/plans/plan.md", "templates/missing.md")
        self.guard.check(SOURCE, TARGET)
        same(self, self.writes(), [])

    def test_unknown_retired_template_blocks_without_writing(self) -> None:
        """A foreign file under the retired templates folder is preserved.

        Scenario: skill-asset-guard/retire-legacy-templates/component/negative
        """
        foreign = self.fs.add_file(TARGET / "templates/user.md", b"user")
        with self.assertRaisesRegex(ValueError, "^unknown or unsafe retired"):
            self.guard.reserve(SOURCE, TARGET)
        self.assertEqual(self.fs.data(foreign), b"user")
        same(self, self.writes(), [])


if __name__ == "__main__":
    unittest.main()
