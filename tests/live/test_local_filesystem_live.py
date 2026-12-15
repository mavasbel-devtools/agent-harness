# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""LocalFileSystem against the real filesystem, in a run-owned directory."""

import os
import stat
import tempfile
import unittest
from pathlib import Path

from tools.common.local_filesystem import LocalFileSystem


class LocalFileSystemLiveTests(unittest.TestCase):
    """Each port method calls the operating system as the standard library does."""

    def setUp(self) -> None:
        """Create a run-owned directory and remove it afterwards."""
        self.root = Path(tempfile.mkdtemp(prefix="local-filesystem-live-")).resolve()
        self.addCleanup(self.cleanup)
        self.fs = LocalFileSystem()

    def cleanup(self) -> None:
        """Restore permissions, remove the directory and prove it is gone."""
        self.root.chmod(0o700)
        for directory, children, _ in os.walk(self.root):
            for child in children:
                (Path(directory) / child).chmod(0o700)
        self.fs.rmtree(self.root)
        self.assertFalse(self.root.exists())

    def test_exclusive_create_link_replace_walk_round_trip(self) -> None:
        """Create, link, replace, list, copy and remove real entries.

        Scenario: live/filesystem/positive
        """
        fs, root = self.fs, self.root
        fs.mkdir(root / "a/b", parents=True)
        fs.mkdir(root / "a/b", parents=True, exist_ok=True)
        fs.create_exclusive(root / "a/b/one", b"one\r\ntwo", 0o640, sync=True)
        fs.create_exclusive(root / "a/two", b"2", 0o600, sync=False)
        status = fs.lstat(root / "a/b/one")
        self.assertIsNotNone(status)
        assert status is not None  # noqa: S101 - narrows the type for mypy
        self.assertEqual(stat.S_IMODE(status.mode), 0o640)
        self.assertTrue(stat.S_ISREG(status.mode))
        self.assertEqual(status.size, 8)
        self.assertEqual(fs.stat(root / "a/b/one").inode, status.inode)
        self.assertEqual(fs.read_bytes(root / "a/b/one"), b"one\r\ntwo")
        self.assertEqual(
            fs.read_text(root / "a/b/one", encoding=None, newline=None), "one\ntwo"
        )
        self.assertEqual(
            fs.read_text(root / "a/b/one", encoding="utf-8", newline=""), "one\r\ntwo"
        )
        fs.link(root / "a/two", root / "a/linked")
        self.assertEqual(
            fs.stat(root / "a/linked").inode, fs.stat(root / "a/two").inode
        )
        fs.symlink("b/one", root / "a/symlink")
        self.assertTrue(fs.is_symlink(root / "a/symlink"))
        self.assertEqual(fs.readlink(root / "a/symlink"), "b/one")
        self.assertEqual(fs.resolve(root / "a/symlink"), root / "a/b/one")
        self.assertTrue(fs.is_file(root / "a/symlink"))
        self.assertTrue(fs.is_dir(root / "a/b"))
        self.assertTrue(fs.exists(root / "a/two"))
        fs.replace(root / "a/two", root / "a/b/one")
        self.assertEqual(fs.read_bytes(root / "a/b/one"), b"2")
        fs.write_text(root / "a/text", "text")
        self.assertEqual(fs.read_bytes(root / "a/text"), b"text")
        fs.chmod(root / "a/text", 0o400)
        self.assertEqual(stat.S_IMODE(fs.stat(root / "a/text").mode), 0o400)
        fs.fsync_directory(root / "a")
        walked = [
            (Path(d), sorted(n), sorted(f)) for d, n, f in fs.walk(root, strict=True)
        ]
        none: list[str] = []
        first: tuple[Path, list[str], list[str]] = (root, ["a"], none)
        second: tuple[Path, list[str], list[str]] = (
            root / "a",
            ["b"],
            ["linked", "symlink", "text"],
        )
        top: list[tuple[Path, list[str], list[str]]] = [first, second]
        self.assertEqual(walked[:2], top)
        names = ["a", "a/b", "a/b/one", "a/linked", "a/symlink", "a/text"]
        found = [str(path.relative_to(root)) for path in fs.rglob(root, "*")]
        found.sort()
        self.assertEqual(found, names)
        fs.unlink(root / "a/linked")
        self.assertIsNone(fs.lstat(root / "a/linked"))

    def test_copy_and_temporary_directories_round_trip(self) -> None:
        """Copy files and trees, and create private temporary directories.

        Scenario: live/filesystem/positive
        """
        fs, root = self.fs, self.root
        fs.mkdir(root / "a")
        fs.write_text(root / "a/text", "text")
        fs.symlink("text", root / "a/symlink")
        fs.copyfile(root / "a/text", root / "copy")
        self.assertEqual(fs.read_bytes(root / "copy"), b"text")
        fs.copytree(root / "a", root / "tree", symlinks=True, dirs_exist_ok=False)
        self.assertTrue(fs.is_symlink(root / "tree/symlink"))
        fs.copytree(root / "a", root / "tree", symlinks=False, dirs_exist_ok=True)
        self.assertEqual(fs.read_bytes(root / "tree/text"), b"text")
        temporary = fs.make_temp_dir("made-", root)
        self.assertTrue(temporary.name.startswith("made-"))
        with fs.temporary_directory("context-", root) as context:
            self.assertTrue(fs.is_dir(context))
            self.assertEqual(context.parent, root)
        self.assertFalse(fs.exists(context))
        fs.rmdir(temporary)
        self.assertFalse(fs.exists(temporary))

    def test_existing_target_and_read_only_directory_raise_os_errors(self) -> None:
        """Every failure raises what the standard-library call raises.

        Scenario: live/filesystem/negative
        """
        fs, root = self.fs, self.root
        fs.create_exclusive(root / "file", b"keep", 0o644, sync=False)
        with self.assertRaises(FileExistsError):
            fs.create_exclusive(root / "file", b"new", 0o644, sync=False)
        self.assertEqual(fs.read_bytes(root / "file"), b"keep")
        with self.assertRaises(TypeError):
            fs.create_exclusive(root / "bad", "text", 0o644, sync=False)  # type: ignore[arg-type]
        self.assertIsNone(fs.lstat(root / "bad"))
        with self.assertRaises(FileExistsError):
            fs.link(root / "file", root / "file")
        with self.assertRaises(FileNotFoundError):
            fs.stat(root / "absent")
        with self.assertRaises(NotADirectoryError):
            fs.lstat(root / "file/child")
        locked = root / "locked"
        fs.mkdir(locked, 0o700)
        fs.create_exclusive(locked / "inner", b"", 0o644, sync=False)
        fs.chmod(locked, 0o500)
        with self.assertRaises(PermissionError):
            fs.create_exclusive(locked / "new", b"", 0o644, sync=False)
        fs.chmod(locked, 0o000)
        with self.assertRaises(PermissionError):
            list(fs.walk(locked, strict=True))
        self.assertEqual(len(list(fs.walk(locked, strict=False))), 0)
        with self.assertRaises(FileExistsError):
            fs.mkdir(root / "file", exist_ok=True)


if __name__ == "__main__":
    unittest.main()
