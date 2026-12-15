# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The ownership marker reader and the single-path checks, over a fake filesystem."""

from __future__ import annotations

import stat
import unittest
from pathlib import Path
from typing import TYPE_CHECKING

from tests.fakes.filesystem import FakeFileSystem
from tools.framework_assets import inventory as assets

if TYPE_CHECKING:
    from collections.abc import Callable

SHA = "a" * 64
OTHER = "b" * 64
DATA_SHA = "3a6eb0790f39ac87c94f3856b2dd2c5d110e6811602261a9a923d3bb23adc8b7"
NAME = "skills/workflow-planning/SKILL.md"
TARGET = Path("/target")
MARKER = TARGET / ".agent-harness-installed"


def same(test: unittest.TestCase, actual: object, expected: list[object]) -> None:
    """Compare with a typed expected list."""
    test.assertEqual(actual, expected)


def entries(*rows: tuple[str, str]) -> assets.Entries:
    """Build a typed ownership inventory from (name, digest) rows."""
    result: assets.Entries = {}
    for name, checksum in rows:
        result.setdefault(name, set()).add(checksum)
    return result


class InventoryTests(unittest.TestCase):
    """Exercise inventory ownership and malformed-row handling."""

    def test_valid_rows_retain_multiple_digests_without_duplicates(self) -> None:
        """Retain every recorded digest without duplicate ownership rows."""
        text = f"{SHA}  {NAME}\n{SHA}  {NAME}\n{OTHER}  {NAME}\n"
        self.assertEqual(
            assets.parse_inventory(text), entries((NAME, SHA), (NAME, OTHER))
        )

    def test_invalid_rows_cannot_grant_ownership(self) -> None:
        """Reject malformed digests and escaping paths; later rows still count.

        Scenario: skill-asset-guard/check-ownership/unit/negative
        """
        valid = f"{OTHER}  skills/workflow-data/kept"
        for row in (
            "",
            "no separator",
            SHA,
            f"{SHA} {NAME}",
            f"bad  {NAME}",
            f"{'G' * 64}  {NAME}",
            f"{'A' * 64}  {NAME}",
            f"{SHA}  ",
            f"{SHA}  /outside",
            f"{SHA}  ../outside",
            f"{SHA}  skills/../../outside",
        ):
            with self.subTest(row=row):
                self.assertEqual(
                    assets.parse_inventory(row + "\n" + valid + "\n"),
                    entries(("skills/workflow-data/kept", OTHER)),
                )

    def test_digest_must_have_exactly_64_hex_characters(self) -> None:
        """Accept 64 hexadecimal characters; reject 63 and 65."""
        for checksum, expected in (
            ("a" * 63, entries()),
            ("a" * 65, entries()),
            ("0123456789abcdef" * 4, entries((NAME, "0123456789abcdef" * 4))),
        ):
            with self.subTest(length=len(checksum)):
                self.assertEqual(
                    assets.parse_inventory(checksum + "  " + NAME), expected
                )

    def test_name_keeps_text_after_the_first_separator(self) -> None:
        """Split once: a name may itself contain two spaces."""
        self.assertEqual(
            assets.parse_inventory(f"{SHA}  a  b\n"), entries(("a  b", SHA))
        )

    def test_marker_absence_does_not_open_any_file(self) -> None:
        """Treat a missing marker as an empty ownership record."""
        fs = FakeFileSystem()
        fs.add_dir(TARGET)
        self.assertEqual(assets.inventory(fs, TARGET), entries())
        same(self, fs.methods(), ["lstat"])

    def test_marker_regular_file_is_read(self) -> None:
        """Read ownership only from a regular marker, in the locale encoding."""
        fs = FakeFileSystem()
        fs.add_file(MARKER, f"{SHA}  {NAME}\r\n".encode())
        self.assertEqual(assets.inventory(fs, TARGET), entries((NAME, SHA)))
        same(self, fs.encodings, [(None, None)])

    def test_marker_symlink_and_special_file_fail(self) -> None:
        """Ownership evidence cannot be a link or a FIFO."""
        adds: list[Callable[[FakeFileSystem], Path]] = [
            lambda fs: fs.add_link(MARKER, "/foreign"),
            lambda fs: fs.add_fifo(MARKER),
        ]
        for add in adds:
            fs = FakeFileSystem()
            fs.add_file(Path("/foreign"), f"{SHA}  {NAME}\n".encode())
            add(fs)
            with (
                self.subTest(fs.nodes[MARKER].kind),
                self.assertRaisesRegex(
                    ValueError, "^expected owned regular file: /target/.agent-harness"
                ),
            ):
                assets.inventory(fs, TARGET)


class FilesystemPrimitiveTests(unittest.TestCase):
    """Exercise single-path checks."""

    def setUp(self) -> None:
        """Create an empty target."""
        self.fs = FakeFileSystem()
        self.fs.add_dir(TARGET)

    def test_kind_present_absent_and_permission_failure(self) -> None:
        """Distinguish absence from a permission error."""
        path = self.fs.add_file(TARGET / "file", perm=0o600)
        self.assertEqual(assets.kind(self.fs, path), stat.S_IFREG | 0o600)
        self.assertIsNone(assets.kind(self.fs, TARGET / "absent"))
        self.fs.before("lstat", path, PermissionError("denied"))
        with self.assertRaisesRegex(PermissionError, "denied"):
            assets.kind(self.fs, path)

    def test_regular_rejects_absent_directory_symlink_and_special(self) -> None:
        """Require regular files for digest evidence."""
        self.fs.add_dir(TARGET / "dir")
        self.fs.add_link(TARGET / "link", "file")
        self.fs.add_fifo(TARGET / "fifo")
        self.fs.add_file(TARGET / "file")
        assets.regular(self.fs, TARGET / "file")
        for name in ("absent", "dir", "link", "fifo"):
            with (
                self.subTest(name=name),
                self.assertRaisesRegex(
                    ValueError, "^expected owned regular file: /target/" + name + "$"
                ),
            ):
                assets.regular(self.fs, TARGET / name)

    def test_digest_hashes_only_regular_bytes(self) -> None:
        """Hash the exact file bytes."""
        path = self.fs.add_file(TARGET / "file", b"data")
        self.assertEqual(assets.digest(self.fs, path), DATA_SHA)
        self.fs.add_link(TARGET / "link", "file")
        with self.assertRaises(ValueError):
            assets.digest(self.fs, TARGET / "link")

    def test_identity_reads_device_and_inode(self) -> None:
        """Retain both device and inode identity, following links."""
        path = self.fs.add_dir(TARGET / "directory")
        inode = self.fs.nodes[path].inode
        self.assertEqual(assets.identity(self.fs, path), (1, inode))
        self.fs.add_link(TARGET / "link", "directory")
        self.assertEqual(assets.identity(self.fs, TARGET / "link"), (1, inode))

    def test_parent_checks_stop_at_target_and_reject_symlink(self) -> None:
        """Check every ancestor below the target, deepest first, and no other."""
        assets.parents(self.fs, TARGET / NAME, TARGET)
        same(
            self,
            self.fs.calls,
            [
                ("lstat", TARGET / "skills/workflow-planning"),
                ("lstat", TARGET / "skills"),
            ],
        )
        self.fs.add_dir(TARGET / "skills")
        self.fs.add_link(TARGET / "skills/workflow-planning", "/elsewhere")
        with self.assertRaisesRegex(
            ValueError, "^unsafe destination parent: /target/skills/workflow-planning$"
        ):
            assets.parents(self.fs, TARGET / NAME, TARGET)
        self.fs.nodes.pop(TARGET / "skills/workflow-planning")
        self.fs.nodes.pop(TARGET / "skills")
        self.fs.add_file(TARGET / "skills")
        with self.assertRaisesRegex(
            ValueError, "^unsafe destination parent: /target/skills$"
        ):
            assets.parents(self.fs, TARGET / "skills/file", TARGET)
        with self.assertRaises(NotADirectoryError):
            assets.parents(self.fs, TARGET / NAME, TARGET)

    def test_direct_child_has_no_parent_to_check(self) -> None:
        """A file directly in the target checks no ancestor."""
        assets.parents(self.fs, TARGET / "file", TARGET)
        same(self, self.fs.calls, [])

    def test_parent_walk_rejects_outside_or_traversal_before_filesystem_access(
        self,
    ) -> None:
        """Reject escaping names before touching the filesystem."""
        for path in (
            TARGET / "../outside",
            TARGET / "skills/../../outside",
            TARGET,
            Path("/outside/file"),
        ):
            with (
                self.subTest(path=path),
                self.assertRaisesRegex(
                    ValueError, "^destination is outside target: " + str(path) + "$"
                ),
            ):
                assets.parents(self.fs, path, TARGET)
        same(self, self.fs.calls, [])


if __name__ == "__main__":
    unittest.main()
