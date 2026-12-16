# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 asks for pytest idioms, but this
# project uses unittest (pyproject.toml per-file-ignores notes).
"""The template checker through its command line, with fakes at the ports.

The command line, the service and the core are real; the filesystem and the
console are fakes, and the box counter is injected. The fake filesystem holds
a copy of the repository's real framework and contract files.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import TYPE_CHECKING, TypeVar

from tests.fakes.console import RecordingConsole
from tests.unit.test_template_contracts_controls import CopyingFileSystem
from tools.template_contracts.commands import LIBRARY_OK, main
from tools.template_contracts.service import TemplateCheckService

if TYPE_CHECKING:
    import xml.etree.ElementTree as ET

T = TypeVar("T")
REPOSITORY = Path(__file__).resolve().parents[2]
ROOT = Path("/repo")
DIAGRAMS = "skills/workflow-diagrams/assets/templates/designs/diagrams"
LIBRARY = ROOT / "opencode" / DIAGRAMS
SCRATCH = Path("/scratch")
sys.path.insert(0, str(REPOSITORY / "opencode/skills/workflow-diagrams/scripts"))
import box_check  # noqa: E402 - the script directory is not a package

SELF_TEST_OK = [
    (
        "ok - valid copied fixture, specific metadata and verified storage "
        "reference accepted; 11/11 content negative controls rejected (including "
        "disconnected gate keywords, incidental diagram type, generic triad and "
        "broken storage reference)\n"
        "ok - 14 valid diagram pairs accepted independent of mtimes; 10/10 diagram "
        "negative controls rejected\n"
    )
]


def equal(case: unittest.TestCase, actual: T, expected: T) -> None:
    """Assert equality; `expected` is typed like `actual`."""
    case.assertEqual(actual, expected)


def repository_fs() -> CopyingFileSystem:
    """Return a fake filesystem holding the real `opencode/` and contract files."""
    fs = CopyingFileSystem()
    for path in sorted((REPOSITORY / "opencode").rglob("*")):
        if path.is_file() and path.name != ".DS_Store":
            fs.add_file(ROOT / path.relative_to(REPOSITORY), path.read_bytes())
    for name in ("template-schemas.tsv", "template-content.tsv"):
        fs.add_file(ROOT / "tests" / name, (REPOSITORY / "tests" / name).read_bytes())
    return fs


class RecordingCounter:
    """A box counter that records each page and may override one result."""

    def __init__(self, override: tuple[int, list[str]] | None = None) -> None:
        """Count with the real box check unless `override` is given."""
        self.override = override
        self.pages = 0

    def __call__(self, root: ET.Element) -> tuple[int, list[str]]:
        """Return the override, else the real count of the page."""
        self.pages += 1
        if self.override is not None:
            return self.override
        return box_check.count_boxes(root)


class TemplateContractsComponentTests(unittest.TestCase):
    """Each use case through `main`, the real service and the fake ports."""

    source: CopyingFileSystem

    @classmethod
    def setUpClass(cls) -> None:
        """Read the repository files once; each test works on its own copy."""
        cls.source = repository_fs()

    def setUp(self) -> None:
        """Give each test a fresh fake filesystem and console."""
        self.fs = CopyingFileSystem()
        for path, node in self.source.nodes.items():
            if node.kind == "file":
                self.fs.add_file(path, node.data)
        self.console = RecordingConsole()

    def run_main(self, counter: RecordingCounter, *argv: str) -> int:
        """Run the command line through the real service."""
        service = TemplateCheckService(self.fs, self.console, counter, LIBRARY)
        return main(list(argv), service, self.console, ROOT)

    def templates(self) -> int:
        """Return the number of templates listed in the schemas file."""
        rows = self.fs.data(ROOT / "tests/template-schemas.tsv").splitlines()
        return len(rows) - 1

    def test_library_through_port_prints_two_ok_lines(self) -> None:
        """The real library and contracts pass: two `ok` lines, exit 0.

        Scenario: template-contracts/validate-library/component/positive
        """
        status = self.run_main(RecordingCounter())
        expected = LIBRARY_OK.format(count=self.templates(), pairs=14)
        equal(self, (status, self.console.stdout), (0, [expected]))
        equal(self, self.console.stderr, [])

    def test_missing_template_is_a_fail_line(self) -> None:
        """A template removed from the library gives FAIL lines, exit 1.

        Scenario: template-contracts/validate-library/component/negative
        """
        removed = ROOT / "opencode/skills/workflow-planning/assets/templates"
        removed /= "plans/selection-matrix.md"
        self.fs.unlink(removed)
        status = self.run_main(RecordingCounter())
        equal(self, (status, self.console.stdout), (1, []))
        errors = "".join(self.console.stderr)
        self.assertIn("plans/selection-matrix.md", errors)
        self.assertRegex(
            errors, r"FAIL - \d+ contract findings across \d+ templates\n$"
        )

    def test_self_test_through_port_prints_two_ok_lines(self) -> None:
        """Every control is detected with the real box check; exit 0.

        Scenario: template-contracts/self-test-controls/component/positive
        """
        status = self.run_main(RecordingCounter(), "--self-test", "--scratch", "/s")
        equal(self, (status, self.console.stdout), (0, SELF_TEST_OK))
        equal(self, self.console.stderr, [])
        equal(self, self.fs.temporary, [Path("/s/template-controls-0")])

    def test_undetected_control_raises(self) -> None:
        """A box counter that never reports lets a control pass: exit 1.

        Scenario: template-contracts/self-test-controls/component/negative
        """
        counter = RecordingCounter((1, []))
        status = self.run_main(counter, "--self-test", "--scratch", "/s")
        equal(self, (status, self.console.stdout), (1, []))
        equal(self, len(self.console.stderr), 1)
        self.assertRegex(self.console.stderr[0], r"^FAIL - template contracts: ")

    def test_library_check_uses_injected_box_counter(self) -> None:
        """The library check counts every diagram page with the injected counter.

        Scenario: template-contracts/box-check/component/positive
        """
        counter = RecordingCounter()
        status = self.run_main(counter)
        equal(self, status, 0)
        self.assertGreaterEqual(counter.pages, 14)

    def test_box_counter_finding_becomes_fail_line(self) -> None:
        """Sixteen boxes and a nested box from the counter fail every diagram.

        Scenario: template-contracts/box-check/component/negative
        """
        status = self.run_main(RecordingCounter((16, ["inner"])))
        equal(self, (status, self.console.stdout), (1, []))
        errors = "".join(self.console.stderr)
        self.assertIn("16", errors)
        self.assertIn("inner", errors)


if __name__ == "__main__":
    unittest.main()
