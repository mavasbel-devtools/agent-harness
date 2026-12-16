# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Unit tests of `tools.template_contracts.resources` over the fake filesystem."""

from __future__ import annotations

import re
import unittest
from pathlib import Path
from typing import TypeVar

from tests.fakes.filesystem import FakeFileSystem
from tools.template_contracts import resources

T = TypeVar("T")
MANIFEST = Path("/c/contracts.tsv")
FIELDS = ["path", "a", "b"]
FRAMEWORK = Path("/f")
SKILLS = FRAMEWORK / "skills"
README = SKILLS / "workflow-diagrams/assets/templates/designs/diagrams/README.md"


def equal(case: unittest.TestCase, actual: T, expected: T) -> None:
    """Assert equality; `expected` is typed like `actual`."""
    case.assertEqual(actual, expected)


def manifest(text: str) -> FakeFileSystem:
    """Return a filesystem holding one manifest file."""
    fs = FakeFileSystem()
    fs.add_file(MANIFEST, text.encode())
    return fs


class ReadManifestTest(unittest.TestCase):
    """Exact columns, safe unique paths, populated compilable cells."""

    def test_rows_are_keyed_by_path(self) -> None:
        """Every row is returned whole; a `-` cell is not compiled."""
        fs = manifest("path\ta\tb\nx.md\tone;two\t-\ny/z.md\t(a|b)\tc\n")
        equal(
            self,
            resources.read_manifest(fs, MANIFEST, FIELDS),
            {
                "x.md": {"path": "x.md", "a": "one;two", "b": "-"},
                "y/z.md": {"path": "y/z.md", "a": "(a|b)", "b": "c"},
            },
        )
        equal(self, fs.encodings, [("utf-8", "")])

    def test_cells_keep_their_line_endings(self) -> None:
        """The file is read without newline translation, as csv requires."""
        fs = manifest('path\ta\tb\r\nx.md\t"p\rq"\tc\r\n')
        rows = resources.read_manifest(fs, MANIFEST, FIELDS)
        equal(self, rows["x.md"]["a"], "p\rq")

    def test_malformed_manifests_are_rejected(self) -> None:
        """Each defect raises ValueError with the file, line and reason."""
        cases = (
            ("path\ta\n", "expected TSV columns ['path', 'a', 'b'], got ['path', 'a']"),
            ("path\tb\tc\n", "got ['path', 'b', 'c']"),
            ("path\ta\tb\n", "/c/contracts.tsv: empty contract inventory"),
            ("path\ta\tb\n\tq\tr\n", ":2: unsafe or empty template path ''"),
            ("path\ta\tb\n/abs\tq\tr\n", ":2: unsafe or empty template path '/abs'"),
            ("path\ta\tb\nx/../y\tq\tr\n", "unsafe or empty template path 'x/../y'"),
            ("path\ta\tb\nx\tq\tr\nx\tq\tr\n", ":3: duplicate contract for x"),
            ("path\ta\tb\nx\tq\n", ":2: every contract column must be populated"),
            ("path\ta\tb\nx\tq\tr\ts\n", ":2: every contract column must be"),
            ("path\ta\tb\nx\t\tr\n", ":2: every contract column must be populated"),
            ("path\ta\tb\nx\tq;\tr\n", ":2: empty a expression"),
            ("path\ta\tb\nx\tq\t;r\n", ":2: empty b expression"),
        )
        for text, message in cases:
            with (
                self.subTest(text=text),
                self.assertRaisesRegex(ValueError, re.escape(message)),
            ):
                resources.read_manifest(manifest(text), MANIFEST, FIELDS)

    def test_invalid_expression_raises_re_error(self) -> None:
        """An uncompilable expression is not swallowed."""
        with self.assertRaises(re.error):
            resources.read_manifest(manifest("path\ta\tb\nx\t(\tr\n"), MANIFEST, FIELDS)

    def test_every_column_after_path_is_compiled(self) -> None:
        """A column named after `path` in sort order is compiled too."""
        with self.assertRaises(re.error):
            resources.read_manifest(
                manifest("path\tz\nx\t(\n"), MANIFEST, ["path", "z"]
            )

    def test_path_column_is_not_compiled(self) -> None:
        """A path that is no valid expression is accepted."""
        rows = resources.read_manifest(
            manifest("path\ta\tb\n(x\tq\tr\n"), MANIFEST, FIELDS
        )
        equal(self, list(rows), ["(x"])

    def test_dot_names_inside_a_path_are_safe(self) -> None:
        """Only a whole `..` component is unsafe."""
        rows = resources.read_manifest(
            manifest("path\ta\tb\na..b/c..\tq\tr\n"), MANIFEST, FIELDS
        )
        equal(self, list(rows), ["a..b/c.."])


class DirectoryResourcesTest(unittest.TestCase):
    """Textual templates below one directory."""

    def test_only_textual_files_are_listed(self) -> None:
        """Diagram pairs, Finder data and directories are skipped."""
        fs = FakeFileSystem()
        base = Path("/t")
        for name in (
            "a.md",
            "d/b.tsv",
            "c.drawio",
            "c.drawio.svg",
            ".DS_Store",
            "e.svg",
            "f.css",
            ".Config",
        ):
            fs.add_file(base / name)
        fs.add_dir(base / "empty")
        equal(
            self,
            resources.directory_resources(fs, base),
            {
                name: base / name
                for name in ("a.md", "d/b.tsv", "e.svg", "f.css", ".Config")
            },
        )


class PackageResourcesTest(unittest.TestCase):
    """Templates of every `workflow-*` skill, keyed below `assets/templates/`."""

    def setUp(self) -> None:
        """Create a framework with the diagram README and one other template."""
        self.fs = FakeFileSystem()
        self.fs.add_file(README)
        self.other = self.fs.add_file(
            SKILLS / "workflow-planning/assets/templates/plans/plan.md"
        )

    def test_templates_are_mapped_and_the_library_returned(self) -> None:
        """Non-workflow skills, files outside templates and diagrams are skipped."""
        for name in (
            "drawio/assets/templates/x.md",
            "workflow-x/SKILL.md",
            "workflow-x/assets/other/y.md",
            "workflow-x/assets/templatesx/z.md",
            "workflow-diagrams/assets/templates/designs/diagrams/c.drawio",
            "workflow-diagrams/assets/templates/designs/diagrams/c.drawio.svg",
            "workflow-diagrams/assets/templates/.DS_Store",
        ):
            self.fs.add_file(SKILLS / name)
        found, library = resources.package_resources(self.fs, FRAMEWORK)
        equal(
            self,
            found,
            {"designs/diagrams/README.md": README, "plans/plan.md": self.other},
        )
        equal(self, library, README.parent)

    def test_template_owned_by_two_skills_fails(self) -> None:
        """The same key under two skills raises."""
        self.fs.add_file(SKILLS / "workflow-zeta/assets/templates/plans/plan.md")
        with self.assertRaisesRegex(
            ValueError, "^template owned by two skills: plans/plan.md$"
        ):
            resources.package_resources(self.fs, FRAMEWORK)

    def test_symbolic_link_fails(self) -> None:
        """A link anywhere below a templates folder raises, even to a folder."""
        link = SKILLS / "workflow-planning/assets/templates/link"
        self.fs.add_link(link, "plans")
        with self.assertRaisesRegex(ValueError, f"^symlink resource location: {link}$"):
            resources.package_resources(self.fs, FRAMEWORK)

    def test_diagram_library_must_belong_to_workflow_diagrams(self) -> None:
        """A missing or misplaced diagram README raises."""
        self.fs.unlink(README)
        message = "^diagram library must be owned by workflow-diagrams$"
        with self.assertRaisesRegex(ValueError, message):
            resources.package_resources(self.fs, FRAMEWORK)
        self.fs.add_file(
            SKILLS / "workflow-planning/assets/templates/designs/diagrams/README.md"
        )
        with self.assertRaisesRegex(ValueError, message):
            resources.package_resources(self.fs, FRAMEWORK)


if __name__ == "__main__":
    unittest.main()
