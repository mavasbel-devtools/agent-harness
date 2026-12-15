# ruff: noqa: CPY001, PT009, PT027
"""Unit tests of `tools.consistency.commands`."""

from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path
from typing import TypeVar

from tools.consistency.commands import main

T = TypeVar("T")


def equal(case: unittest.TestCase, actual: T, expected: T) -> None:
    """Assert equality; `expected` is typed like `actual`."""
    case.assertEqual(actual, expected)


ROOT = Path("/repo")


class FakeUseCases:
    """Scripted results of the inbound port; records each call."""

    def __init__(
        self,
        findings: list[str] | None = None,
        defects: list[str] | None = None,
        error: Exception | None = None,
    ) -> None:
        """Keep the scripted results."""
        self.findings = findings or []
        self.defects = defects or []
        self.error = error
        self.calls: list[str] = []

    def check_documents(self, root: Path) -> list[str]:
        """Return the scripted findings, or raise the scripted error."""
        self.calls.append(f"check {root}")
        if self.error:
            raise self.error
        return self.findings

    def granularity(self, root: Path, register: Path) -> tuple[list[str], str]:
        """Return the scripted defects with a fixed summary."""
        self.calls.append(f"granularity {root} {register}")
        return self.defects, "3 scenarios"


class Console:
    """Collects what the command writes."""

    def __init__(self) -> None:
        """Start empty."""
        self.out: list[str] = []
        self.err: list[str] = []


def run(argv: list[str], use_cases: FakeUseCases) -> tuple[int, Console]:
    """Run `main` and return its exit status and output."""
    console = Console()
    status = main(argv, use_cases, console.out.append, console.err.append, ROOT)
    return status, console


class CheckDocumentsCommandTest(unittest.TestCase):
    """Without options the document checks run."""

    def test_no_findings_exit_0(self) -> None:
        """One ok line on standard output."""
        use_cases = FakeUseCases()
        status, console = run([], use_cases)
        equal(self, (status, console.out, console.err), (0, ["ok - 0 findings\n"], []))
        equal(self, use_cases.calls, ["check /repo"])

    def test_findings_exit_1_with_counts_by_check(self) -> None:
        """One FAIL line per finding, then the count per check letter."""
        findings = ["(c) a.md:1: x", "(a) a.md:2: y", "(c) b.md:3: z"]
        status, console = run([], FakeUseCases(findings=findings))
        equal(self, status, 1)
        equal(
            self,
            console.out,
            [
                "FAIL (c) a.md:1: x\n",
                "FAIL (a) a.md:2: y\n",
                "FAIL (c) b.md:3: z\n",
                "consistency: 3 findings (a 1, c 2)\n",
            ],
        )

    def test_unreadable_input_exit_2(self) -> None:
        """OSError, ValueError and RuntimeError become one error line."""
        for error in (OSError("disk"), ValueError("bad"), RuntimeError("git")):
            with self.subTest(error=error):
                status, console = run([], FakeUseCases(error=error))
                equal(
                    self,
                    (status, console.out, console.err),
                    (2, [], [f"consistency: {error}\n"]),
                )

    def test_unknown_option_is_a_usage_error(self) -> None:
        """Argparse exits 2 and calls no use case."""
        use_cases = FakeUseCases()
        stderr = io.StringIO()
        with (
            contextlib.redirect_stderr(stderr),
            self.assertRaises(SystemExit) as caught,
        ):
            run(["--bogus"], use_cases)
        equal(self, caught.exception.code, 2)
        self.assertIn("test_consistency.py", stderr.getvalue())
        equal(self, use_cases.calls, [])


class GranularityCommandTest(unittest.TestCase):
    """`--granularity REGISTER` runs the granularity report."""

    def test_complete_register_exit_0(self) -> None:
        """A relative register path is taken from the repository root."""
        use_cases = FakeUseCases()
        status, console = run(["--granularity", "tests/r.tsv"], use_cases)
        equal(self, (status, console.out), (0, ["ok - 3 scenarios, 0 missing\n"]))
        equal(self, use_cases.calls, ["granularity /repo /repo/tests/r.tsv"])

    def test_defects_exit_1(self) -> None:
        """An absolute register path is kept; each defect is a FAIL line."""
        use_cases = FakeUseCases(defects=["register lacks x"])
        status, console = run(["--granularity", "/elsewhere/r.tsv"], use_cases)
        equal(self, status, 1)
        equal(
            self,
            console.out,
            ["FAIL register lacks x\n", "granularity: 3 scenarios, 1 missing\n"],
        )
        equal(self, use_cases.calls, ["granularity /repo /elsewhere/r.tsv"])


if __name__ == "__main__":
    unittest.main()
