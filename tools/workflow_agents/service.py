# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The workflow configuration use cases over one filesystem and lock probe."""

from pathlib import Path

from tools.common.ports import FileSystem
from tools.workflow_agents import operations
from tools.workflow_agents.ports import LockOwnerProbe


class WorkflowConfigService:
    """Implements WorkflowConfigUseCases by delegating to operations."""

    def __init__(self, fs: FileSystem, probe: LockOwnerProbe) -> None:
        """Keep the filesystem and the lock-owner probe every use case uses."""
        self.fs = fs
        self.probe = probe

    def check(
        self,
        config: Path,
        state: Path,
        drawio_command: object,
        *,
        drawio_enabled: bool,
    ) -> str:
        """Preflight apply without writing anything."""
        return operations.check(
            self.fs, config, state, drawio_command, drawio_enabled=drawio_enabled
        )

    def check_restore(self, config: Path, state: Path) -> str:
        """Preflight restore without writing anything."""
        return operations.check_restore(self.fs, config, state)

    def apply(
        self,
        config: Path,
        state: Path,
        drawio_command: object,
        *,
        drawio_enabled: bool,
    ) -> str:
        """Install the owned fields through a journaled transaction."""
        return operations.apply(
            self.fs,
            self.probe,
            config,
            state,
            drawio_command,
            drawio_enabled=drawio_enabled,
        )

    def restore(self, config: Path, state: Path) -> str:
        """Restore the owned fields and remove the state."""
        return operations.restore(self.fs, self.probe, config, state)

    def release_absent_builtins(self, config: Path, state: Path) -> str:
        """Relinquish the two builtin disabled fields the user removed."""
        return operations.release_absent_builtins(self.fs, self.probe, config, state)

    def recover(self, config: Path, state: Path) -> str:
        """Complete a pending transaction after its lock owner exited."""
        return operations.recover(self.fs, self.probe, config, state)
