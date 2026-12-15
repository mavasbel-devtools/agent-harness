# ruff: noqa: CPY001, PT009, PT027
"""Unit tests of `tools.consistency.service` through its inbound port."""

from __future__ import annotations

import unittest
from pathlib import Path
from typing import TypeVar

from tools.consistency.ports import ConsistencyUseCases
from tools.consistency.service import TERMS, ConsistencyService

T = TypeVar("T")


def equal(case: unittest.TestCase, actual: T, expected: T) -> None:
    """Assert equality; `expected` is typed like `actual`."""
    case.assertEqual(actual, expected)


ROOT = Path("/repo")
MATRIX = "opencode/skills/workflow-planning/assets/templates/plans/selection-matrix.md"


class FakeRepository:
    """In-memory files; records every listing and read."""

    def __init__(self, files: dict[str, str]) -> None:
        """Keep the files, keyed by path relative to `ROOT`."""
        self.files = files
        self.calls: list[str] = []

    def list_files(self, root: Path) -> list[str]:
        """Return every path, as `git ls-files` would."""
        self.calls.append(f"list {root}")
        return list(self.files)

    def read_text(self, path: Path) -> str:
        """Return a file's text; raise FileNotFoundError when absent."""
        self.calls.append(f"read {path}")
        relative = path.relative_to(ROOT).as_posix()
        if relative not in self.files:
            raise FileNotFoundError(relative)
        return self.files[relative]


def service(repository: FakeRepository) -> ConsistencyUseCases:
    """Wire the service to the fake, typed as the port."""
    return ConsistencyService(repository.list_files, repository.read_text)


class PortTest(unittest.TestCase):
    """The inbound port the command line depends on."""

    def test_port_declares_the_two_use_cases(self) -> None:
        """The service implements every method the port declares."""
        declared = sorted(
            name for name in dir(ConsistencyUseCases) if not name.startswith("_")
        )
        equal(self, declared, ["check_documents", "granularity"])
        for name in declared:
            with self.subTest(method=name):
                self.assertTrue(hasattr(ConsistencyService, name))


class CheckDocumentsTest(unittest.TestCase):
    """`check_documents` reads the corpus and the terms, then runs the checks."""

    def test_findings_of_a_small_repository(self) -> None:
        """Only documents are read; the terms file feeds check (e)."""
        repository = FakeRepository(
            {
                "README.md": "Use drawio-design; supplementary.\n",
                "tools/x.py": "drawio-design",
                TERMS: "variant\tpreferred\nsupplementary\tsupplemental\n",
                MATRIX: "",
            }
        )
        equal(
            self,
            service(repository).check_documents(ROOT),
            [
                "(b) README.md:1: stale term 'drawio-design'",
                "(e) README.md:1: 'supplementary'; write 'supplemental'",
            ],
        )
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

    def test_missing_terms_file_raises(self) -> None:
        """An unreadable input is an error, not an empty result."""
        repository = FakeRepository({"README.md": ""})
        with self.assertRaises(FileNotFoundError):
            service(repository).check_documents(ROOT)


class GranularityTest(unittest.TestCase):
    """`granularity` reads the register and the tagged test files."""

    def test_register_against_tags(self) -> None:
        """Paths of tests are relative to `tests/`."""
        repository = FakeRepository(
            {
                "tests/scenario-register.tsv": "id\ttest\nlive/git/positive\tx\n",
                "tests/live/test_git.py": (
                    'def test_a():\n    """Scenario: live/git/positive"""\n'
                ),
                "tests/test.sh": "# Scenario: live/git/negative\n",
                "tools/test_x.py": "syntax error (",
            }
        )
        defects, counts = service(repository).granularity(
            ROOT, ROOT / "tests/scenario-register.tsv"
        )
        equal(
            self,
            defects,
            [
                "tag live/git/negative at test.sh:1 has no register row",
                "register lacks live/git/negative",
            ],
        )
        equal(self, counts, "1 scenarios, 0 use cases, 1 live dependencies")
        equal(
            self,
            repository.calls,
            [
                "read /repo/tests/scenario-register.tsv",
                "list /repo",
                "read /repo/tests/live/test_git.py",
                "read /repo/tests/test.sh",
            ],
        )


if __name__ == "__main__":
    unittest.main()
