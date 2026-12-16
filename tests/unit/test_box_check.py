# ruff: noqa: CPY001, PT009, PT027
"""Unit tests of `opencode/skills/workflow-diagrams/scripts/box_check.py`."""

from __future__ import annotations

import io
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import TYPE_CHECKING, TypeVar
from xml.parsers import expat

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "opencode/skills/workflow-diagrams/scripts"
# The script is installed from its skill folder: never write bytecode there.
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))

import box_check  # noqa: E402 - the script directory is not a package

if TYPE_CHECKING:
    import xml.etree.ElementTree as ET

T = TypeVar("T")
NO_ERRORS: list[str] = []
NOTHING_NESTED: list[str] = []

LAYER = '<mxCell id="0"/><mxCell id="1" parent="0"/>'
TITLE = (
    '<mxCell id="title" value="Plan: {plan name}" style="text;" vertex="1" parent="1"/>'
)


def box(identity: str, parent: str = "1", style: str = "rounded=0;") -> str:
    """Return one vertex cell."""
    return f'<mxCell id="{identity}" style="{style}" vertex="1" parent="{parent}"/>'


def page(*cells: str) -> bytes:
    """Return a one-page document holding the layer cells and `cells`."""
    body = LAYER + "".join(cells)
    return (
        f'<mxfile><diagram id="p" name="P"><mxGraphModel><root>{body}'
        "</root></mxGraphModel></diagram></mxfile>"
    ).encode()


def root_of(data: bytes) -> ET.Element:
    """Return the page root of a valid document."""
    root = box_check.page_root(box_check.parse_xml(data))
    if root is None:
        raise AssertionError(data)
    return root


def boxes(count: int) -> list[str]:
    """Return `count` top-level boxes."""
    return [box(f"b{number}") for number in range(count)]


def equal(case: unittest.TestCase, actual: T, expected: T) -> None:
    """Assert equality; `expected` is typed like `actual`."""
    case.assertEqual(actual, expected)


class Run:
    """The exit status and both streams of one `main` call."""

    def __init__(self, argv: list[str] | None) -> None:
        """Run `box_check.main` with `argv`, capturing both streams."""
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.code = box_check.main(argv)
        self.out, self.err = out.getvalue(), err.getvalue()


class BoxRuleTest(unittest.TestCase):
    """The box rule over a page root."""

    def test_one_to_fifteen_boxes_ok(self) -> None:
        """One to fifteen boxes pass.

        Scenario: template-contracts/box-check/unit/positive

        One and fifteen boxes pass; text cells, edge labels, activation bars
        on a lifeline and rows of a stacked list are not counted or nested.
        """
        equal(self, box_check.box_errors(root_of(page(box("a")))), NO_ERRORS)
        equal(self, box_check.box_errors(root_of(page(*boxes(15)))), NO_ERRORS)
        lifeline = box("life", style="shape=umlLifeline;perimeter=lifelinePerimeter;")
        entity = box("entity", style="swimlane;childLayout=stackLayout;")
        edge = '<mxCell id="e" edge="1" parent="1" source="life" target="entity"/>'
        cells = (
            TITLE,
            lifeline,
            box("bar", "life"),
            entity,
            box("row", "entity", "text;"),
            edge,
            box("label", "e", "edgeLabel;"),
        )
        root = root_of(page(*cells))
        equal(self, box_check.count_boxes(root), (2, NOTHING_NESTED))
        equal(self, box_check.box_errors(root), NO_ERRORS)

    def test_sixteen_boxes_nested_and_missing_mxcell_reported(self) -> None:
        """Zero, sixteen, nested and wrapper-only cells fail.

        Scenario: template-contracts/box-check/unit/negative

        Zero boxes, sixteen boxes, a nested box and a wrapper without an
        `mxCell` each fail with their own line.
        """
        equal(
            self,
            box_check.box_errors(root_of(page(TITLE))),
            ["boxes=0 (require 1..15)"],
        )
        equal(
            self,
            box_check.box_errors(root_of(page(*boxes(16)))),
            ["boxes=16 (require 1..15)"],
        )
        nested = root_of(page(box("outer"), box("inner", "outer")))
        equal(self, box_check.count_boxes(nested), (1, ["inner"]))
        equal(self, box_check.box_errors(nested), ["nested=['inner']"])
        wrapper = root_of(page(box("a"), '<UserObject id="w" label="x"/>'))
        equal(
            self,
            box_check.box_errors(wrapper),
            ["element UserObject id=w has no mxCell"],
        )

    def test_only_lifelines_and_swimlane_stacks_hold_boxes(self) -> None:
        """A swimlane without a stack layout, or a stack that is no swimlane, nests."""
        for style in ("swimlane;", "rounded=1;childLayout=stackLayout;"):
            with self.subTest(style=style):
                root = root_of(page(box("outer", style=style), box("inner", "outer")))
                equal(self, box_check.count_boxes(root), (1, ["inner"]))

    def test_children_of_a_non_vertex_are_not_boxes(self) -> None:
        """A vertex below an unknown or non-vertex parent is neither box nor nested."""
        root = root_of(page(box("a"), '<mxCell id="g" parent="1"/>', box("child", "g")))
        equal(self, box_check.count_boxes(root), (1, NOTHING_NESTED))


class ReadCellsTest(unittest.TestCase):
    """Cell reading and its structural errors."""

    def test_wrappers_take_their_own_id(self) -> None:
        """`object` and `UserObject` wrap one cell; the wrapper's id wins."""
        cells, errors = box_check.read_cells(
            root_of(
                page(
                    '<object id="o" c4Type="Person"><mxCell style="s" vertex="1"'
                    ' parent="1"/></object>',
                    '<UserObject id="u" link="x.svg"><mxCell id="ignored" '
                    'vertex="1" parent="1"/></UserObject>',
                )
            )
        )
        equal(self, errors, NO_ERRORS)
        equal(
            self,
            cells,
            {
                "0": box_check.Cell(None, "", vertex=False),
                "1": box_check.Cell("0", "", vertex=False),
                "o": box_check.Cell("1", "s", vertex=True),
                "u": box_check.Cell("1", "", vertex=True),
            },
        )

    def test_structural_errors_are_reported(self) -> None:
        """Unknown elements, missing and duplicate ids, and dangling parents."""
        cells, errors = box_check.read_cells(
            root_of(
                page(
                    '<mxPoint id="p"/>',
                    '<Array id="q"/>',
                    "<object><mxCell vertex='1' parent='1'/></object>",
                    box("a"),
                    box("a"),
                    box("b", "nowhere"),
                    "<object/>",
                )
            )
        )
        equal(
            self,
            errors,
            [
                "element mxPoint id=p has no mxCell",
                "element Array id=q has no mxCell",
                "missing or duplicate cell id ",
                "missing or duplicate cell id a",
                "element object id= has no mxCell",
                "cell b: parent nowhere does not exist",
            ],
        )
        equal(self, sorted(cells), ["0", "1", "a", "b"])

    def test_inner_cell_id_is_used_without_wrapper_id(self) -> None:
        """A wrapper without an id falls back to its cell's id."""
        cells, errors = box_check.read_cells(
            root_of(page('<object><mxCell id="c" parent="1"/></object>'))
        )
        equal(self, errors, NO_ERRORS)
        self.assertEqual(cells["c"], box_check.Cell("1", "", vertex=False))


class ParseTest(unittest.TestCase):
    """XML parsing and the page rule."""

    def test_entity_declaration_is_rejected(self) -> None:
        """An internal entity declaration raises before any expansion."""
        with self.assertRaisesRegex(ValueError, "^XML entity declarations are not"):
            box_check.parse_xml(b'<!DOCTYPE a [<!ENTITY e "x">]><a>&e;</a>')

    def test_incomplete_document_is_rejected(self) -> None:
        """The parse is final: an unterminated document fails."""
        with self.assertRaises(expat.ExpatError):
            box_check.parse_xml(b"<a>")

    def test_page_root_requires_one_uncompressed_mxfile_page(self) -> None:
        """No page, two pages, a compressed page or another root give None."""
        full = "<diagram><mxGraphModel><root/></mxGraphModel></diagram>"
        cases = (
            "<mxfile/>",
            f"<mxfile>{full}{full}</mxfile>",
            "<mxfile><diagram>eJw=</diagram></mxfile>",
            f"<abc>{full}</abc>",
            f"<other>{full}</other>",
        )
        for data in cases:
            with self.subTest(data=data):
                self.assertIsNone(
                    box_check.page_root(box_check.parse_xml(data.encode()))
                )
        self.assertEqual(root_of(page()).tag, "root")


class MainTest(unittest.TestCase):
    """The command: exit status, standard output and standard error."""

    def setUp(self) -> None:
        """Create a scratch directory for the diagram files."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def file(self, data: bytes, name: str = "d.drawio") -> str:
        """Write `data` to a diagram file and return its name."""
        path = self.directory / name
        path.write_bytes(data)
        return str(path)

    def test_valid_file_prints_ok(self) -> None:
        """Exit 0 and exactly `ok` on standard output."""
        run = Run([self.file(page(TITLE, box("a")))])
        self.assertEqual((run.code, run.out, run.err), (0, "ok\n", ""))

    def test_rule_failures_print_one_line_each(self) -> None:
        """Exit 1, each failure prefixed with the file name."""
        name = self.file(page(box("a"), box("b", "a"), box("c", "gone")))
        run = Run([name])
        self.assertEqual(run.code, 1)
        self.assertEqual(
            run.out,
            f"{name}: cell c: parent gone does not exist\n{name}: nested=['b']\n",
        )
        self.assertEqual(run.err, "")

    def test_page_rule_failure(self) -> None:
        """Exit 1 for a file with two pages."""
        name = self.file(b"<mxfile><diagram/><diagram/></mxfile>")
        run = Run([name])
        self.assertEqual(
            (run.code, run.out),
            (1, f"{name}: must have exactly one uncompressed page\n"),
        )

    def test_unreadable_inputs_exit_2(self) -> None:
        """Missing file, invalid XML and an entity declaration: one stderr line."""
        missing = str(self.directory / "missing.drawio")
        for name, reason in (
            (missing, "No such file"),
            (self.file(b"<mxfile", "bad.drawio"), "unclosed token"),
            (self.file(b'<!DOCTYPE a [<!ENTITY e "x">]><a/>'), "entity declarations"),
        ):
            with self.subTest(reason=reason):
                run = Run([name])
                self.assertEqual((run.code, run.out), (2, ""))
                self.assertTrue(run.err.startswith(f"{name}: cannot read: "), run.err)
                self.assertIn(reason, run.err)
                self.assertEqual(run.err.count("\n"), 1)

    def test_usage_error_exits_2(self) -> None:
        """No file or two files: usage on standard error."""
        for argv in ([], ["a", "b"]):
            with self.subTest(argv=argv):
                run = Run(argv)
                self.assertEqual((run.code, run.out), (2, ""))
                self.assertEqual(run.err, "usage: python3 box_check.py {file}.drawio\n")

    def test_default_arguments_are_the_process_arguments(self) -> None:
        """`main()` reads `sys.argv[1:]`."""
        name = self.file(page(box("a")))
        saved = sys.argv

        def restore() -> None:
            sys.argv = saved

        sys.argv = ["box_check.py", name]
        self.addCleanup(restore)
        run = Run(None)
        self.assertEqual((run.code, run.out), (0, "ok\n"))

    def test_script_exits_with_the_status_of_main(self) -> None:
        """Run as `__main__`, the process exits with `main`'s status.

        The run name is built at run time, so it is equal to, but not the
        same object as, the literal; any other module name does not exit.
        """
        saved = sys.argv

        def restore() -> None:
            sys.argv = saved

        sys.argv = ["box_check.py"]
        self.addCleanup(restore)
        script = str(SCRIPTS / "box_check.py")
        main_name = "__MAIN__".lower()
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            runpy.run_path(script, run_name=main_name)
        equal(self, caught.exception.code, 2)
        for name in ("A", "box_check"):
            with self.subTest(name=name):
                runpy.run_path(script, run_name=name)


if __name__ == "__main__":
    unittest.main()
