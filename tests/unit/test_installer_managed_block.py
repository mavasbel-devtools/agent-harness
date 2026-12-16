# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 asks for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The tool-managed block of AGENTS.md, compared like the former shell."""

from __future__ import annotations

import unittest

from tests.fakes.installer_fixture import same
from tools.installer import managed_block

MARKER = "<!-- TOOL-MANAGED BLOCK -->"


class ManagedBlockTests(unittest.TestCase):
    """Marker detection and the tail from the marker to the end."""

    def test_tail_matches_sed_from_marker_to_end(self) -> None:
        """The tail starts at the first marker line; trailing newlines go.

        Scenario: installation/protect-managed-block/unit/positive
        """
        same(self, managed_block.MARKER, MARKER)
        text = f"rules\n{MARKER}\nblock\n{MARKER}\nmore\n\n\n"
        same(self, managed_block.tail(text), f"{MARKER}\nblock\n{MARKER}\nmore")
        same(self, managed_block.tail(MARKER), MARKER)
        same(self, managed_block.tail(f"a\n{MARKER}\n\nb\n"), f"{MARKER}\n\nb")
        self.assertTrue(managed_block.has_marker(f"a\n{MARKER}\nb"))

    def test_marker_must_be_a_whole_line(self) -> None:
        """A marker inside a longer line is no marker; no marker, empty tail.

        Scenario: installation/protect-managed-block/unit/negative
        """
        for text in (f" {MARKER}", f"{MARKER} ", f"x{MARKER}\n", "", "rules\n"):
            with self.subTest(text=text):
                self.assertFalse(managed_block.has_marker(text))
                same(self, managed_block.tail(text), "")


if __name__ == "__main__":
    unittest.main()
