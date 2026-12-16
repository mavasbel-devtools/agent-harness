# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The inbound port of the installer."""

from typing import Protocol


class InstallerUseCases(Protocol):
    """What the command line may ask of the installer; each returns the exit status."""

    def install(self, assets_only: bool) -> int:  # noqa: FBT001 - fixed by the architecture tree
        """Install every asset; assets_only skips the dependency steps."""

    def uninstall(self) -> int:
        """Remove every installed file that is still as installed."""
