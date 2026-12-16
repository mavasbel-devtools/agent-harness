# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The LockOwnerProbe port over os, open and fcntl."""

from __future__ import annotations

import fcntl
import os
from contextlib import contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path
    from typing import TextIO


class OpenOwner:
    """The HeldOwner port over one open text handle."""

    def __init__(self, handle: TextIO) -> None:
        """Keep the open, locked handle."""
        self.handle = handle

    def read(self) -> str:
        """Return the rest of the file's text."""
        return self.handle.read()

    def inode(self) -> int:
        """Return the inode of the open handle."""
        return os.fstat(self.handle.fileno()).st_ino


class OsLockOwnerProbe:
    """Direct calls to os.getpid, open, fcntl.flock and os.kill."""

    def own_pid(self) -> int:
        """Return this process's pid."""
        return os.getpid()

    @contextmanager
    def hold(self, owner: Path) -> Iterator[OpenOwner]:
        """Open owner and take a non-blocking exclusive flock until exit."""
        with owner.open(encoding="utf-8") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield OpenOwner(handle)

    def process_exists(self, pid: int) -> bool:
        """Probe pid with signal 0; False only when the process does not exist."""
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        return True
