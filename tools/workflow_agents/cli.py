# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Composition root: real filesystem, lock-owner probe and standard streams."""

import sys
from typing import TYPE_CHECKING

from tools.common.local_filesystem import LocalFileSystem
from tools.common.standard_console import StandardConsole
from tools.workflow_agents.commands import main
from tools.workflow_agents.os_lock_owner_probe import OsLockOwnerProbe
from tools.workflow_agents.service import WorkflowConfigService

if TYPE_CHECKING:
    from collections.abc import Sequence


def run(argv: "Sequence[str] | None" = None) -> int:
    """Run the command line; None reads the process arguments."""
    arguments = sys.argv[1:] if argv is None else argv
    service = WorkflowConfigService(LocalFileSystem(), OsLockOwnerProbe())
    return main(arguments, service, StandardConsole())
