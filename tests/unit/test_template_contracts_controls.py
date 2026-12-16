# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Unit tests of `tools.template_contracts.controls` over the fake filesystem."""

from __future__ import annotations

import contextlib
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import TYPE_CHECKING, TypeVar
from unittest import mock

from tests.fakes.console import RecordingConsole
from tests.fakes.filesystem import FakeFileSystem
from tools.template_contracts import controls, diagrams

if TYPE_CHECKING:
    from collections.abc import Iterator

    from tools.common.ports import FileSystem

T = TypeVar("T")
ROOT = Path(__file__).resolve().parents[2]
REAL_LIBRARY = (
    ROOT / "opencode/skills/workflow-diagrams/assets/templates/designs/diagrams"
)
LIBRARY = Path("/lib")
SCRATCH = Path("/scratch/deep")
sys.path.insert(0, str(ROOT / "opencode/skills/workflow-diagrams/scripts"))
import box_check  # noqa: E402 - the script directory is not a package

OUTPUT = (
    "ok - valid copied fixture, specific metadata and verified storage "
    "reference accepted; 11/11 content negative controls rejected (including "
    "disconnected gate keywords, incidental diagram type, generic triad and "
    "broken storage reference)\n"
    "ok - 14 valid diagram pairs accepted independent of mtimes; 10/10 diagram "
    "negative controls rejected\n"
)


def equal(case: unittest.TestCase, actual: T, expected: T) -> None:
    """Assert equality; `expected` is typed like `actual`."""
    case.assertEqual(actual, expected)


class CopyingFileSystem(FakeFileSystem):
    """The fake filesystem with the copy and temporary-directory calls."""

    def __init__(self) -> None:
        """Create the tree and the list of temporary directories handed out."""
        super().__init__()
        self.temporary: list[Path] = []

    def copyfile(self, source: Path, target: Path) -> None:
        """Copy the bytes of a file into a new or existing file."""
        self.calls.append(("copyfile", source, target))
        self.add_file(target, self.read_bytes(source))

    def copytree(
        self, source: Path, target: Path, *, symlinks: bool, dirs_exist_ok: bool
    ) -> None:
        """Copy every file below source; the target must not exist."""
        self.calls.append(("copytree", source, target, symlinks, dirs_exist_ok))
        if self.exists(target):
            raise FileExistsError(target)
        for path in [path for path in self.nodes if source in path.parents]:
            if self.nodes[path].kind == "file":
                self.add_file(target / path.relative_to(source), self.nodes[path].data)

    @contextlib.contextmanager
    def temporary_directory(self, prefix: str, parent: Path) -> Iterator[Path]:
        """Provide a new directory below an existing parent, removed on exit."""
        if not self.is_dir(parent):
            raise FileNotFoundError(parent)
        directory = parent / f"{prefix}{len(self.temporary)}"
        self.add_dir(directory)
        self.temporary.append(directory)
        try:
            yield directory
        finally:
            for path in [
                path for path in self.nodes if directory in (path, *path.parents)
            ]:
                del self.nodes[path]


def library_fs() -> CopyingFileSystem:
    """Return a filesystem holding the real diagram library at /lib."""
    fs = CopyingFileSystem()
    for path in sorted(REAL_LIBRARY.iterdir()):
        fs.add_file(LIBRARY / path.name, path.read_bytes())
    return fs


def unchanged(fs: FileSystem, copy: Path) -> None:
    """Leave the copied fixture as it is."""
    del fs, copy


class SelfTestTest(unittest.TestCase):
    """The whole self-test over the fake filesystem."""

    def setUp(self) -> None:
        """Create the library and a console."""
        self.fs = library_fs()
        self.console = RecordingConsole()

    def run_self_test(self) -> None:
        """Run the self-test with the real box check."""
        controls.self_test(
            self.fs, self.console, SCRATCH, box_check.count_boxes, LIBRARY
        )

    def test_every_control_passes_and_scratch_is_cleaned(self) -> None:
        """Accept every positive fixture, reject every negative control.

        The output names the counts; the temporary tree is removed.

        Scenario: template-contracts/self-test-controls/unit/positive
        """
        self.run_self_test()
        equal(self, self.console.stdout, [OUTPUT])
        equal(self, self.console.stderr, [])
        equal(self, self.fs.temporary, [SCRATCH / "template-controls-0"])
        self.assertTrue(self.fs.is_dir(SCRATCH))
        equal(self, [name for name in self.fs.names() if "controls" in name], [])
        copies = [call for call in self.fs.calls if call[0] == "copytree"]
        equal(self, len(copies), 10 + 1 + 10)
        self.assertTrue(all(call[3:] == (False, False) for call in copies))
        equal(self, max(self.fs.names()), "/scratch/deep")

    def test_existing_scratch_is_reused(self) -> None:
        """An existing scratch directory is no error."""
        self.fs.add_dir(SCRATCH)
        self.run_self_test()
        equal(self, self.console.stdout, [OUTPUT])

    def test_library_is_never_changed(self) -> None:
        """The library files keep their bytes."""
        before = {
            path: self.fs.data(path)
            for path in self.fs.nodes
            if LIBRARY in path.parents
        }
        self.run_self_test()
        after = {
            path: self.fs.data(path)
            for path in self.fs.nodes
            if LIBRARY in path.parents
        }
        equal(self, after, before)

    def test_positive_diagram_fixture_rejected(self) -> None:
        """A library pair that fails a check stops the self-test.

        Scenario: template-contracts/self-test-controls/unit/negative
        """
        name = LIBRARY / "flowchart.drawio"
        self.fs.add_file(name, self.fs.data(name).replace(b'value="no"', b'value=""'))
        with self.assertRaisesRegex(ValueError, "^positive diagram fixture rejected: "):
            self.run_self_test()
        equal(self, self.console.stdout, [])

    def test_undetected_diagram_control(self) -> None:
        """A diagram control whose defect is not reported stops the self-test."""
        with (
            mock.patch.object(
                controls,
                "DIAGRAM_CONTROLS",
                (("stale export", "never reported", unchanged),),
            ),
            self.assertRaisesRegex(
                ValueError, "^negative control did not detect stale export$"
            ),
        ):
            self.run_self_test()

    def test_positive_content_fixture_rejected(self) -> None:
        """A broken content fixture stops the self-test with its findings."""
        with (
            mock.patch.object(controls, "ALPHA", "# Short\n"),
            self.assertRaisesRegex(
                ValueError, r"^positive fixture rejected: \['alpha.md: "
            ),
        ):
            self.run_self_test()

    def test_undetected_content_control(self) -> None:
        """A content control whose defect is not reported stops the self-test."""
        harmless: tuple[tuple[str, str, controls.Change], ...] = (
            ("harmless", "never reported", unchanged),
        )
        with (
            mock.patch.object(controls, "CONTENT_CONTROLS", harmless),
            self.assertRaisesRegex(
                ValueError, "^negative control did not detect harmless$"
            ),
        ):
            self.run_self_test()

    def test_reference_checks(self) -> None:
        """A rejected reference, or an accepted broken one, stops the self-test."""
        detected = [
            [f"{expected} found" for _, expected, _ in controls.CONTENT_CONTROLS]
        ]
        for answers, message in (
            (
                [[], *detected * 10, ["x"]],
                r"^verified diagram-storage reference rejected: \['x'\]$",
            ),
            (
                [[], *detected * 10, [], []],
                "^broken authoritative diagram-storage reference was accepted$",
            ),
        ):
            with (
                self.subTest(message=message),
                mock.patch.object(controls, "_check_fixture", side_effect=answers),
                self.assertRaisesRegex(ValueError, message),
            ):
                self.run_self_test()


class FixtureEditTest(unittest.TestCase):
    """The single defects the diagram controls introduce."""

    def setUp(self) -> None:
        """Copy the library into a fixture directory."""
        self.fs = library_fs()
        self.copy = Path("/copy")
        self.fs.copytree(LIBRARY, self.copy, symlinks=False, dirs_exist_ok=False)

    def source(self) -> ET.Element:
        """Return the parsed context source of the copy."""
        return diagrams.parse_xml(self.fs.read_bytes(self.copy / "context.drawio"))

    def test_too_many_boxes_adds_fifteen_boxes(self) -> None:
        """Fifteen top-level vertices with distinct ids are added."""
        controls._too_many_boxes(self.fs, self.copy)  # noqa: SLF001
        root = self.source().find("./diagram/mxGraphModel/root")
        if root is None:
            raise AssertionError
        extra = [cell.attrib for cell in root if cell.get("id", "").startswith("extra")]
        equal(
            self,
            extra,
            [{"id": f"extra{n}", "vertex": "1", "parent": "1"} for n in range(15)],
        )

    def test_nested_box_goes_into_the_system_box(self) -> None:
        """The nested vertex's parent is the system box."""
        controls._nested_boxes(self.fs, self.copy)  # noqa: SLF001
        root = self.source().find("./diagram/mxGraphModel/root")
        if root is None:
            raise AssertionError
        equal(
            self, root[-1].attrib, {"id": "nested", "vertex": "1", "parent": "system"}
        )

    def test_each_control_changes_one_thing(self) -> None:
        """Every diagram control changes the context pair only."""
        before = {
            path: self.fs.data(path)
            for path in self.fs.nodes
            if self.copy in path.parents
        }
        for label, _, change in controls.DIAGRAM_CONTROLS:
            with self.subTest(label=label):
                copy = Path("/c") / label.replace(" ", "-")
                self.fs.copytree(self.copy, copy, symlinks=False, dirs_exist_ok=False)
                change(self.fs, copy)
                after = {
                    path.name: self.fs.data(path)
                    for path in self.fs.nodes
                    if copy in path.parents
                }
                changed = {
                    name
                    for name in {path.name for path in before} | set(after)
                    if after.get(name) != before.get(self.copy / name)
                }
                self.assertLessEqual(
                    changed, {"context.drawio", "context.drawio.svg", "extra.drawio"}
                )
                self.assertTrue(changed)

    def test_empty_rendering_embeds_the_source(self) -> None:
        """The empty export still embeds the unchanged source model."""
        controls._empty_rendering(self.fs, self.copy)  # noqa: SLF001
        svg = diagrams.parse_xml(self.fs.read_bytes(self.copy / "context.drawio.svg"))
        equal(self, list(svg), [])
        equal(
            self,
            svg.get("content"),
            self.fs.data(self.copy / "context.drawio").decode(),
        )

    def test_missing_cells_and_roots_raise(self) -> None:
        """A fixture without the edited cell or without a model raises."""
        with self.assertRaisesRegex(ValueError, "^fixture diagram lacks cell nowhere$"):
            controls._cell(self.source(), "nowhere")  # noqa: SLF001
        with self.assertRaisesRegex(
            ValueError, "^fixture diagram lacks mxGraphModel/root$"
        ):
            controls._graph_root(ET.Element("mxfile"))  # noqa: SLF001

    def test_wrapped_cells_are_found_by_id(self) -> None:
        """A C4 wrapper is found by its own id."""
        equal(self, controls._cell(self.source(), "system").tag, "object")  # noqa: SLF001


if __name__ == "__main__":
    unittest.main()
