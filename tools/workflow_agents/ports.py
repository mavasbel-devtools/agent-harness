# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The inbound port of the workflow configuration tool and its lock-owner port."""

from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol


class HeldOwner(Protocol):
    """An open, exclusively locked lock-owner file."""

    def read(self) -> str:
        """Return the file's UTF-8 text with universal newlines."""

    def inode(self) -> int:
        """Return the inode of the open handle (os.fstat)."""


class LockOwnerProbe(Protocol):
    """Proof that the process recorded in a lock exited."""

    def own_pid(self) -> int:
        """Return this process's pid."""

    def hold(self, owner: Path) -> AbstractContextManager[HeldOwner]:
        """Open owner and take flock(LOCK_EX | LOCK_NB); raise OSError on failure."""

    def process_exists(self, pid: int) -> bool:
        """Return False when pid does not exist; other OSError propagate."""


class WorkflowConfigUseCases(Protocol):
    """What the command line may ask; each returns the text the CLI prints.

    Rejections raise ConfigError (RecoveryError for recovery diagnostics);
    OSError, ValueError and TypeError from the filesystem or input propagate.
    """

    def check(
        self,
        config: Path,
        state: Path,
        drawio_command: object,
        *,
        drawio_enabled: bool,
    ) -> str:
        """Preflight apply without writing anything."""

    def check_restore(self, config: Path, state: Path) -> str:
        """Preflight restore without writing anything."""

    def apply(
        self,
        config: Path,
        state: Path,
        drawio_command: object,
        *,
        drawio_enabled: bool,
    ) -> str:
        """Install the owned fields through a journaled transaction."""

    def restore(self, config: Path, state: Path) -> str:
        """Restore the owned fields and remove the state."""

    def release_absent_builtins(self, config: Path, state: Path) -> str:
        """Relinquish the two builtin disabled fields the user removed."""

    def recover(self, config: Path, state: Path) -> str:
        """Complete a pending transaction after its lock owner exited."""
