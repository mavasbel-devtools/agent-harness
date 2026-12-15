# ruff: noqa: CPY001, PT009
"""Unit tests of `tools.consistency.headings`."""

from __future__ import annotations

import unittest
from typing import TypeVar

from tools.consistency.headings import (
    heading_levels,
    headings,
    normalize,
    numbered_sections,
    prose_lines,
    resolve,
)

T = TypeVar("T")


def equal(case: unittest.TestCase, actual: T, expected: T) -> None:
    """Assert equality; `expected` is typed like `actual`."""
    case.assertEqual(actual, expected)


FENCED = "a\n```sh\n# not a heading\n```\n  ~~~\nb\n~~~\nc\n"
AGENTS = (
    "# 7. Title of the file\n"
    "1. **Top level item**\n"
    "## Owners\n"
    "1. **Not numbered**\n"
    "## 1. The standard\n"
    "1. **100 % certain.** text\n"
    "2. plain item\n"
    "   3. nested item\n"
    "- 4. bullet\n"
    "### 2. Deeper\n"
    "1. **After a level-3 heading**\n"
    "## 8. Documents: `docs/` is the project directory\n"
    "4. **Never delegate:** text\n"
    "```\n"
    "5. **Fenced**\n"
    "```\n"
)
INDEX: dict[str, list[str]] = {
    "a.md": ["8. Documents: `docs/` x", "Review loop."],
    "b.md": [],
}


class ProseLinesTest(unittest.TestCase):
    """Lines outside fenced code."""

    def test_fenced_lines_are_skipped(self) -> None:
        """Both fence styles, indented or not, open and close a block."""
        equal(self, prose_lines(FENCED), [(1, "a"), (8, "c")])

    def test_text_without_fences_keeps_every_line(self) -> None:
        """Numbering starts at 1."""
        equal(self, prose_lines("x\ny"), [(1, "x"), (2, "y")])


class HeadingsTest(unittest.TestCase):
    """ATX headings and their levels."""

    def test_levels_and_closing_hashes(self) -> None:
        """Closing hashes and fenced headings are not part of the result."""
        text = "# One\n## Two ##\n###### Six\n####### Seven\n#None\n```\n# In\n```\n"
        equal(
            self,
            heading_levels(text),
            [(1, "#", "One"), (2, "##", "Two"), (3, "######", "Six")],
        )
        equal(self, headings(text), ["One", "Two", "Six"])

    def test_heading_with_trailing_punctuation_keeps_it(self) -> None:
        """Punctuation is removed only by `normalize`."""
        equal(self, headings("## Review loop.\n"), ["Review loop."])


class NormalizeTest(unittest.TestCase):
    """Comparable heading text."""

    def test_markup_number_and_punctuation_removed(self) -> None:
        """Backticks, bold, leading numbers, end punctuation and case go."""
        equal(self, normalize("8. Documents: `docs/` here"), "documents: docs/ here")
        equal(self, normalize("**Gate**."), "gate")
        equal(self, normalize("  8.4  Review   loop!? "), "review loop")
        equal(self, normalize("8.4.1 Deep"), "deep")
        equal(self, normalize("8 Plain"), "plain")
        equal(self, normalize("Version 2.0 notes"), "version 2.0 notes")


class ResolveTest(unittest.TestCase):
    """Section-reference resolution."""

    def test_full_and_short_titles_resolve(self) -> None:
        """A heading answers to its whole text and to its text before ':'."""
        self.assertTrue(resolve("a.md#Documents", INDEX))
        self.assertTrue(resolve("a.md#documents: docs/ x", INDEX))
        self.assertTrue(resolve("a.md#Review loop", INDEX))

    def test_unknown_title_or_document_fails(self) -> None:
        """Absent headings and documents do not resolve."""
        self.assertFalse(resolve("a.md#Docs", INDEX))
        self.assertFalse(resolve("a.md#x", INDEX))
        self.assertFalse(resolve("b.md#Review loop", INDEX))
        self.assertFalse(resolve("c.md#Review loop", INDEX))


class NumberedSectionsTest(unittest.TestCase):
    """AGENTS-style section numbers."""

    def test_level_two_sections_and_their_top_level_items(self) -> None:
        """Only "## N." headings open a section; only their top items count."""
        equal(
            self,
            numbered_sections(AGENTS),
            {
                "1": "The standard",
                "1.1": "100 % certain",
                "1.2": "",
                "8": "Documents",
                "8.4": "Never delegate",
            },
        )

    def test_text_without_sections_is_empty(self) -> None:
        """Items before any numbered section are ignored."""
        equal(self, numbered_sections("1. **Item**\n"), {})


if __name__ == "__main__":
    unittest.main()
