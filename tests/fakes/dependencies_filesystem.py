# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The in-memory filesystem with the copy, removal and temporary operations.

Dependency provisioning stages packages in temporary directories, copies trees
and removes them, which the shared fake rejects. Semantics follow shutil and
tempfile: copyfile follows links and copies bytes only, copytree copies
permission bits and keeps links only when asked, rmtree refuses a link, a
temporary directory is private and its removal ignores a vanished directory.
"""

from __future__ import annotations

import errno
from contextlib import contextmanager
from typing import TYPE_CHECKING

from tests.fakes.filesystem import FakeFileSystem, Node, _error

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

    from tools.common.ports import FileStat

PRIVATE = 0o700
NEW_FILE = 0o644


class DependencyFileSystem(FakeFileSystem):
    """FakeFileSystem plus copyfile, copytree, rmtree and temporary directories."""

    def __init__(self) -> None:
        """Create the tree; temporary directory names are numbered from 1."""
        super().__init__()
        self.temporary_count = 0
        self.mtimes: dict[Path, float] = {}

    def stat(self, path: Path) -> FileStat:
        """Return the entry's status; mtimes overrides the modification time."""
        status = super().stat(path)
        return status._replace(mtime=self.mtimes.get(path, status.mtime))

    def resolve(self, path: Path) -> Path:
        """Resolve like Path.resolve(): a missing tail is appended unresolved."""
        self._enter("resolve", path)
        return self._loose(path)

    def _loose(self, path: Path) -> Path:
        try:
            return self._real(path, follow=True)
        except FileNotFoundError:
            return self._loose(path.parent) / path.name

    def is_symlink(self, path: Path) -> bool:
        """Return False, like Path.is_symlink(), when a parent is missing."""
        try:
            return super().is_symlink(path)
        except (FileNotFoundError, NotADirectoryError):
            return False

    def _file_node(self, path: Path) -> Node:
        node = self._get(path, follow=True)
        if node.kind == "dir":
            raise _error(IsADirectoryError, errno.EISDIR, path)
        return node

    def copyfile(self, source: Path, target: Path) -> None:
        """Copy the bytes of a file, following links at both ends."""
        self._enter("copyfile", source, target)
        data = self._file_node(source).data
        real = self._parent_for_write(self._real(target, follow=True))
        node = self.nodes.get(real) or self._node("file", NEW_FILE)
        node.data = data
        self.nodes[real] = node

    def copytree(
        self, source: Path, target: Path, *, symlinks: bool, dirs_exist_ok: bool
    ) -> None:
        """Copy a tree like shutil.copytree, recording one call."""
        self._enter("copytree", source, target, symlinks, dirs_exist_ok)
        self._copytree(source, target, symlinks=symlinks, dirs_exist_ok=dirs_exist_ok)

    def _copytree(
        self, source: Path, target: Path, *, symlinks: bool, dirs_exist_ok: bool
    ) -> None:
        directory = self._get(source, follow=True)
        if directory.kind != "dir":
            raise _error(NotADirectoryError, errno.ENOTDIR, source)
        self._mkdir(target, 0o777, parents=True, exist_ok=dirs_exist_ok)
        real = self._real(source, follow=True)
        for child in sorted(path for path in self.nodes if path.parent == real != path):
            node = self.nodes[child]
            destination = target / child.name
            if node.kind == "link" and symlinks:
                copy = self._node("link", 0o777)
                copy.target = node.target
                self.nodes[self._parent_for_write(destination)] = copy
            elif self._get(source / child.name, follow=True).kind == "dir":
                self._copytree(
                    source / child.name,
                    destination,
                    symlinks=symlinks,
                    dirs_exist_ok=False,
                )
            else:
                original = self._file_node(source / child.name)
                copy = self._node("file", original.perm)
                copy.data = original.data
                self.nodes[self._parent_for_write(destination)] = copy

    def rmtree(self, path: Path) -> None:
        """Remove a directory tree; a link or a missing path raises."""
        self._enter("rmtree", path)
        self._rmtree(path)

    def _rmtree(self, path: Path) -> None:
        real = self._parent_for_write(path)
        node = self.nodes.get(real)
        if node is None:
            raise _error(FileNotFoundError, errno.ENOENT, path)
        if node.kind == "link":
            message = "Cannot call rmtree on a symbolic link"
            raise OSError(message)
        for other in [other for other in self.nodes if real in other.parents]:
            del self.nodes[other]
        del self.nodes[real]

    def make_temp_dir(self, prefix: str, parent: Path) -> Path:
        """Create a private directory named prefix plus a counter below parent."""
        self._enter("make_temp_dir", parent, prefix)
        return self._temporary(prefix, parent)

    def _temporary(self, prefix: str, parent: Path) -> Path:
        self.temporary_count += 1
        path = parent / (prefix + str(self.temporary_count))
        self._mkdir(path, PRIVATE, parents=False, exist_ok=False)
        self.nodes[self._real(path, follow=False)].perm = PRIVATE
        return path

    @contextmanager
    def temporary_directory(self, prefix: str, parent: Path) -> Iterator[Path]:
        """Provide a private directory, removed on exit unless already gone."""
        self._enter("temporary_directory", parent, prefix)
        path = self._temporary(prefix, parent)
        try:
            yield path
        finally:
            self.calls.append(("temporary_cleanup", path))
            if self._real(path, follow=False) in self.nodes:
                self._rmtree(path)
