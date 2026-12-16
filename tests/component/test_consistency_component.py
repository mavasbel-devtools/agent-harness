# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 asks for pytest idioms, but this
# project uses unittest (pyproject.toml per-file-ignores notes).
"""The consistency checker through its command line, with fake readers.

The command line, the service and the checks are real; the two outbound
readers (`git ls-files` and file reads) are fakes over an in-memory tree.
"""

from __future__ import annotations

import unittest
from pathlib import Path
from typing import TypeVar

from tools.consistency.commands import main
from tools.consistency.service import TERMS, ConsistencyService

T = TypeVar("T")
ROOT = Path("/repo")
MATRIX = "opencode/skills/workflow-planning/assets/templates/plans/selection-matrix.md"
REGISTER = "tests/scenario-register.tsv"
USE_CASE = "f/u"
COMPLETE = [
    f"{USE_CASE}/{tier}/{polarity}"
    for tier in ("unit", "component", "e2e")
    for polarity in ("positive", "negative")
] + ["live/git/positive", "live/git/negative"]
TEST = "unit/test_x.py::test_x"
COUNTS = "8 scenarios, 1 use cases, 1 live dependencies"


def equal(case: unittest.TestCase, actual: T, expected: T) -> None:
    """Assert equality; `expected` is typed like `actual`."""
    case.assertEqual(actual, expected)


def test_file(body: str) -> str:
    """Return a Python test file whose one test docstring holds `body`."""
    return f'def test_x():\n    """Tags.\n\n{body}    """\n'


class FakeRepository:
    """In-memory tracked files; `git ls-files` may be scripted to fail."""

    def __init__(self, files: dict[str, str], git_error: str = "") -> None:
        """Keep the files, keyed by path relative to ROOT, and the git failure."""
        self.files = files
        self.git_error = git_error
        self.calls: list[str] = []

    def list_files(self, root: Path) -> list[str]:
        """Return every path, or raise as the real adapter does on a git failure."""
        self.calls.append(f"list {root}")
        if self.git_error:
            raise RuntimeError(self.git_error)
        return sorted(self.files)

    def read_text(self, path: Path) -> str:
        """Return a file's text; FileNotFoundError when absent."""
        self.calls.append(f"read {path}")
        relative = path.relative_to(ROOT).as_posix()
        if relative not in self.files:
            raise FileNotFoundError(relative)
        return self.files[relative]


class ConsistencyComponentTests(unittest.TestCase):
    """Each use case through `main`, the real service and the fake readers."""

    def run_main(
        self, repository: FakeRepository, *argv: str
    ) -> tuple[int, list[str], list[str]]:
        """Run the command line; return the exit status and both streams."""
        out: list[str] = []
        err: list[str] = []
        service = ConsistencyService(repository.list_files, repository.read_text)
        status = main(list(argv), service, out.append, err.append, ROOT)
        return status, out, err

    def test_clean_corpus_has_no_findings(self) -> None:
        """A tracked corpus without defects passes every check.

        Scenario: consistency-checker/check-documents/component/positive
        """
        repository = FakeRepository(
            {
                "README.md": "# Harness\n\nUse the supplemental kinds.\n",
                "tools/x.py": "drawio-design",
                "docs/old.md": "drawio-design\n",
                TERMS: "variant\tpreferred\nsupplementary\tsupplemental\n",
                MATRIX: "",
            }
        )
        status, out, err = self.run_main(repository)
        equal(self, (status, out, err), (0, ["ok - 0 findings\n"], []))
        equal(
            self,
            repository.calls,
            [
                "list /repo",
                "read /repo/README.md",
                f"read /repo/{MATRIX}",
                f"read /repo/{TERMS}",
            ],
        )

    def test_planted_defects_are_listed_with_their_count(self) -> None:
        """A stale term and a term variant each give one finding; exit 1.

        Scenario: consistency-checker/check-documents/component/negative
        """
        repository = FakeRepository(
            {
                "README.md": "# Harness\n\nUse drawio-design; supplementary.\n",
                TERMS: "variant\tpreferred\nsupplementary\tsupplemental\n",
                MATRIX: "",
            }
        )
        status, out, err = self.run_main(repository)
        equal(self, status, 1)
        equal(self, err, [])
        equal(self, len(out), 3)
        self.assertTrue(out[0].startswith("FAIL "))
        self.assertIn("drawio-design", "".join(out))
        self.assertIn("supplementary", "".join(out))
        equal(self, out[-1], "consistency: 2 findings (b 1, e 1)\n")

    def test_git_failure_is_reported_not_ignored(self) -> None:
        """A failing `git ls-files` is an input error: exit 2, nothing read.

        Scenario: consistency-checker/check-documents/component/negative
        """
        repository = FakeRepository(
            {"README.md": "# Harness\n"}, "git ls-files failed with exit 128"
        )
        status, out, err = self.run_main(repository)
        equal(
            self,
            (status, out, err),
            (2, [], ["consistency: git ls-files failed with exit 128\n"]),
        )
        equal(self, repository.calls, ["list /repo"])

    def test_granularity_through_port(self) -> None:
        """A complete register whose ids are all tagged reports 0 missing.

        Scenario: consistency-checker/report-granularity/component/positive
        """
        tags = "".join(f"    Scenario: {scenario}\n" for scenario in COMPLETE)
        rows = "".join(f"{scenario}\tunit/test_x.py::test_x\n" for scenario in COMPLETE)
        repository = FakeRepository(
            {
                REGISTER: "id\ttest\n" + rows,
                "tests/unit/test_x.py": test_file(tags),
                "tests/fixtures/test_old.py": test_file("    Scenario: x/y\n"),
                "tools/test_tool.py": test_file("    Scenario: x/z\n"),
            }
        )
        status, out, err = self.run_main(repository, "--granularity", REGISTER)
        equal(
            self,
            (status, out, err),
            (0, [f"ok - {COUNTS}, 0 missing\n"], []),
        )

    def test_granularity_defects_are_listed(self) -> None:
        """An untagged register id and an unregistered tag fail with exit 1.

        Scenario: consistency-checker/report-granularity/component/negative
        """
        rows = "".join(f"{scenario}\tunit/test_x.py::test_x\n" for scenario in COMPLETE)
        tags = "".join(f"    Scenario: {scenario}\n" for scenario in COMPLETE[1:])
        repository = FakeRepository(
            {
                REGISTER: "id\ttest\n" + rows,
                "tests/unit/test_x.py": test_file(
                    tags + "    Scenario: g/v/unit/positive\n"
                ),
            }
        )
        status, out, err = self.run_main(repository, "--granularity", REGISTER)
        equal(self, status, 1)
        equal(self, err, [])
        equal(
            self,
            out,
            [
                f"FAIL register id {COMPLETE[0]} has no Scenario tag\n",
                f"FAIL tag g/v/unit/positive at {TEST} has no register row\n",
                f"granularity: {COUNTS}, 2 missing\n",
            ],
        )

    def test_malformed_register_rejected(self) -> None:
        """A register without its header is an input error: exit 2.

        Scenario: consistency-checker/report-granularity/component/negative
        """
        repository = FakeRepository({REGISTER: "scenario\tpath\n"})
        status, out, err = self.run_main(repository, "--granularity", REGISTER)
        equal(
            self,
            (status, out, err),
            (
                2,
                [],
                ["consistency: scenario register: the header must be 'id<TAB>test'\n"],
            ),
        )


if __name__ == "__main__":
    unittest.main()
