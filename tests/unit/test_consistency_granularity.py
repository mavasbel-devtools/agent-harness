# ruff: noqa: CPY001, PT009, PT027
"""Unit tests of `tools.consistency.granularity`."""

from __future__ import annotations

import unittest
from typing import TypeVar

from tools.consistency.granularity import (
    missing,
    parse_register,
    scenario_tags,
    summary,
)

T = TypeVar("T")


def equal(case: unittest.TestCase, actual: T, expected: T) -> None:
    """Assert equality; `expected` is typed like `actual`."""
    case.assertEqual(actual, expected)


PYTHON_TESTS = '''
class T:
    def test_two(self):
        """Do two things.

        Scenario: f/u/unit/positive
        Scenario: f/u/unit/negative
        """

    async def test_async(self):
        """Scenario: live/git/positive"""

    def test_without_docstring(self):
        pass

    def helper(self):
        """Scenario: f/u/e2e/positive"""

    def test_text_only(self):
        """Not a Scenario: f/u/e2e/positive line."""
'''
SHELL_TESTS = (
    "# Scenario: f/u/e2e/negative\n"
    "check x\n"
    "  #  Scenario: f/u/component/positive  \n"
    "# Scenario:\n"
)
COMPLETE = [
    f"f/u/{tier}/{polarity}"
    for tier in ("unit", "component", "e2e")
    for polarity in ("positive", "negative")
] + ["live/git/positive", "live/git/negative"]


def register(*ids: str) -> list[dict[str, str]]:
    """Build register rows with a dummy test column."""
    return [{"id": scenario, "test": "t"} for scenario in ids]


class ParseRegisterTest(unittest.TestCase):
    """The register file format."""

    def test_rows_are_read_in_order(self) -> None:
        """Header `id<TAB>test`, then one row per scenario."""
        equal(
            self,
            parse_register('id\ttest\na/b/unit/positive\t"x::y\n'),
            [{"id": "a/b/unit/positive", "test": '"x::y'}],
        )
        equal(self, parse_register("id\ttest\n"), [])

    def test_malformed_register_is_rejected(self) -> None:
        """Missing or wrong header, wrong field count or empty field."""
        cases = {
            "": "the header must be",
            "id\tname\n": "the header must be",
            "id\tz\n": "the header must be",
            "id\ttest\nonly\n": "line 2: expected two non-empty fields",
            "id\ttest\na\tb\tc\n": "line 2: expected two",
            "id\ttest\na\tb\n\tb\n": "line 3: expected two",
            "id\ttest\na\t\n": "line 2: expected two",
        }
        for text, message in cases.items():
            with self.subTest(text=text), self.assertRaises(ValueError) as caught:
                parse_register(text)
            self.assertIn(message, str(caught.exception))


class ScenarioTagsTest(unittest.TestCase):
    """Tags in Python docstrings and shell comments."""

    def test_python_and_shell_tags(self) -> None:
        """Only test functions and whole tag lines count."""
        equal(
            self,
            scenario_tags({"unit/test_a.py": PYTHON_TESTS, "test.sh": SHELL_TESTS}),
            {
                "f/u/e2e/negative": ["test.sh:1"],
                "f/u/component/positive": ["test.sh:3"],
                "f/u/unit/positive": ["unit/test_a.py::test_two"],
                "f/u/unit/negative": ["unit/test_a.py::test_two"],
                "live/git/positive": ["unit/test_a.py::test_async"],
            },
        )

    def test_one_id_in_several_tests(self) -> None:
        """Every carrier of a tag is listed, in path order."""
        tag = '    """Scenario: a/b/unit/positive"""\n'
        sources = {"b.py": f"def test_b():\n{tag}", "a.py": f"def test_a():\n{tag}"}
        equal(
            self,
            scenario_tags(sources),
            {"a/b/unit/positive": ["a.py::test_a", "b.py::test_b"]},
        )

    def test_python_syntax_error_is_a_value_error(self) -> None:
        """A broken test file is reported with its path."""
        with self.assertRaises(ValueError) as caught:
            scenario_tags({"e2e/bad.py": "def (\n"})
        self.assertTrue(str(caught.exception).startswith("e2e/bad.py: "))


class MissingTest(unittest.TestCase):
    """Granularity defects."""

    def test_complete_register_has_no_missing(self) -> None:
        """Every use case has six rows, every live dependency two, all tagged.

        Scenario: consistency-checker/report-granularity/unit/positive
        """
        tags = {scenario: ["t"] for scenario in COMPLETE}
        equal(self, missing(register(*COMPLETE), tags), [])
        equal(
            self,
            summary(register(*COMPLETE)),
            "8 scenarios, 1 use cases, 1 live dependencies",
        )

    def test_missing_negative_orphan_tag_and_missing_tier_reported(self) -> None:
        """Each defect class gives its own line.

        Scenario: consistency-checker/report-granularity/unit/negative
        """
        rows = register(
            "f/u/unit/positive",
            "f/u/unit/positive",
            "f/u/component/positive",
            "f/u/component/negative",
            "f/u/e2e/positive",
            "live/git/positive",
            "Bad/id",
        )
        tags = {
            "f/u/unit/positive": ["a.py::test_a"],
            "f/u/component/positive": ["a.py::test_b"],
            "f/u/component/negative": ["a.py::test_c"],
            "live/git/positive": ["a.py::test_d"],
            "orphan/x/unit/positive": ["a.py::test_e", "b.py::test_f"],
            "Bad/id": ["a.py::test_g"],
        }
        equal(
            self,
            missing(rows, tags),
            [
                "register id Bad/id is malformed",
                "register row f/u/unit/positive t is listed twice",
                "register id f/u/e2e/positive has no Scenario tag",
                "tag orphan/x/unit/positive at a.py::test_e has no register row",
                "register lacks f/u/e2e/negative",
                "register lacks f/u/unit/negative",
                "register lacks live/git/negative",
            ],
        )
        equal(self, summary(rows), "7 scenarios, 1 use cases, 1 live dependencies")

    def test_one_id_with_several_tests_is_valid(self) -> None:
        """Rows that share an id but name different tests are no defect."""
        rows = [
            {"id": scenario, "test": test}
            for scenario in COMPLETE
            for test in ("a.py::test_a", "b.py::test_b")
        ]
        tags = {scenario: ["a.py::test_a", "b.py::test_b"] for scenario in COMPLETE}
        equal(self, missing(rows, tags), [])
        repeated = [*rows, {"id": "live/git/negative", "test": "b.py::test_b"}]
        equal(
            self,
            missing(repeated, tags),
            ["register row live/git/negative b.py::test_b is listed twice"],
        )

    def test_summary_counts_distinct_use_cases_and_dependencies(self) -> None:
        """Use cases of one feature and live dependencies are told apart."""
        rows = register(
            "f/u/unit/positive",
            "f/v/unit/positive",
            "g/u/unit/positive",
            "live/git/positive",
            "live/npm/positive",
        )
        equal(self, summary(rows), "5 scenarios, 3 use cases, 2 live dependencies")

    def test_empty_register_and_tags(self) -> None:
        """Nothing registered and nothing tagged is complete."""
        equal(self, missing([], {}), [])
        equal(self, summary([]), "0 scenarios, 0 use cases, 0 live dependencies")


if __name__ == "__main__":
    unittest.main()
