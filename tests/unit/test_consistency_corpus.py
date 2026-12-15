# ruff: noqa: CPY001, PT009
"""Unit tests of `tools.consistency.corpus`."""

from __future__ import annotations

import unittest
from typing import TypeVar

from tools.consistency.corpus import scenario_sources, tracked_documents

T = TypeVar("T")


def equal(case: unittest.TestCase, actual: T, expected: T) -> None:
    """Assert equality; `expected` is typed like `actual`."""
    case.assertEqual(actual, expected)


PATHS = [
    "README.md",
    "opencode/a.yaml",
    "opencode/b.yml",
    "opencode/c.graphql",
    "opencode/d.drawio",
    "opencode/d.drawio.svg",
    "opencode/e.json",
    "docs/plan.md",
    "tests/fixtures/old.md",
    "tests/fixtures/test_old.py",
    "tests/test.sh",
    "tests/test-tiers.sh",
    "tests/unit/test_a.py",
    "tests/unit/helper.py",
    "tests/scenario-register.tsv",
    "tools/test_tool.py",
    "tests/e2e/test_b.sh",
    "tests/e2e/test_c.md",
]


class CorpusTest(unittest.TestCase):
    """Which tracked files are read."""

    def test_documents_are_markdown_yaml_graphql_and_drawio_outside_docs(self) -> None:
        """Sorted; `docs/` and `tests/fixtures/` are left out."""
        equal(
            self,
            tracked_documents(PATHS),
            [
                "README.md",
                "opencode/a.yaml",
                "opencode/b.yml",
                "opencode/c.graphql",
                "opencode/d.drawio",
                "tests/e2e/test_c.md",
            ],
        )

    def test_scenario_sources_are_test_scripts_under_tests(self) -> None:
        """Python and shell files named `test*` below `tests/`, no fixtures."""
        equal(
            self,
            scenario_sources(PATHS),
            [
                "tests/e2e/test_b.sh",
                "tests/test-tiers.sh",
                "tests/test.sh",
                "tests/unit/test_a.py",
            ],
        )

    def test_nothing_tracked(self) -> None:
        """An empty listing gives empty selections."""
        equal(self, tracked_documents([]), [])
        equal(self, scenario_sources([]), [])


if __name__ == "__main__":
    unittest.main()
