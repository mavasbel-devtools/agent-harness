# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Composition root of the guard: real filesystem and standard streams."""

import sys
from typing import TYPE_CHECKING

from tools.common.local_filesystem import LocalFileSystem
from tools.common.standard_console import StandardConsole
from tools.framework_assets.commands import main
from tools.framework_assets.service import GuardService

if TYPE_CHECKING:
    from collections.abc import Sequence


def run(argv: "Sequence[str] | None" = None) -> int:
    """Run the command line; None reads the process arguments."""
    arguments = sys.argv[1:] if argv is None else argv
    return main(arguments, GuardService(LocalFileSystem()), StandardConsole())
