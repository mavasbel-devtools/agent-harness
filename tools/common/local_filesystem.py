# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The FileSystem port over the operating system's filesystem."""

import os
import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from functools import partial
from pathlib import Path
from typing import NoReturn

from tools.common.ports import FileStat


def _status(result: os.stat_result) -> FileStat:
    return FileStat(
        result.st_mode, result.st_dev, result.st_ino, result.st_size, result.st_mtime
    )


def _reraise(error: OSError) -> NoReturn:
    raise error


class LocalFileSystem:
    """Direct calls to os, pathlib, shutil and tempfile."""

    def lstat(self, path: Path) -> "FileStat | None":
        """Return the entry's status without following a link, None when absent."""
        try:
            return _status(path.lstat())
        except FileNotFoundError:
            return None

    def stat(self, path: Path) -> FileStat:
        """Return the entry's status, following links."""
        return _status(path.stat())

    def exists(self, path: Path) -> bool:
        """Return whether the path exists, following links."""
        return path.exists()

    def is_file(self, path: Path) -> bool:
        """Return whether the path is a regular file, following links."""
        return path.is_file()

    def is_dir(self, path: Path) -> bool:
        """Return whether the path is a directory, following links."""
        return path.is_dir()

    def is_symlink(self, path: Path) -> bool:
        """Return whether the path is a symbolic link."""
        return path.is_symlink()

    def resolve(self, path: Path) -> Path:
        """Return the physical absolute path."""
        return path.resolve()

    def read_bytes(self, path: Path) -> bytes:
        """Return the file's bytes."""
        return path.read_bytes()

    def read_text(
        self, path: Path, *, encoding: "str | None", newline: "str | None"
    ) -> str:
        """Return the file's text with open() decoding and newline semantics."""
        with path.open(encoding=encoding, newline=newline) as stream:
            return stream.read()

    def write_text(self, path: Path, text: str) -> None:
        """Truncate or create the file and write the text."""
        path.write_text(text)

    def create_exclusive(
        self, path: Path, data: bytes, mode: int, *, sync: bool
    ) -> None:
        """Create a new file (O_EXCL) and write the data; sync flushes it to storage.

        A failure after the file was created removes it, then re-raises.
        """
        # Mode "xb" opens with O_WRONLY | O_CREAT | O_EXCL; the opener sets the mode.
        stream = open(path, "xb", opener=partial(os.open, mode=mode))  # noqa: SIM115
        try:
            with stream:
                stream.write(data)
                if sync:
                    stream.flush()
                    os.fsync(stream.fileno())
        except BaseException:
            path.unlink()
            raise

    def replace(self, source: Path, target: Path) -> None:
        """Rename source over target."""
        source.replace(target)

    def link(self, source: Path, target: Path) -> None:
        """Create the hard link target to source; fail when target exists."""
        os.link(source, target)

    def symlink(self, target: str, path: Path) -> None:
        """Create the symbolic link path pointing at target."""
        path.symlink_to(target)

    def readlink(self, path: Path) -> str:
        """Return the target text of a symbolic link."""
        # Path.readlink would normalise the text (for example a trailing slash).
        return os.readlink(path)  # noqa: PTH115

    def unlink(self, path: Path) -> None:
        """Remove a file or link."""
        path.unlink()

    def mkdir(
        self,
        path: Path,
        mode: int = 0o777,
        *,
        parents: bool = False,
        exist_ok: bool = False,
    ) -> None:
        """Create a directory."""
        path.mkdir(mode, parents=parents, exist_ok=exist_ok)

    def rmdir(self, path: Path) -> None:
        """Remove an empty directory."""
        path.rmdir()

    def chmod(self, path: Path, mode: int) -> None:
        """Change the entry's permission bits."""
        path.chmod(mode)

    def fsync_directory(self, path: Path) -> None:
        """Flush the directory's entries to storage."""
        descriptor = os.open(path, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    def walk(
        self, top: Path, *, strict: bool
    ) -> Iterator[tuple[str, list[str], list[str]]]:
        """Walk the tree without following links; strict re-raises listing errors."""
        return os.walk(top, followlinks=False, onerror=_reraise if strict else None)

    def rglob(self, path: Path, pattern: str) -> Iterator[Path]:
        """Yield every descendant matching the pattern."""
        return path.rglob(pattern)

    def copyfile(self, source: Path, target: Path) -> None:
        """Copy the file's bytes."""
        shutil.copyfile(source, target)

    def copytree(
        self, source: Path, target: Path, *, symlinks: bool, dirs_exist_ok: bool
    ) -> None:
        """Copy a directory tree."""
        shutil.copytree(source, target, symlinks=symlinks, dirs_exist_ok=dirs_exist_ok)

    def rmtree(self, path: Path) -> None:
        """Remove a directory tree."""
        shutil.rmtree(path)

    def make_temp_dir(self, prefix: str, parent: Path) -> Path:
        """Create and return a new private directory below parent."""
        return Path(tempfile.mkdtemp(prefix=prefix, dir=parent))

    @contextmanager
    def temporary_directory(self, prefix: str, parent: Path) -> Iterator[Path]:
        """Provide a private directory below parent, removed on exit."""
        with tempfile.TemporaryDirectory(prefix=prefix, dir=parent) as name:
            yield Path(name)
