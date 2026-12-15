# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Outbound ports shared by the harness tools and their value types."""

from collections.abc import Iterator, Mapping, Sequence
from contextlib import AbstractContextManager
from pathlib import Path
from typing import NamedTuple, Protocol


class FileStat(NamedTuple):
    """The status fields the tools read from one filesystem entry."""

    mode: int
    device: int
    inode: int
    size: int
    mtime: float


class ProcessResult(NamedTuple):
    """The exit status and captured standard output of one child process."""

    returncode: int
    stdout: bytes


class ProcessTimeout(Exception):  # noqa: N818 - name fixed by the architecture tree
    """A child process exceeded its timeout and was stopped."""


class FileSystem(Protocol):
    """Filesystem operations; each raises what its standard-library call raises."""

    def lstat(self, path: Path) -> "FileStat | None":
        """Return the entry's status without following a link, None when absent."""

    def stat(self, path: Path) -> FileStat:
        """Return the entry's status, following links."""

    def exists(self, path: Path) -> bool:
        """Return whether the path exists, following links."""

    def is_file(self, path: Path) -> bool:
        """Return whether the path is a regular file, following links."""

    def is_dir(self, path: Path) -> bool:
        """Return whether the path is a directory, following links."""

    def is_symlink(self, path: Path) -> bool:
        """Return whether the path is a symbolic link."""

    def resolve(self, path: Path) -> Path:
        """Return the physical absolute path."""

    def read_bytes(self, path: Path) -> bytes:
        """Return the file's bytes."""

    def read_text(
        self, path: Path, *, encoding: "str | None", newline: "str | None"
    ) -> str:
        """Return the file's text with open() decoding and newline semantics."""

    def write_text(self, path: Path, text: str) -> None:
        """Truncate or create the file and write the text."""

    def create_exclusive(
        self, path: Path, data: bytes, mode: int, *, sync: bool
    ) -> None:
        """Create a new file (O_EXCL) and write the data; sync flushes it to storage.

        A failed create leaves any existing path untouched; a failure after the
        file was created removes it, then re-raises.
        """

    def replace(self, source: Path, target: Path) -> None:
        """Rename source over target."""

    def link(self, source: Path, target: Path) -> None:
        """Create the hard link target to source; fail when target exists."""

    def symlink(self, target: str, path: Path) -> None:
        """Create the symbolic link path pointing at target."""

    def readlink(self, path: Path) -> str:
        """Return the target text of a symbolic link."""

    def unlink(self, path: Path) -> None:
        """Remove a file or link."""

    def mkdir(
        self,
        path: Path,
        mode: int = 0o777,
        *,
        parents: bool = False,
        exist_ok: bool = False,
    ) -> None:
        """Create a directory."""

    def rmdir(self, path: Path) -> None:
        """Remove an empty directory."""

    def chmod(self, path: Path, mode: int) -> None:
        """Change the entry's permission bits."""

    def fsync_directory(self, path: Path) -> None:
        """Flush the directory's entries to storage."""

    def walk(
        self, top: Path, *, strict: bool
    ) -> Iterator[tuple[str, list[str], list[str]]]:
        """Walk the tree without following links; strict re-raises listing errors."""

    def rglob(self, path: Path, pattern: str) -> Iterator[Path]:
        """Yield every descendant matching the pattern."""

    def copyfile(self, source: Path, target: Path) -> None:
        """Copy the file's bytes."""

    def copytree(
        self, source: Path, target: Path, *, symlinks: bool, dirs_exist_ok: bool
    ) -> None:
        """Copy a directory tree."""

    def rmtree(self, path: Path) -> None:
        """Remove a directory tree."""

    def make_temp_dir(self, prefix: str, parent: Path) -> Path:
        """Create and return a new private directory below parent."""

    def temporary_directory(
        self, prefix: str, parent: Path
    ) -> AbstractContextManager[Path]:
        """Provide a private directory below parent, removed on exit."""


class ProcessRunner(Protocol):
    """Child processes started without a shell."""

    def run(  # noqa: PLR0913 - the port mirrors subprocess.run's options
        self,
        argv: Sequence[str],
        *,
        cwd: "Path | None",
        env: "Mapping[str, str] | None",
        stdin: "bytes | None",
        capture: bool,
        discard: bool,
        timeout: "float | None",
    ) -> ProcessResult:
        """Run argv; capture keeps stdout, discard drops both streams.

        Neither flag inherits both streams. A start failure raises OSError and
        a timeout raises ProcessTimeout.
        """


class Host(Protocol):
    """Facts about the running process and its environment."""

    def environ(self) -> Mapping[str, str]:
        """Return the process environment."""

    def which(self, name: str) -> "str | None":
        """Return the executable path found through PATH, or None."""

    def python_version(self) -> tuple[int, int, int]:
        """Return the interpreter's major, minor and micro version."""

    def python_executable(self) -> str:
        """Return the interpreter's executable path."""

    def cache_tag(self) -> str:
        """Return the interpreter's bytecode cache tag."""

    def bytecode_magic(self) -> bytes:
        """Return the interpreter's bytecode magic number."""

    def home(self) -> Path:
        """Return the user's home directory."""

    def cwd(self) -> Path:
        """Return the working directory."""

    def temp_dir(self) -> Path:
        """Return the temporary directory."""


class Console(Protocol):
    """Standard output and standard error; callers add the newline."""

    def out(self, text: str) -> None:
        """Write the text to standard output."""

    def err(self, text: str) -> None:
        """Write the text to standard error."""
