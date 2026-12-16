# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 asks for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The installer service implements its inbound port over the four ports."""

from __future__ import annotations

import inspect
import unittest
from typing import TYPE_CHECKING

from tests.fakes.installer_fixture import CFG, LIST, ROOT, SOURCE, Installation, same
from tools.installer import ports
from tools.installer.service import InstallerService

if TYPE_CHECKING:
    from tools.installer.ports import InstallerUseCases


class InstallerServiceTests(unittest.TestCase):
    """Each port method runs its use case with the service's ports and root."""

    def setUp(self) -> None:
        """Create the fixture and the service."""
        self.run_ = Installation()
        fixture = self.run_
        self.service: InstallerUseCases = InstallerService(
            fixture.fs, fixture.runner, fixture.host, fixture.console, ROOT
        )

    def test_install_then_uninstall_through_the_port(self) -> None:
        """Install copies the tree; uninstall removes it again."""
        same(self, self.service.install(True), 0)  # noqa: FBT003 - the port's flag
        same(self, self.run_.installed(), SOURCE)
        self.assertNotIn("doctor", self.run_.words())
        same(self, self.service.uninstall(), 0)
        same(self, self.run_.installed(), {})
        same(self, self.run_.console.stdout[-1], f"removed {LIST}\n")

    def test_install_everything_passes_the_flag(self) -> None:
        """False runs the dependency children too."""
        same(self, self.service.install(False), 0)  # noqa: FBT003 - the port's flag
        self.assertIn("doctor", self.run_.words())

    def test_missing_directory_is_reported_by_both(self) -> None:
        """Without the config directory install exits 1 and uninstall 0."""
        self.run_.fs.nodes.pop(CFG)
        same(self, self.service.install(True), 1)  # noqa: FBT003 - the port's flag
        same(self, self.service.uninstall(), 0)

    def test_port_declares_both_use_cases(self) -> None:
        """The inbound port names install(assets_only) and uninstall()."""
        same(
            self,
            list(inspect.signature(ports.InstallerUseCases.install).parameters),
            ["self", "assets_only"],
        )
        same(
            self,
            list(inspect.signature(ports.InstallerUseCases.uninstall).parameters),
            ["self"],
        )


if __name__ == "__main__":
    unittest.main()
