# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""An in-memory FileSystem port for unit and component tests.

Paths are absolute. Modes, inodes, hard links, symbolic links (followed in
intermediate components and, where the real call follows them, in the final
one), permission bits and FIFOs are modelled. Every call is recorded in
`calls`; `before` runs a hook (a callable, or an exception to raise) ahead of
one method on one path. Methods no guard test needs reject the call.
"""

from __future__ import annotations

import errno
import stat
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, NoReturn, Union

from tools.common.ports import FileStat

if TYPE_CHECKING:
    from contextlib import AbstractContextManager

Hook = Union[Callable[[], object], BaseException]
LINK_LIMIT = 40
KINDS: Mapping[str, int] = {
    "dir": stat.S_IFDIR,
    "file": stat.S_IFREG,
    "link": stat.S_IFLNK,
    "fifo": stat.S_IFIFO,
}


class Node:
    """One inode: its kind, bytes or link target, and permission bits."""

    def __init__(self, kind: str, inode: int, perm: int) -> None:
        """Create an empty node of the given kind."""
        self.kind = kind
        self.inode = inode
        self.perm = perm
        self.data = b""
        self.target = ""

    def mode(self) -> int:
        """Return the st_mode value: type bits and permission bits."""
        return KINDS[self.kind] | self.perm


def _error(kind: type[OSError], code: int, path: Path) -> OSError:
    return kind(code, "fake " + errno.errorcode[code], str(path))


class FakeFileSystem:
    """An in-memory tree implementing the FileSystem port."""

    def __init__(self) -> None:
        """Create a tree holding only the root directory."""
        self.nodes: dict[Path, Node] = {}
        self.calls: list[tuple[object, ...]] = []
        self.hooks: dict[tuple[str, Path], Hook] = {}
        self.encodings: list[tuple[str | None, str | None]] = []
        self._next_inode = 1
        self.nodes[Path("/")] = self._node("dir", 0o755)

    # Fixture helpers (not part of the port).

    def _node(self, kind: str, perm: int) -> Node:
        self._next_inode += 1
        return Node(kind, self._next_inode, perm)

    def _parents(self, path: Path) -> None:
        for parent in reversed(path.parents):
            self.nodes.setdefault(parent, self._node("dir", 0o755))

    def add_dir(self, path: Path, perm: int = 0o755) -> Path:
        """Create a directory and any missing parents."""
        self._parents(path)
        self.nodes[path] = self._node("dir", perm)
        return path

    def add_file(
        self, path: Path, data: bytes = b"original", perm: int = 0o644
    ) -> Path:
        """Create a regular file and any missing parent directories."""
        self._parents(path)
        node = self._node("file", perm)
        node.data = data
        self.nodes[path] = node
        return path

    def add_link(self, path: Path, target: str) -> Path:
        """Create a symbolic link and any missing parent directories."""
        self._parents(path)
        node = self._node("link", 0o777)
        node.target = target
        self.nodes[path] = node
        return path

    def add_fifo(self, path: Path) -> Path:
        """Create a FIFO and any missing parent directories."""
        self._parents(path)
        self.nodes[path] = self._node("fifo", 0o644)
        return path

    def before(self, method: str, path: Path, hook: Hook) -> None:
        """Run the hook, or raise the exception, before method on path."""
        self.hooks[method, path] = hook

    def data(self, path: Path) -> bytes:
        """Return a regular file's bytes without recording a call."""
        return self.nodes[path].data

    def names(self) -> list[str]:
        """Return every path in the tree, sorted, without recording a call."""
        return sorted(str(path) for path in self.nodes)

    def methods(self) -> list[object]:
        """Return the recorded method names in call order."""
        return [call[0] for call in self.calls]

    def _enter(self, method: str, path: Path, *details: object) -> None:
        self.calls.append((method, path, *details))
        hook = self.hooks.get((method, path))
        if isinstance(hook, BaseException):
            raise hook
        if hook is not None:
            hook()

    def _real(self, path: Path, *, follow: bool, depth: int = 0) -> Path:
        """Resolve links in intermediate (and optionally final) components."""
        if depth > LINK_LIMIT:
            raise _error(OSError, errno.ELOOP, path)
        current = Path("/")
        names = path.parts[1:]
        for index, name in enumerate(names):
            last = index == len(names) - 1
            parent = self.nodes[current]
            if parent.kind != "dir":
                raise _error(NotADirectoryError, errno.ENOTDIR, path)
            if not parent.perm & stat.S_IXUSR:
                raise _error(PermissionError, errno.EACCES, path)
            if name == "..":
                current = current.parent
                continue
            candidate = current / name
            node = self.nodes.get(candidate)
            if node is None:
                if last:
                    return candidate
                raise _error(FileNotFoundError, errno.ENOENT, path)
            if node.kind == "link" and (follow or not last):
                current = self._real(
                    candidate.parent / node.target, follow=True, depth=depth + 1
                )
                if current not in self.nodes and not last:
                    raise _error(FileNotFoundError, errno.ENOENT, path)
                continue
            current = candidate
        return current

    def _get(self, path: Path, *, follow: bool) -> Node:
        node = self.nodes.get(self._real(path, follow=follow))
        if node is None:
            raise _error(FileNotFoundError, errno.ENOENT, path)
        return node

    def _parent_for_write(self, path: Path) -> Path:
        parent = self._real(path.parent, follow=True)
        node = self.nodes.get(parent)
        if node is None:
            raise _error(FileNotFoundError, errno.ENOENT, path)
        if node.kind != "dir":
            raise _error(NotADirectoryError, errno.ENOTDIR, path)
        if not node.perm & stat.S_IWUSR:
            raise _error(PermissionError, errno.EACCES, path)
        return parent / path.name

    def _status(self, node: Node) -> FileStat:
        return FileStat(node.mode(), 1, node.inode, len(node.data), 0.0)

    # The FileSystem port.

    def lstat(self, path: Path) -> FileStat | None:
        """Return the entry's status without following a link, None when absent."""
        self._enter("lstat", path)
        try:
            node = self.nodes.get(self._real(path, follow=False))
        except FileNotFoundError:
            return None
        return None if node is None else self._status(node)

    def stat(self, path: Path) -> FileStat:
        """Return the entry's status, following links."""
        self._enter("stat", path)
        return self._status(self._get(path, follow=True))

    def _kind(self, path: Path) -> str:
        try:
            return self._get(path, follow=True).kind
        except (FileNotFoundError, NotADirectoryError):
            return ""

    def exists(self, path: Path) -> bool:
        """Return whether the path exists, following links."""
        self._enter("exists", path)
        return self._kind(path) != ""

    def is_file(self, path: Path) -> bool:
        """Return whether the path is a regular file, following links."""
        self._enter("is_file", path)
        return self._kind(path) == "file"

    def is_dir(self, path: Path) -> bool:
        """Return whether the path is a directory, following links."""
        self._enter("is_dir", path)
        return self._kind(path) == "dir"

    def is_symlink(self, path: Path) -> bool:
        """Return whether the path is a symbolic link."""
        self._enter("is_symlink", path)
        node = self.nodes.get(self._real(path, follow=False))
        return node is not None and node.kind == "link"

    def resolve(self, path: Path) -> Path:
        """Return the path with every link resolved."""
        self._enter("resolve", path)
        return self._real(path, follow=True)

    def read_bytes(self, path: Path) -> bytes:
        """Return the file's bytes."""
        self._enter("read_bytes", path)
        node = self._get(path, follow=True)
        if node.kind == "dir":
            raise _error(IsADirectoryError, errno.EISDIR, path)
        if not node.perm & stat.S_IRUSR:
            raise _error(PermissionError, errno.EACCES, path)
        return node.data

    def read_text(
        self, path: Path, *, encoding: str | None, newline: str | None
    ) -> str:
        """Return the file's text; None decodes as UTF-8 and joins line endings."""
        self.encodings.append((encoding, newline))
        text = self.read_bytes(path).decode(encoding or "utf-8")
        if newline is None:
            text = text.replace("\r\n", "\n").replace("\r", "\n")
        return text

    def write_text(self, path: Path, text: str) -> None:
        """Truncate or create the file and write the text as UTF-8."""
        self._enter("write_text", path)
        real = self._parent_for_write(self._real(path, follow=True))
        node = self.nodes.get(real) or self._node("file", 0o644)
        node.data = text.encode()
        self.nodes[real] = node

    def create_exclusive(
        self, path: Path, data: bytes, mode: int, *, sync: bool
    ) -> None:
        """Create a new file (never through an existing link) holding the data."""
        self._enter("create_exclusive", path, mode, sync)
        real = self._parent_for_write(path)
        if real in self.nodes:
            raise _error(FileExistsError, errno.EEXIST, path)
        node = self._node("file", mode)
        node.data = data
        self.nodes[real] = node

    def replace(self, source: Path, target: Path) -> None:
        """Rename source over target."""
        self._enter("replace", source, target)
        old = self._parent_for_write(source)
        new = self._parent_for_write(target)
        if old not in self.nodes:
            raise _error(FileNotFoundError, errno.ENOENT, source)
        if new in self.nodes and self.nodes[new].kind == "dir":
            raise _error(IsADirectoryError, errno.EISDIR, target)
        self.nodes[new] = self.nodes.pop(old)

    def link(self, source: Path, target: Path) -> None:
        """Create the hard link target to source; fail when target exists."""
        self._enter("link", source, target)
        node = self._get(source, follow=False)
        new = self._parent_for_write(target)
        if new in self.nodes:
            raise _error(FileExistsError, errno.EEXIST, target)
        self.nodes[new] = node

    def symlink(self, target: str, path: Path) -> None:
        """Create the symbolic link path pointing at target."""
        self._enter("symlink", path, target)
        real = self._parent_for_write(path)
        if real in self.nodes:
            raise _error(FileExistsError, errno.EEXIST, path)
        node = self._node("link", 0o777)
        node.target = target
        self.nodes[real] = node

    def readlink(self, path: Path) -> str:
        """Return the target text of a symbolic link."""
        self._enter("readlink", path)
        node = self._get(path, follow=False)
        if node.kind != "link":
            raise _error(OSError, errno.EINVAL, path)
        return node.target

    def unlink(self, path: Path) -> None:
        """Remove a file or link."""
        self._enter("unlink", path)
        real = self._parent_for_write(path)
        node = self.nodes.get(real)
        if node is None:
            raise _error(FileNotFoundError, errno.ENOENT, path)
        if node.kind == "dir":
            raise _error(PermissionError, errno.EPERM, path)
        del self.nodes[real]

    def mkdir(
        self,
        path: Path,
        mode: int = 0o777,
        *,
        parents: bool = False,
        exist_ok: bool = False,
    ) -> None:
        """Create a directory with pathlib's parents and exist_ok semantics."""
        self._enter("mkdir", path, mode, parents, exist_ok)
        self._mkdir(path, mode, parents=parents, exist_ok=exist_ok)

    def _mkdir(self, path: Path, mode: int, *, parents: bool, exist_ok: bool) -> None:
        try:
            real = self._parent_for_write(path)
        except FileNotFoundError:
            if not parents or path.parent == path:
                raise
            self._mkdir(path.parent, 0o777, parents=True, exist_ok=True)
            real = self._parent_for_write(path)
        if real in self.nodes:
            if exist_ok and self._kind(path) == "dir":
                return
            raise _error(FileExistsError, errno.EEXIST, path)
        self.nodes[real] = self._node("dir", mode & 0o755)

    def rmdir(self, path: Path) -> None:
        """Remove an empty directory."""
        self._enter("rmdir", path)
        real = self._parent_for_write(path)
        if any(other.parent == real for other in self.nodes if other != real):
            raise _error(OSError, errno.ENOTEMPTY, path)
        if self._get(path, follow=False).kind != "dir":
            raise _error(NotADirectoryError, errno.ENOTDIR, path)
        del self.nodes[real]

    def chmod(self, path: Path, mode: int) -> None:
        """Change the entry's permission bits."""
        self._enter("chmod", path, mode)
        self._get(path, follow=True).perm = mode

    def fsync_directory(self, path: Path) -> None:
        """Record the flush."""
        self._enter("fsync_directory", path)
        self._get(path, follow=True)

    def walk(
        self, top: Path, *, strict: bool
    ) -> Iterator[tuple[str, list[str], list[str]]]:
        """Walk top-down like os.walk(followlinks=False), children sorted."""
        self._enter("walk", top, strict)
        return self._walk(top, strict=strict)

    def _walk(
        self, top: Path, *, strict: bool
    ) -> Iterator[tuple[str, list[str], list[str]]]:
        try:
            node = self._get(top, follow=True)
            hook = self.hooks.get(("listdir", top))
            if isinstance(hook, BaseException):
                raise hook
            if node.kind != "dir":
                raise _error(NotADirectoryError, errno.ENOTDIR, top)
            if not node.perm & stat.S_IRUSR:
                raise _error(PermissionError, errno.EACCES, top)
        except OSError:
            if strict:
                raise
            return
        real = self._real(top, follow=True)
        children = sorted(path for path in self.nodes if path.parent == real != path)
        directories = [path.name for path in children if self._kind(path) == "dir"]
        files = [path.name for path in children if path.name not in directories]
        yield str(top), directories, files
        for name in directories:
            if self.nodes[real / name].kind == "dir":
                yield from self._walk(top / name, strict=strict)

    def rglob(self, path: Path, pattern: str) -> Iterator[Path]:
        """Yield every descendant for pattern "*", not entering linked folders."""
        self._enter("rglob", path, pattern)
        if pattern != "*":
            self._unscripted("rglob pattern " + pattern)
        return iter(
            [
                path / child
                for directory, folders, files in self._walk(path, strict=False)
                for child in (
                    str(Path(directory, name).relative_to(path))
                    for name in folders + files
                )
            ]
        )

    def _unscripted(self, name: str) -> NoReturn:
        raise AssertionError("FakeFileSystem: unscripted call " + name)

    def copyfile(self, source: Path, target: Path) -> None:
        """Reject the call: no scripted test uses it."""
        self._unscripted("copyfile " + str(source) + " " + str(target))

    def copytree(
        self, source: Path, target: Path, *, symlinks: bool, dirs_exist_ok: bool
    ) -> None:
        """Reject the call: no scripted test uses it."""
        del symlinks, dirs_exist_ok
        self._unscripted("copytree " + str(source) + " " + str(target))

    def rmtree(self, path: Path) -> None:
        """Reject the call: no scripted test uses it."""
        self._unscripted("rmtree " + str(path))

    def make_temp_dir(self, prefix: str, parent: Path) -> Path:
        """Reject the call: no scripted test uses it."""
        self._unscripted("make_temp_dir " + prefix + " " + str(parent))

    def temporary_directory(
        self, prefix: str, parent: Path
    ) -> AbstractContextManager[Path]:
        """Reject the call: no scripted test uses it."""
        self._unscripted("temporary_directory " + prefix + " " + str(parent))
