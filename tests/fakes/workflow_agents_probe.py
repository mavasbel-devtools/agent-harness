# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""A scripted LockOwnerProbe whose owner files live in a FakeFileSystem."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING, Union

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

    from tests.fakes.filesystem import FakeFileSystem

Answer = Union[bool, BaseException]


class FakeHeldOwner:
    """The owner file's text and inode as they were when it was opened."""

    def __init__(self, text: str, inode: int) -> None:
        """Keep the snapshot taken at open time."""
        self.text = text
        self.number = inode

    def read(self) -> str:
        """Return the text read at open time."""
        return self.text

    def inode(self) -> int:
        """Return the inode the handle was opened on."""
        return self.number


class FakeLockOwnerProbe:
    """Own pid, scripted liveness answers and an injectable flock failure.

    `alive` maps a pid to True, False or an exception to raise; an unscripted
    pid fails the test. `hold_error`, when set, is raised instead of opening.
    """

    def __init__(self, fs: FakeFileSystem, pid: int = 123) -> None:
        """Read owner files from fs and report pid as this process."""
        self.fs = fs
        self.pid = pid
        self.alive: dict[int, Answer] = {}
        self.hold_error: BaseException | None = None
        self.calls: list[tuple[object, ...]] = []

    def own_pid(self) -> int:
        """Return the scripted pid of this process."""
        self.calls.append(("own_pid",))
        return self.pid

    @contextmanager
    def hold(self, owner: Path) -> Iterator[FakeHeldOwner]:
        """Open owner (UTF-8, universal newlines) and hold it until exit."""
        self.calls.append(("hold", owner))
        if self.hold_error is not None:
            raise self.hold_error
        text = self.fs.read_text(owner, encoding="utf-8", newline=None)
        held = FakeHeldOwner(text, self.fs.stat(owner).inode)
        try:
            yield held
        finally:
            self.calls.append(("unhold", owner))

    def process_exists(self, pid: int) -> bool:
        """Return the scripted answer for pid, or raise the scripted error."""
        self.calls.append(("process_exists", pid))
        if pid not in self.alive:
            message = "FakeLockOwnerProbe: unscripted pid " + str(pid)
            raise AssertionError(message)
        answer = self.alive[pid]
        if isinstance(answer, BaseException):
            raise answer
        return answer
