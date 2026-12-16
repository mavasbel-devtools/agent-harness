# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The installer's use cases over the four shared outbound ports."""

from pathlib import Path

from tools.common.ports import Console, FileSystem, Host, ProcessRunner
from tools.installer import install, uninstall


class InstallerService:
    """Implements InstallerUseCases for one repository root."""

    def __init__(
        self,
        fs: FileSystem,
        runner: ProcessRunner,
        host: Host,
        console: Console,
        root: Path,
    ) -> None:
        """Keep the ports and the repository root every use case reads."""
        self.fs = fs
        self.runner = runner
        self.host = host
        self.console = console
        self.root = root

    def install(self, assets_only: bool) -> int:  # noqa: FBT001 - fixed by the port
        """Install every asset; assets_only skips the dependency steps."""
        return install.install(
            self.fs, self.runner, self.host, self.console, self.root, assets_only
        )

    def uninstall(self) -> int:
        """Remove every installed file that is still as installed."""
        return uninstall.uninstall(
            self.fs, self.runner, self.host, self.console, self.root
        )
