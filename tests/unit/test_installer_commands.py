# ruff: noqa: CPY001
# No copyright-header policy exists; PT009 asks for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The installer's command line: subcommands, the option, usage errors."""

from __future__ import annotations

import unittest

from tests.fakes.console import RecordingConsole
from tests.fakes.installer_fixture import same
from tools.installer import commands

INSTALL_USAGE = "usage: install.sh [--assets-only]\n"
USAGE = "usage: cli.py install [--assets-only] | uninstall\n"


class RecordingUseCases:
    """An InstallerUseCases fake returning a scripted status."""

    def __init__(self, status: int) -> None:
        """Script the status every call returns."""
        self.calls: list[tuple[object, ...]] = []
        self.status = status

    def install(self, assets_only: bool) -> int:  # noqa: FBT001 - the port's signature
        """Record an install."""
        self.calls.append(("install", assets_only))
        return self.status

    def uninstall(self) -> int:
        """Record an uninstall."""
        self.calls.append(("uninstall",))
        return self.status


class CommandTests(unittest.TestCase):
    """Dispatch and usage errors."""

    def setUp(self) -> None:
        """Create the fakes."""
        self.console = RecordingConsole()
        self.cases = RecordingUseCases(7)

    def main(self, *argv: str) -> int:
        """Run the command line with the fakes, on strings built at run time.

        Fresh strings make an identity comparison differ from equality.
        """
        fresh = ["".join(list(word)) for word in argv]
        return commands.main(fresh, self.cases, self.console)

    def test_assets_only_flag_selects_asset_mode(self) -> None:
        """--assets-only selects asset mode; no option selects everything.

        Scenario: installation/install-assets-only/unit/positive
        """
        same(self, self.main("install", "--assets-only"), 7)
        same(self, self.main("install"), 7)
        same(self, self.cases.calls, [("install", True), ("install", False)])
        same(self, (self.console.stdout, self.console.stderr), ([], []))

    def test_unknown_or_extra_argument_is_usage_exit_2(self) -> None:
        """A wrong option or an extra argument prints the usage and exits 2.

        Scenario: installation/install-assets-only/unit/negative
        """
        for argv in (
            ("install", "--other"),
            ("install", "--assets-only", "x"),
            ("install", "x", "--assets-only"),
            ("install", ""),
            ("install", "--assets-onlx"),
            ("install", "--assets-only", "--assets-only"),
        ):
            with self.subTest(argv=argv):
                same(self, self.main(*argv), 2)
        same(self, self.console.stderr, [INSTALL_USAGE] * 6)
        same(self, (self.cases.calls, self.console.stdout), ([], []))

    def test_uninstall_ignores_further_arguments(self) -> None:
        """Uninstall runs whatever follows it, as uninstall.sh did."""
        same(self, self.main("uninstall", "--assets-only", "x"), 7)
        same(self, self.cases.calls, [("uninstall",)])

    def test_missing_or_unknown_subcommand_is_usage_exit_2(self) -> None:
        """Only a broken wrapper reaches this: usage on stderr, exit 2."""
        for argv in ((), ("other",), ("x",), ("--assets-only",), ("",)):
            with self.subTest(argv=argv):
                same(self, self.main(*argv), 2)
        same(self, self.console.stderr, [USAGE] * 5)
        same(self, self.cases.calls, [])


if __name__ == "__main__":
    unittest.main()
