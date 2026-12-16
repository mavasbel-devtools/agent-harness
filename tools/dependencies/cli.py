# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Composition root of dependency provisioning: the real host and its tools."""

from pathlib import Path
from typing import TYPE_CHECKING

from tools.common.local_filesystem import LocalFileSystem
from tools.common.process_host import ProcessHost
from tools.common.standard_console import StandardConsole
from tools.common.subprocess_runner import SubprocessRunner
from tools.dependencies.commands import main
from tools.dependencies.service import DependencyService

if TYPE_CHECKING:
    from collections.abc import Sequence

SOURCE = Path(__file__).resolve().parents[2] / "dependencies"


def run(argv: "Sequence[str] | None" = None) -> int:
    """Run the command line; None reads the process arguments."""
    service = DependencyService(
        LocalFileSystem(), SubprocessRunner(), ProcessHost(), SOURCE
    )
    return main(argv, service, StandardConsole())
