# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""A Host port holding a fixed environment and working directory."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, NoReturn

if TYPE_CHECKING:
    from collections.abc import Mapping


class FixedHost:
    """Returns the given environment and working directory; nothing else is used."""

    def __init__(self, env: Mapping[str, str], cwd: str = "/work") -> None:
        """Keep the environment and the working directory."""
        self.env = dict(env)
        self.directory = Path(cwd)

    def environ(self) -> Mapping[str, str]:
        """Return the environment."""
        return self.env

    def cwd(self) -> Path:
        """Return the working directory."""
        return self.directory

    def _unscripted(self, name: str) -> NoReturn:
        raise AssertionError("FixedHost: unscripted call " + name)

    def which(self, name: str) -> str | None:
        """Reject the call: the installer never asks it."""
        self._unscripted("which " + name)

    def python_version(self) -> tuple[int, int, int]:
        """Reject the call: the installer never asks it."""
        self._unscripted("python_version")

    def python_executable(self) -> str:
        """Reject the call: the installer never asks it."""
        self._unscripted("python_executable")

    def cache_tag(self) -> str:
        """Reject the call: the installer never asks it."""
        self._unscripted("cache_tag")

    def bytecode_magic(self) -> bytes:
        """Reject the call: the installer never asks it."""
        self._unscripted("bytecode_magic")

    def home(self) -> Path:
        """Reject the call: the installer never asks it."""
        self._unscripted("home")

    def temp_dir(self) -> Path:
        """Reject the call: the installer never asks it."""
        self._unscripted("temp_dir")
