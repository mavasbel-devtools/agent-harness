# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Ownership admission and retired-template checks, over a fake filesystem."""

import unittest
from collections.abc import Callable
from pathlib import Path

from tests.fakes.filesystem import FakeFileSystem
from tools.framework_assets import preflight as checks
from tools.framework_assets.inventory import Admitted, Entries

ORIGINAL = "0682c5f2076f099c34cfdd15a9e063849ed437a49677e6fcc5b4198c76575be5"
OTHER = "b" * 64
NAME = "skills/workflow-planning/SKILL.md"
SOURCE = Path("/source")
TARGET = Path("/target")
PACKAGE = TARGET / "skills/workflow-planning"
RETIRED = TARGET / "templates"
NOTHING: Admitted = {}
Add = Callable[[], Path]


def entries(*rows: tuple[str, str]) -> Entries:
    """Build a typed ownership inventory from (name, digest) rows."""
    result: Entries = {}
    for name, checksum in rows:
        result.setdefault(name, set()).add(checksum)
    return result


class PreflightTests(unittest.TestCase):
    """Exercise ownership admission and retirement checks."""

    def setUp(self) -> None:
        """Create empty source and target trees."""
        self.fs = FakeFileSystem()
        self.fs.add_dir(SOURCE)
        self.fs.add_dir(TARGET)

    def identity(self, path: Path) -> tuple[int, int]:
        """Return the fake's identity of a path."""
        return 1, self.fs.nodes[path].inode

    def expect(self, *paths: Path) -> Admitted:
        """Return the admitted map the fixture's paths should produce."""
        return {path: self.identity(path) for path in paths}

    def preflight(self, owned: Entries) -> Admitted:
        """Run the preflight over the fixture."""
        return checks.preflight(self.fs, SOURCE, TARGET, owned)

    def test_empty_install_requires_no_ownership(self) -> None:
        """Admit a completely absent installation without any write."""
        self.assertEqual(self.preflight(entries()), NOTHING)
        self.assertNotIn("mkdir", self.fs.methods())

    def test_unsafe_skills_parent_fails(self) -> None:
        """Reject a redirecting or regular skills parent."""
        adds: list[Add] = [
            lambda: self.fs.add_link(TARGET / "skills", "/source"),
            lambda: self.fs.add_file(TARGET / "skills"),
        ]
        for add in adds:
            add()
            with self.assertRaisesRegex(
                ValueError, "^unsafe skill parent: /target/skills$"
            ):
                self.preflight(entries())
            del self.fs.nodes[TARGET / "skills"]

    def test_existing_unowned_package_fails(self) -> None:
        """Reject a reserved root with no ownership evidence.

        Scenario: skill-asset-guard/check-ownership/unit/negative
        """
        self.fs.add_dir(PACKAGE)
        with self.assertRaisesRegex(
            ValueError,
            "^reserved framework destination is not owned: " + str(PACKAGE) + "$",
        ):
            self.preflight(entries(("skills/workflow-planningX/SKILL.md", ORIGINAL)))

    def test_non_directory_package_root_fails_even_when_owned(self) -> None:
        """Reject an owned reserved root that is a file, link or FIFO."""
        self.fs.add_dir(TARGET / "skills")
        adds: list[Add] = [
            lambda: self.fs.add_file(PACKAGE),
            lambda: self.fs.add_link(PACKAGE, "/source"),
            lambda: self.fs.add_fifo(PACKAGE),
        ]
        for add in adds:
            add()
            with self.assertRaisesRegex(ValueError, "^reserved framework destination"):
                self.preflight(entries((NAME, ORIGINAL)))
            del self.fs.nodes[PACKAGE]

    def test_former_runtime_roots_are_not_reserved(self) -> None:
        """Leave folders outside the reserved skill packages unguarded."""
        for name in ("workflow", "validation", "skills/ordinary", "skills/workflow-x"):
            self.fs.add_dir(TARGET / name)
        self.assertEqual(self.preflight(entries()), self.expect(TARGET / "skills"))

    def test_owned_file_and_directory_are_admitted(self) -> None:
        """Admit matching owned files and their recorded directories.

        Scenario: skill-asset-guard/check-ownership/unit/positive
        """
        self.fs.add_file(PACKAGE / "SKILL.md")
        self.fs.add_file(PACKAGE / "assets/forms/form.md", b"new")
        data = self.fs.add_dir(TARGET / "skills/workflow-data")
        self.fs.add_file(data / "module.py")
        owned = entries(
            (NAME, ORIGINAL),
            (NAME, OTHER),
            ("skills/workflow-planning/assets/forms/form.md", "c" * 64),
            (
                "skills/workflow-planning/assets/forms/form.md",
                "11507a0e2f5e69d5dfa40a62a1bd7b6ee57e6bcd85c67c9b8431b36fff21c437",
            ),
            ("skills/workflow-data/module.py", ORIGINAL),
        )
        admitted = self.preflight(owned)
        self.assertEqual(
            admitted,
            self.expect(
                TARGET / "skills",
                PACKAGE,
                PACKAGE / "assets",
                PACKAGE / "assets/forms",
                data,
            ),
        )
        self.assertIn(("walk", PACKAGE, True), self.fs.calls)

    def test_missing_owned_files_are_accepted(self) -> None:
        """An owned file may be absent after an interrupted install."""
        self.fs.add_dir(PACKAGE / "assets")
        owned = entries((NAME, ORIGINAL), ("skills/workflow-planning/assets/a", OTHER))
        self.assertEqual(len(self.preflight(owned)), 3)

    def test_unknown_empty_directory_fails(self) -> None:
        """Reject an unrecorded directory, at any depth."""
        for name in ("unknown", "assets/unknown"):
            self.fs.add_file(PACKAGE / "assets/form.md")
            path = self.fs.add_dir(PACKAGE / name)
            owned = entries(("skills/workflow-planning/assets/form.md", ORIGINAL))
            with (
                self.subTest(name=name),
                self.assertRaisesRegex(
                    ValueError,
                    "^unknown reserved framework directory: " + str(path) + "$",
                ),
            ):
                self.preflight(owned)
            del self.fs.nodes[path]

    def test_changed_unknown_and_special_package_files_fail(self) -> None:
        """Reject edited, unknown, linked, special and vanished package entries."""
        path = PACKAGE / "SKILL.md"
        changed = "^changed or unknown reserved framework file: " + str(path) + "$"
        unsafe = "^unsafe reserved framework path: " + str(path) + "$"
        cases: list[tuple[Add, Entries, str]] = [
            (
                lambda: self.fs.add_file(path, b"edit"),
                entries((NAME, ORIGINAL)),
                changed,
            ),
            (lambda: self.fs.add_file(path), entries((NAME + "x", ORIGINAL)), changed),
            (
                lambda: self.fs.add_link(path, "/source"),
                entries((NAME, ORIGINAL)),
                unsafe,
            ),
            (lambda: self.fs.add_fifo(path), entries((NAME, ORIGINAL)), unsafe),
        ]
        for add, owned, message in cases:
            add()
            with (
                self.subTest(message=message, kind=self.fs.nodes[path].kind),
                self.assertRaisesRegex(ValueError, message),
            ):
                self.preflight(owned)
            del self.fs.nodes[path]
        self.fs.add_file(path)
        self.fs.before("lstat", path, lambda: self.fs.nodes.pop(path))
        with self.assertRaisesRegex(ValueError, unsafe):
            self.preflight(entries((NAME, ORIGINAL)))

    def test_unreadable_package_propagates_permission_error(self) -> None:
        """A tree that cannot be listed is an error, never an empty tree."""
        self.fs.add_file(PACKAGE / "SKILL.md")
        self.fs.nodes[PACKAGE].perm = 0o300
        with self.assertRaises(PermissionError):
            self.preflight(entries((NAME, ORIGINAL)))

    def test_retired_file_accepts_known_digest_and_rejects_edit(self) -> None:
        """Protect edited retired templates; skip non-template rows first."""
        name = "templates/plans/plan.md"
        path = self.fs.add_file(TARGET / name)
        self.fs.add_file(TARGET / "skills/ordinary/SKILL.md", b"user edit")
        owned = entries(
            ("skills/ordinary/SKILL.md", ORIGINAL),
            ("templates/missing.md", ORIGINAL),
            (name, ORIGINAL),
        )
        admitted = self.preflight(owned)
        self.assertEqual(admitted, self.expect(TARGET / "skills"))
        self.fs.nodes[path].data = b"edit"
        with self.assertRaisesRegex(
            ValueError, "^changed retired template: " + str(path) + "$"
        ):
            self.preflight(owned)

    def test_retired_file_under_redirected_parent_fails(self) -> None:
        """A retired path whose parent is a link is rejected before hashing."""
        self.fs.add_link(RETIRED, "/source")
        with self.assertRaisesRegex(ValueError, "^unsafe destination parent"):
            self.preflight(entries(("templates/plans/plan.md", ORIGINAL)))

    def test_source_still_containing_template_is_not_retirement(self) -> None:
        """Keep active templates outside both retirement checks."""
        self.fs.add_file(SOURCE / "templates/plan.md")
        self.fs.add_file(RETIRED / "plan.md", b"user edit")
        self.fs.add_file(RETIRED / "foreign.md")
        self.preflight(entries(("templates/plan.md", ORIGINAL)))
        self.assertNotIn(("walk", RETIRED, True), self.fs.calls)

    def test_retired_root_and_unknown_descendants_fail(self) -> None:
        """Reject redirecting roots and foreign retired descendants.

        Scenario: skill-asset-guard/retire-legacy-templates/unit/negative
        """
        adds: list[Add] = [
            lambda: self.fs.add_link(RETIRED, "/source"),
            lambda: self.fs.add_file(RETIRED),
        ]
        for add in adds:
            add()
            with self.assertRaisesRegex(
                ValueError, "^unsafe retired template root: /target/templates$"
            ):
                self.preflight(entries())
            del self.fs.nodes[RETIRED]
        self.fs.add_dir(RETIRED)
        foreign = RETIRED / "foreign"
        foreigners: list[tuple[Add, str]] = [
            (lambda: self.fs.add_dir(foreign), "^unknown retired template directory: "),
            (
                lambda: self.fs.add_file(foreign),
                "^unknown or unsafe retired template path: ",
            ),
            (
                lambda: self.fs.add_fifo(foreign),
                "^unknown or unsafe retired template path: ",
            ),
        ]
        for add, message in foreigners:
            add()
            with (
                self.subTest(kind=self.fs.nodes[foreign].kind),
                self.assertRaisesRegex(ValueError, message + str(foreign) + "$"),
            ):
                self.preflight(entries())
            del self.fs.nodes[foreign]

    def test_retired_tree_rejects_owned_link_and_vanished_entry(self) -> None:
        """An owned name that is now a link, or that vanished, is unsafe."""
        self.fs.add_dir(RETIRED)
        link = self.fs.add_link(RETIRED / "plan.md", "/source")
        owned = entries(("templates/plan.md", ORIGINAL))
        message = "^unknown or unsafe retired template path: " + str(link) + "$"
        with self.assertRaisesRegex(ValueError, message):
            checks._check_retired_tree(self.fs, SOURCE, TARGET, owned)  # noqa: SLF001
        self.fs.before("lstat", link, lambda: self.fs.nodes.pop(link))
        with self.assertRaisesRegex(ValueError, message):
            checks._check_retired_tree(self.fs, SOURCE, TARGET, owned)  # noqa: SLF001

    def test_owned_retired_directory_and_file_are_accepted(self) -> None:
        """Accept only recorded retired files and directories.

        Scenario: skill-asset-guard/retire-legacy-templates/unit/positive
        """
        self.fs.add_file(RETIRED / "plans/deep/plan.md")
        owned = entries(("templates/plans/deep/plan.md", ORIGINAL))
        self.assertEqual(self.preflight(owned), NOTHING)
        self.assertIn(("walk", RETIRED, True), self.fs.calls)

    def test_unreadable_retired_tree_propagates_permission_error(self) -> None:
        """A retired tree that cannot be listed is an error."""
        self.fs.add_dir(RETIRED, perm=0o300)
        with self.assertRaises(PermissionError):
            self.preflight(entries())


if __name__ == "__main__":
    unittest.main()
