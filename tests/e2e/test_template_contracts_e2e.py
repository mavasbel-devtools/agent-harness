# ruff: noqa: CPY001, PT009, S603
# No copyright-header policy exists; PT009 asks for pytest idioms, but this
# project uses unittest; S603: the tests start only the repository's launcher
# through the running interpreter, with fixed argv.
"""The template checker launcher as a child process."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LAUNCHER = REPO / "tests/test_template_contracts.py"
REMOVED = "skills/workflow-planning/assets/templates/plans/selection-matrix.md"


def run(*argv: str) -> subprocess.CompletedProcess[str]:
    """Run the launcher with the given arguments."""
    return subprocess.run(
        [sys.executable, "-B", str(LAUNCHER), *argv],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )


class TemplateCheckerTests(unittest.TestCase):
    """`python3 tests/test_template_contracts.py [options]`."""

    def setUp(self) -> None:
        """Create a run-owned directory."""
        self.work = Path(tempfile.mkdtemp(prefix="agent-harness-templates-"))
        self.addCleanup(self.cleanup)

    def cleanup(self) -> None:
        """Remove the run-owned directory and prove it is gone."""
        shutil.rmtree(self.work)
        self.assertFalse(self.work.exists())

    def test_real_library_prints_two_ok_lines(self) -> None:
        """The real library passes: two `ok` lines on stdout, exit 0.

        Scenario: template-contracts/validate-library/e2e/positive
        """
        result = run()
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertRegex(lines[0], r"^ok - \d+ templates: exact inventory")
        self.assertRegex(lines[1], r"^ok - 14 diagram pairs: exact inventory")

    def test_broken_library_prints_fail_lines_exit_1(self) -> None:
        """A copied library with one template removed fails; exit 1.

        Scenario: template-contracts/validate-library/e2e/negative
        """
        framework = self.work / "opencode"
        shutil.copytree(REPO / "opencode", framework)
        (framework / REMOVED).unlink()
        result = run("--framework", str(framework))
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        lines = result.stderr.splitlines()
        self.assertIn(
            "FAIL - plans/selection-matrix.md: missing template required by "
            "schema inventory",
            lines,
        )
        self.assertRegex(
            lines[-1], r"^FAIL - \d+ contract findings across \d+ templates$"
        )

    def test_unreadable_contract_file_exit_1(self) -> None:
        """An absent contract file is one FAIL line; exit 1.

        Scenario: template-contracts/validate-library/e2e/negative
        """
        result = run("--schemas", str(self.work / "absent.tsv"))
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertRegex(
            result.stderr, r"^FAIL - template contracts: .*absent\.tsv[^\n]*\n$"
        )

    def test_self_test_with_scratch_exit_0(self) -> None:
        """Every negative control is detected; the scratch is left empty.

        Scenario: template-contracts/self-test-controls/e2e/positive
        """
        scratch = self.work / "scratch"
        result = run("--self-test", "--scratch", str(scratch))
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("11/11 content negative controls rejected", lines[0])
        self.assertIn("10/10 diagram negative controls rejected", lines[1])
        self.assertFalse(any(scratch.iterdir()))

    def test_self_test_without_scratch_exit_2(self) -> None:
        """`--self-test` without `--scratch` is a usage error; exit 2.

        Scenario: template-contracts/self-test-controls/e2e/negative
        """
        result = run("--self-test")
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertTrue(
            result.stderr.rstrip().endswith(
                "error: --self-test requires --scratch with an owned scratch directory"
            ),
            result.stderr,
        )


if __name__ == "__main__":
    unittest.main()
