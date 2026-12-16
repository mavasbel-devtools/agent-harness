# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The checker's command line: options, dispatch, exit status and messages."""

from __future__ import annotations

import io
import re
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

from tests.fakes.console import RecordingConsole
from tools.template_contracts import commands

ROOT = Path("/repo")
NONE: list[str] = []
SCRATCH_ERROR = "--self-test requires --scratch with an owned scratch directory"


class RecordingChecker:
    """A TemplateCheckUseCases fake recording calls and returning a script."""

    def __init__(
        self,
        findings: list[str] | None = None,
        count: int = 3,
        error: Exception | None = None,
    ) -> None:
        """Script the findings, the template count and the error raised."""
        self.findings = findings or []
        self.count = count
        self.error = error
        self.calls: list[tuple[str, ...]] = []

    def validate_library(
        self, framework: Path, schemas: Path, content: Path
    ) -> tuple[list[str], int]:
        """Record the call; raise or return the scripted result."""
        self.calls.append(("validate", str(framework), str(schemas), str(content)))
        if self.error is not None:
            raise self.error
        return self.findings, self.count

    def self_test(self, scratch: Path) -> None:
        """Record the call; raise the scripted error."""
        self.calls.append(("self_test", str(scratch)))
        if self.error is not None:
            raise self.error


def same(case: unittest.TestCase, actual: object, expected: list[object]) -> None:
    """Compare with a typed expected list."""
    case.assertEqual(actual, expected)


def run(argv: list[str], checker: RecordingChecker) -> tuple[int, RecordingConsole]:
    """Run main and return the status and the console."""
    console = RecordingConsole()
    return commands.main(argv, checker, console, ROOT), console


class CommandTests(unittest.TestCase):
    """The command line over a recording checker and console."""

    def test_library_check_passes(self) -> None:
        """Default paths come from the root; two `ok` lines name the counts.

        Scenario: template-contracts/validate-library/unit/positive
        """
        checker = RecordingChecker(count=93)
        status, console = run([], checker)
        self.assertEqual(status, 0)
        same(
            self,
            checker.calls,
            [
                (
                    "validate",
                    "/repo/opencode",
                    "/repo/tests/template-schemas.tsv",
                    "/repo/tests/template-content.tsv",
                )
            ],
        )
        same(
            self,
            console.stdout,
            [
                (
                    "ok - 93 templates: exact inventory, semantic/artifact/gate/"
                    "negative/diagram contracts, distinct bodies and substantive "
                    "paragraphs\n"
                    "ok - 14 diagram pairs: exact inventory, one page, titles, box "
                    "limits, notation and source/embedded-SVG model equality "
                    "(independent of checkout mtimes)\n"
                ),
            ],
        )
        self.assertEqual(console.stderr, NONE)

    def test_paths_can_be_given(self) -> None:
        """--framework, --schemas and --content replace the defaults."""
        checker = RecordingChecker()
        argv = ["--framework", "/f", "--schemas", "/s.tsv", "--content", "/c.tsv"]
        self.assertEqual(run(argv, checker)[0], 0)
        same(self, checker.calls, [("validate", "/f", "/s.tsv", "/c.tsv")])

    def test_findings_fail(self) -> None:
        """Each finding is one line on standard error, then the total; exit 1.

        Scenario: template-contracts/validate-library/unit/negative
        """
        checker = RecordingChecker(findings=["a.md: x", "b.md: y"], count=5)
        status, console = run([], checker)
        self.assertEqual(status, 1)
        self.assertEqual(
            "".join(console.stderr),
            "FAIL - a.md: x\nFAIL - b.md: y\n"
            "FAIL - 2 contract findings across 5 templates\n",
        )
        self.assertEqual(console.stdout, NONE)

    def test_errors_fail_with_one_line(self) -> None:
        """Malformed input and filesystem errors are reported, never raised."""
        for error in (
            OSError("disk"),
            ValueError("bad row"),
            KeyError("gate"),
            TypeError("type"),
            re.error("pattern"),
        ):
            for argv in ([], ["--self-test", "--scratch", "/s"]):
                with self.subTest(error=error, argv=argv):
                    status, console = run(argv, RecordingChecker(error=error))
                    self.assertEqual(status, 1)
                    same(
                        self,
                        console.stderr,
                        [f"FAIL - template contracts: {error}\n"],
                    )
                    self.assertEqual(console.stdout, NONE)

    def test_self_test_runs_in_scratch(self) -> None:
        """--self-test with --scratch runs only the controls."""
        checker = RecordingChecker()
        status, console = run(["--self-test", "--scratch", "/s"], checker)
        self.assertEqual(status, 0)
        same(self, checker.calls, [("self_test", "/s")])
        self.assertEqual(console.stdout + console.stderr, NONE)

    def test_scratch_alone_checks_the_library(self) -> None:
        """--scratch without --self-test changes nothing."""
        checker = RecordingChecker()
        self.assertEqual(run(["--scratch", "/s"], checker)[0], 0)
        self.assertEqual(checker.calls[0][0], "validate")

    def test_usage_errors_exit_2(self) -> None:
        """--self-test without --scratch, and unknown options, are usage errors."""
        for argv, message in (
            (["--self-test"], SCRATCH_ERROR),
            (["--unknown"], "unrecognized arguments: --unknown"),
        ):
            checker = RecordingChecker()
            stream = io.StringIO()
            with (
                self.subTest(argv=argv),
                redirect_stderr(stream),
                self.assertRaises(SystemExit) as caught,
            ):
                run(argv, checker)
            self.assertEqual(caught.exception.code, 2)
            self.assertIn(message, stream.getvalue())
            same(self, checker.calls, [])

    def test_help_describes_the_checker(self) -> None:
        """--help prints the description and exits 0."""
        stream = io.StringIO()
        with (
            mock.patch("sys.stdout", stream),
            self.assertRaises(SystemExit) as caught,
        ):
            run(["--help"], RecordingChecker())
        self.assertEqual(caught.exception.code, 0)
        text = stream.getvalue()
        self.assertIn("Validate template contracts", text)
        self.assertIn("run isolated validator controls only", text)
        self.assertIn("owned scratch directory required for controls", text)


if __name__ == "__main__":
    unittest.main()
