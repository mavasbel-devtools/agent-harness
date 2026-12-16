# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""A WorkflowConfigUseCases port that records calls and returns a scripted result."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


class RecordingUseCases:
    """Each method records its call, then returns `result` or raises `failure`."""

    def __init__(
        self, result: str = "ok", failure: BaseException | None = None
    ) -> None:
        """Script the result text or the exception every call produces."""
        self.result = result
        self.failure = failure
        self.calls: list[tuple[object, ...]] = []

    def _answer(self, *call: object) -> str:
        self.calls.append(call)
        if self.failure is not None:
            raise self.failure
        return self.result

    def check(
        self, config: Path, state: Path, drawio_command: object, *, drawio_enabled: bool
    ) -> str:
        """Record a check."""
        return self._answer("check", config, state, drawio_command, drawio_enabled)

    def check_restore(self, config: Path, state: Path) -> str:
        """Record a restore preflight."""
        return self._answer("check_restore", config, state)

    def apply(
        self, config: Path, state: Path, drawio_command: object, *, drawio_enabled: bool
    ) -> str:
        """Record an apply."""
        return self._answer("apply", config, state, drawio_command, drawio_enabled)

    def restore(self, config: Path, state: Path) -> str:
        """Record a restore."""
        return self._answer("restore", config, state)

    def release_absent_builtins(self, config: Path, state: Path) -> str:
        """Record a release."""
        return self._answer("release_absent_builtins", config, state)

    def recover(self, config: Path, state: Path) -> str:
        """Record a recovery."""
        return self._answer("recover", config, state)
