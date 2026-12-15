# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The guard's use cases: load the marker once per call, then act."""

from pathlib import Path

from tools.common.ports import FileSystem
from tools.framework_assets.inventory import inventory
from tools.framework_assets.preflight import preflight
from tools.framework_assets.publication import publish, reserve


class GuardService:
    """Implements GuardUseCases over one FileSystem."""

    def __init__(self, fs: FileSystem) -> None:
        """Keep the filesystem every use case reads and writes."""
        self.fs = fs

    def check(self, source: Path, target: Path) -> None:
        """Check ownership of the reserved skill folders and retired templates."""
        preflight(self.fs, source, target, inventory(self.fs, target))

    def reserve(self, source: Path, target: Path) -> None:
        """Check ownership, then create the missing reserved directories."""
        admitted = preflight(self.fs, source, target, inventory(self.fs, target))
        reserve(self.fs, source, target, admitted)

    def copy(self, source: Path, target: Path, filename: str) -> None:
        """Publish one file of the source tree into the target."""
        publish(self.fs, source, target, filename, inventory(self.fs, target))
