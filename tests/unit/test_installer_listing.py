# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The digest list text and the file helpers the installer shares."""

from __future__ import annotations

import errno
import hashlib
import unittest
from pathlib import Path

from tests.fakes.filesystem import FakeFileSystem
from tests.fakes.installer_fixture import same
from tools.installer import listing

SRC = Path("/src")
DST = Path("/dst")
LIST = DST / ".agent-harness-installed"
TEMPORARY = DST / ".agent-harness-installed.harness-tmp"


def digest(data: bytes) -> str:
    """Return the SHA-256 of the bytes."""
    return hashlib.sha256(data).hexdigest()


class ListTextTests(unittest.TestCase):
    """Parsing, merging and matching list text."""

    def test_merge_sorts_unique_in_c_order(self) -> None:
        """Merged lines are unique, non-empty and sorted by their bytes.

        Scenario: installation/digest-list/unit/positive
        """
        new = "b  B\n\na  é\na  Z"
        old = "a  Z\nc  a\n"
        same(self, listing.merge(new, old), "a  Z\na  é\nb  B\nc  a\n")
        same(self, listing.merge(new, None), "a  Z\na  é\nb  B\n")
        same(self, listing.merge("", None), "")
        same(self, listing.merge("x\udcff", ""), "x\udcff\n")

    def test_last_line_without_newline_is_ignored_like_read(self) -> None:
        """Only complete lines are read; blanks split the digest from the path.

        Scenario: installation/digest-list/unit/negative
        """
        same(self, listing.parse_list("d  a\npartial"), [("d", "a")])
        same(self, listing.parse_list(""), [])
        same(self, listing.parse_list("no-newline"), [])
        same(
            self,
            listing.parse_list(" \td\t  a b \t\n\n0  ../x\nonly\n"),
            [("d", "a b"), ("", ""), ("0", "../x"), ("only", "")],
        )

    def test_lines_and_entry_matches(self) -> None:
        """Lines drop empties; a match is one whole line."""
        same(self, listing.lines("a\n\nb", "", "c\n"), ["a", "b", "c"])
        self.assertTrue(listing.entry_matches("x  a\nd  a\n", "d", "a"))
        self.assertFalse(listing.entry_matches("dd  a\n", "d", "a"))
        self.assertFalse(listing.entry_matches("d  ab\n", "d", "a"))
        self.assertFalse(listing.entry_matches("d  a\n", "", "a"))

    def test_text_round_trips_every_byte(self) -> None:
        """Undecodable bytes survive decode and encode."""
        data = b"\xff  a\\cb\n"
        same(self, listing.decode(data), "\udcff  a\\cb\n")
        same(self, listing.encode(listing.decode(data)), data)
        same(self, listing.NEW_FILE_MODE, 0o666)
        same(self, (listing.RM, listing.CP, listing.MKDIR), ("rm", "cp", "mkdir"))

    def test_failed_names_the_command_file_and_reason(self) -> None:
        """The message is the shell command's: `{command}: {file}: {reason}`."""
        error = PermissionError(errno.EACCES, "Permission denied", "/d/x")
        same(self, str(listing.failed("cp", error)), "cp: /d/x: Permission denied")
        self.assertIsInstance(listing.failed("rm", error), listing.CommandError)


class FileHelperTests(unittest.TestCase):
    """Inventory, digests, list writes and removals over a fake tree."""

    def setUp(self) -> None:
        """Create an empty fake tree."""
        self.fs = FakeFileSystem()

    def test_source_inventory_lists_regular_files_in_c_order(self) -> None:
        """Regular files only, .DS_Store skipped, unreadable folders skipped."""
        self.fs.add_file(SRC / "b.md", b"b")
        self.fs.add_file(SRC / "-dash.md", b"-")
        self.fs.add_file(SRC / "B/x.md", b"x")
        self.fs.add_file(SRC / "a/.DS_Store", b"f")
        self.fs.add_file(SRC / "a/.DS_Storex", b"g")
        self.fs.add_file(SRC / "é.md", b"e")
        self.fs.add_link(SRC / "link.md", "/src/b.md")
        self.fs.add_link(SRC / "linked", "/src/B")
        self.fs.add_fifo(SRC / "fifo")
        self.fs.add_dir(SRC / "locked", 0o000)
        self.fs.add_file(SRC / "locked/hidden.md", b"h")
        expected = [
            digest(b"-") + "  -dash.md",
            digest(b"x") + "  B/x.md",
            digest(b"g") + "  a/.DS_Storex",
            digest(b"b") + "  b.md",
            digest(b"e") + "  é.md",
        ]
        same(self, listing.source_inventory(self.fs, SRC), "\n".join(expected))
        self.assertIn(("walk", SRC, False), self.fs.calls)

    def test_source_inventory_of_empty_or_missing_tree(self) -> None:
        """No file, empty text."""
        same(self, listing.source_inventory(self.fs, SRC), "")

    def test_file_digest_and_read_text_tolerate_unreadable_files(self) -> None:
        """An unreadable or missing file has digest "" and text ""."""
        self.fs.add_file(DST / "a", b"\xffa")
        self.fs.add_file(DST / "locked", b"x", perm=0o000)
        same(self, listing.file_digest(self.fs, DST / "a"), digest(b"\xffa"))
        same(self, listing.read_text(self.fs, DST / "a"), "\udcffa")
        for path in (DST / "locked", DST / "missing", DST):
            with self.subTest(path=path):
                same(self, listing.file_digest(self.fs, path), "")
                same(self, listing.read_text(self.fs, path), "")

    def test_write_list_goes_through_the_temporary_file(self) -> None:
        """A stale temporary file is removed, then created and renamed."""
        self.fs.add_file(TEMPORARY, b"stale")
        self.fs.add_file(LIST, b"old")
        listing.write_list(self.fs, LIST, "d  \udcff\n")
        same(self, self.fs.data(LIST), b"d  \xff\n")
        self.assertNotIn(str(TEMPORARY), self.fs.names())
        same(
            self,
            self.fs.calls,
            [
                ("unlink", TEMPORARY),
                ("create_exclusive", TEMPORARY, 0o666, False),
                ("replace", TEMPORARY, LIST),
            ],
        )

    def test_remove_if_present_is_rm_f(self) -> None:
        """A missing file is fine; any other failure is `rm`'s error."""
        self.fs.add_file(DST / "a")
        self.fs.add_dir(DST / "folder")
        listing.remove_if_present(self.fs, DST / "a")
        listing.remove_if_present(self.fs, DST / "missing")
        self.assertNotIn(str(DST / "a"), self.fs.names())
        with self.assertRaises(listing.CommandError) as caught:
            listing.remove_if_present(self.fs, DST / "folder")
        same(self, str(caught.exception), "rm: /dst/folder: fake EPERM")
        self.assertIsInstance(caught.exception.__cause__, PermissionError)

    def test_remove_empty_parents_stops_at_first_failure(self) -> None:
        """Folders go deepest first; the first that cannot go stops the chain."""
        self.fs.add_dir(DST / "skills/a/b/c")
        self.fs.add_file(DST / "skills/a/keep")
        same(
            self,
            listing.remove_empty_parents(self.fs, DST, "skills/a/b/c/x.md"),
            ["skills/a/b/c", "skills/a/b"],
        )
        self.assertIn(str(DST / "skills/a"), self.fs.names())
        # A missing folder stops the chain too, even when its parent is empty.
        self.fs.add_dir(DST / "skills/e")
        same(self, listing.remove_empty_parents(self.fs, DST, "skills/e/gone/x.md"), [])
        self.assertIn(str(DST / "skills/e"), self.fs.names())
        same(self, listing.remove_empty_parents(self.fs, DST, "skills/x"), [])


if __name__ == "__main__":
    unittest.main()
