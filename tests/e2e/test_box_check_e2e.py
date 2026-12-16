# ruff: noqa: CPY001, PT009, S603
# No copyright-header policy exists; PT009 asks for pytest idioms, but this
# project uses unittest; S603: the tests start only the repository's fixed
# script through the running interpreter, without a shell string.
"""The box-check script as a child process, on real and broken diagrams."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "opencode/skills/workflow-diagrams/scripts/box_check.py"
LIBRARY = REPO / "opencode/skills/workflow-diagrams/assets/templates/designs/diagrams"
LAYER = '<mxCell id="0"/><mxCell id="1" parent="0"/>'


def page(*cells: str, pages: int = 1) -> str:
    """Return an mxfile with `pages` copies of a page holding `cells`."""
    diagram = (
        '<diagram id="p" name="P"><mxGraphModel><root>'
        f"{LAYER}{''.join(cells)}</root></mxGraphModel></diagram>"
    )
    return f"<mxfile>{diagram * pages}</mxfile>"


def box(identity: str, parent: str = "1", style: str = "rounded=0;") -> str:
    """Return one vertex cell."""
    return f'<mxCell id="{identity}" style="{style}" vertex="1" parent="{parent}"/>'


class BoxCheckScriptTests(unittest.TestCase):
    """`python3 box_check.py {file}`: output, error stream and exit status."""

    def setUp(self) -> None:
        """Create a run-owned directory for fixture files."""
        self.work = Path(tempfile.mkdtemp(prefix="agent-harness-box-check-"))
        self.addCleanup(self.cleanup)

    def cleanup(self) -> None:
        """Remove the run-owned directory and prove it is gone."""
        for path in sorted(self.work.iterdir()):
            path.unlink()
        self.work.rmdir()
        self.assertFalse(self.work.exists())

    def run_script(self, *argv: str) -> subprocess.CompletedProcess[str]:
        """Run the script with the given arguments."""
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *argv],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def fixture(self, name: str, text: str) -> str:
        """Write a fixture file and return its path."""
        path = self.work / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_script_prints_ok_for_each_template(self) -> None:
        """Every diagram template passes: `ok`, exit 0, nothing on stderr.

        Scenario: template-contracts/box-check/e2e/positive
        """
        templates = sorted(LIBRARY.glob("*.drawio"))
        self.assertEqual(len(templates), 14)
        for template in templates:
            with self.subTest(template=template.name):
                result = self.run_script(str(template))
                self.assertEqual((result.returncode, result.stdout), (0, "ok\n"))
                self.assertEqual(result.stderr, "")

    def test_lifelines_stacks_and_wrappers_pass(self) -> None:
        """Lifelines and stacked lists may hold boxes; wrappers count once."""
        lifeline = box("life", style="shape=umlLifeline;")
        stack = box("stack", style="swimlane;childLayout=stackLayout;")
        wrapped = '<object id="w" label="W"><mxCell vertex="1" parent="1"/></object>'
        name = self.fixture(
            "allowed.drawio",
            page(
                lifeline,
                box("bar", "life"),
                stack,
                box("row", "stack"),
                wrapped,
                box("title", style="text;"),
                '<mxCell id="edge" edge="1" parent="1"/>',
            ),
        )
        result = self.run_script(name)
        self.assertEqual(
            (result.returncode, result.stdout, result.stderr), (0, "ok\n", "")
        )

    def test_script_reports_reason_for_broken_fixture(self) -> None:
        """Malformed XML exits 2 with one reason line and no traceback.

        Scenario: template-contracts/box-check/e2e/negative
        """
        name = self.fixture("broken.drawio", "<mxfile><diagram>")
        result = self.run_script(name)
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertRegex(result.stderr, rf"^{name}: cannot read: [^\n]+\n$")
        self.assertNotIn("Traceback", result.stderr)

    def test_entity_declaration_and_missing_file_exit_2(self) -> None:
        """An entity declaration and an absent file are read errors.

        Scenario: template-contracts/box-check/e2e/negative
        """
        bomb = self.fixture(
            "bomb.drawio", '<!DOCTYPE x [<!ENTITY a "b">]><mxfile></mxfile>'
        )
        missing = str(self.work / "absent.drawio")
        expected = {
            bomb: f"{bomb}: cannot read: XML entity declarations are not allowed\n",
            missing: f"{missing}: cannot read: ",
        }
        for name, stderr in expected.items():
            with self.subTest(name=name):
                result = self.run_script(name)
                self.assertEqual((result.returncode, result.stdout), (2, ""))
                self.assertTrue(result.stderr.startswith(stderr), result.stderr)

    def test_rule_failures_print_one_line_each(self) -> None:
        """Too many boxes, nesting and structural errors: one line each, exit 1.

        Scenario: template-contracts/box-check/e2e/negative
        """
        cells = [box(f"b{number}") for number in range(16)]
        cells += [
            box("inner", "b0"),
            '<object id="lone" label="no cell"/>',
            box("b1"),
            box("orphan", "ghost"),
        ]
        name = self.fixture("rules.drawio", page(*cells))
        result = self.run_script(name)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stderr, "")
        expected = [
            f"{name}: element object id=lone has no mxCell",
            f"{name}: missing or duplicate cell id b1",
            f"{name}: cell orphan: parent ghost does not exist",
            f"{name}: boxes=16 (require 1..15)",
            f"{name}: nested=['inner']",
        ]
        self.assertEqual(result.stdout.splitlines(), expected)

    def test_empty_and_multi_page_documents_fail(self) -> None:
        """No box fails the box limit; two pages fail the page rule.

        Scenario: template-contracts/box-check/e2e/negative
        """
        empty = self.fixture("empty.drawio", page())
        two = self.fixture("two.drawio", page(box("a"), pages=2))
        expected = {
            empty: f"{empty}: boxes=0 (require 1..15)\n",
            two: f"{two}: must have exactly one uncompressed page\n",
        }
        for name, stdout in expected.items():
            with self.subTest(name=name):
                result = self.run_script(name)
                self.assertEqual((result.returncode, result.stdout), (1, stdout))

    def test_usage_error_exits_2(self) -> None:
        """No file or two files: the usage line on stderr, exit 2.

        Scenario: template-contracts/box-check/e2e/negative
        """
        for argv in ((), ("a.drawio", "b.drawio")):
            with self.subTest(argv=argv):
                result = self.run_script(*argv)
                self.assertEqual((result.returncode, result.stdout), (2, ""))
                self.assertEqual(
                    result.stderr, "usage: python3 box_check.py {file}.drawio\n"
                )


if __name__ == "__main__":
    unittest.main()
