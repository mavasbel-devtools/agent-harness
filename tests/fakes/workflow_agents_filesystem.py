# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""FakeFileSystem with pathlib's answers for a path below a missing folder.

`Path.resolve()` (non-strict) keeps a missing tail and `Path.is_symlink()`
answers False there; the shared fake raises FileNotFoundError for both.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.fakes.filesystem import FakeFileSystem

if TYPE_CHECKING:
    from pathlib import Path


class PathlibFakeFileSystem(FakeFileSystem):
    """The shared in-memory tree; resolve and is_symlink tolerate missing folders."""

    def resolve(self, path: Path) -> Path:
        """Return the path with links resolved; a missing tail is kept as is."""
        try:
            return super().resolve(path)
        except FileNotFoundError:
            return self.resolve(path.parent) / path.name

    def is_symlink(self, path: Path) -> bool:
        """Return whether the path is a link; False below a missing folder."""
        try:
            return super().is_symlink(path)
        except (FileNotFoundError, NotADirectoryError):
            return False
