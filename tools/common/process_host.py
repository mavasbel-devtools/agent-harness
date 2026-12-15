# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The Host port over the running interpreter and its environment."""

import importlib.util
import os
import shutil
import sys
import tempfile
from collections.abc import Mapping
from pathlib import Path


class ProcessHost:
    """Facts read from os, shutil, sys, importlib.util and tempfile."""

    def environ(self) -> Mapping[str, str]:
        """Return the process environment."""
        return os.environ

    def which(self, name: str) -> "str | None":
        """Return the executable path found through PATH, or None."""
        return shutil.which(name)

    def python_version(self) -> tuple[int, int, int]:
        """Return the interpreter's major, minor and micro version."""
        return sys.version_info[0], sys.version_info[1], sys.version_info[2]

    def python_executable(self) -> str:
        """Return the interpreter's executable path."""
        return sys.executable

    def cache_tag(self) -> str:
        """Return the interpreter's bytecode cache tag."""
        return str(sys.implementation.cache_tag)

    def bytecode_magic(self) -> bytes:
        """Return the interpreter's bytecode magic number."""
        return importlib.util.MAGIC_NUMBER

    def home(self) -> Path:
        """Return the user's home directory."""
        return Path.home()

    def cwd(self) -> Path:
        """Return the working directory."""
        return Path.cwd()

    def temp_dir(self) -> Path:
        """Return the temporary directory."""
        return Path(tempfile.gettempdir())
