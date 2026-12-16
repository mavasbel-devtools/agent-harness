# ruff: noqa: CPY001, PT009, S603, S607
# No copyright-header policy exists; PT009 asks for pytest idioms, but this
# project uses unittest; S603/S607: the tests start only the repository's
# launcher through the running interpreter and `git init`, with fixed argv.
"""The consistency checker launcher as a child process."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LAUNCHER = "tests/test_consistency.py"
MATRIX = "opencode/skills/workflow-planning/assets/templates/plans/selection-matrix.md"


def run(
    root: Path, *argv: str, environment: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Run the launcher of the repository at `root`."""
    return subprocess.run(
        [sys.executable, "-B", str(root / LAUNCHER), *argv],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
        env=environment,
    )


class ConsistencyCheckerTests(unittest.TestCase):
    """`python3 tests/test_consistency.py [--granularity REGISTER]`."""

    def setUp(self) -> None:
        """Create a run-owned directory for fixture repositories."""
        self.work = Path(tempfile.mkdtemp(prefix="agent-harness-consistency-"))
        self.addCleanup(self.cleanup)

    def cleanup(self) -> None:
        """Remove the run-owned directory and prove it is gone."""
        shutil.rmtree(self.work)
        self.assertFalse(self.work.exists())

    def fixture(self, files: dict[str, str]) -> Path:
        """Return a git work tree holding the checker and `files`."""
        root = self.work / "repo"
        tools = [str(path.relative_to(REPO)) for path in (REPO / "tools").rglob("*.py")]
        for name in [*tools, LAUNCHER, "tests/consistency-terms.tsv"]:
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO / name, root / name)
        for name, text in files.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text, encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(root)], check=True, timeout=60)
        return root

    def test_current_tree_exit_0(self) -> None:
        """The repository's own documents have no findings.

        Scenario: consistency-checker/check-documents/e2e/positive
        """
        result = run(REPO)
        self.assertEqual(
            (result.returncode, result.stdout, result.stderr),
            (0, "ok - 0 findings\n", ""),
        )

    def test_planted_stale_term_exit_1(self) -> None:
        """A stale term in a tracked document is one finding; exit 1.

        Scenario: consistency-checker/check-documents/e2e/negative
        """
        root = self.fixture(
            {"README.md": "# Harness\n\nUse drawio-design.\n", MATRIX: ""}
        )
        result = run(root)
        self.assertEqual((result.returncode, result.stderr), (1, ""))
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("FAIL (b) README.md:3: "), lines[0])
        self.assertIn("drawio-design", lines[0])
        self.assertEqual(lines[1], "consistency: 1 findings (b 1)")

    def test_git_failure_exit_2(self) -> None:
        """When `git ls-files` fails, the checker exits 2 and reads nothing.

        Scenario: consistency-checker/check-documents/e2e/negative
        """
        environment = {**os.environ, "GIT_DIR": str(self.work / "no-repository")}
        result = run(REPO, environment=environment)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertRegex(
            result.stderr, r"^consistency: git ls-files failed with exit \d+\n$"
        )

    def test_granularity_of_real_suites_exit_0(self) -> None:
        """The real register and the real scenario tags agree.

        Scenario: consistency-checker/report-granularity/e2e/positive
        """
        result = run(REPO, "--granularity", "tests/scenario-register.tsv")
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertRegex(
            result.stdout,
            r"^ok - \d+ scenarios, \d+ use cases, \d+ live dependencies, 0 missing\n$",
        )

    def test_granularity_untagged_fixture_exit_1(self) -> None:
        """A registered id that no test carries is a defect; exit 1.

        Scenario: consistency-checker/report-granularity/e2e/negative
        """
        root = self.fixture(
            {
                "tests/scenario-register.tsv": (
                    "id\ttest\nlive/git/positive\tunit/test_x.py::test_x\n"
                ),
                "tests/unit/test_x.py": 'def test_x():\n    """No tag."""\n',
            }
        )
        result = run(root, "--granularity", "tests/scenario-register.tsv")
        self.assertEqual((result.returncode, result.stderr), (1, ""))
        expected = [
            "FAIL register id live/git/positive has no Scenario tag",
            "FAIL register lacks live/git/negative",
            "granularity: 1 scenarios, 0 use cases, 1 live dependencies, 2 missing",
        ]
        self.assertEqual(result.stdout.splitlines(), expected)

    def test_missing_register_exit_2(self) -> None:
        """An absent register file is an input error; exit 2.

        Scenario: consistency-checker/report-granularity/e2e/negative
        """
        result = run(REPO, "--granularity", "tests/absent-register.tsv")
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertRegex(result.stderr, r"^consistency: .*absent-register\.tsv")


if __name__ == "__main__":
    unittest.main()
