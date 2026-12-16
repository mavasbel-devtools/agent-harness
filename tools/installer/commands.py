# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The command line of the installer: install [--assets-only] | uninstall."""

from collections.abc import Sequence

from tools.common.ports import Console
from tools.installer.ports import InstallerUseCases

INSTALL_USAGE = "usage: install.sh [--assets-only]\n"
USAGE = "usage: cli.py install [--assets-only] | uninstall\n"


def main(argv: Sequence[str], use_cases: InstallerUseCases, console: Console) -> int:
    """Run one subcommand; a usage error exits 2."""
    action, options = (argv[0], list(argv[1:])) if argv else ("", [])
    if action == "uninstall":
        return use_cases.uninstall()
    if action != "install":
        console.err(USAGE)
        return 2
    if options == ["--assets-only"]:
        return use_cases.install(True)  # noqa: FBT003 - the port's flag
    if options:
        console.err(INSTALL_USAGE)
        return 2
    return use_cases.install(False)  # noqa: FBT003 - the port's flag
