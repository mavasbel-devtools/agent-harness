# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Composition root of the checker: real filesystem, streams and box check."""

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from tools.common.local_filesystem import LocalFileSystem
from tools.common.standard_console import StandardConsole
from tools.template_contracts.commands import main
from tools.template_contracts.service import TemplateCheckService

if TYPE_CHECKING:
    from collections.abc import Sequence

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "opencode/skills/workflow-diagrams"
LIBRARY = SKILL / "assets/templates/designs/diagrams"
# The single box-check implementation ships inside an installed skill, which is
# no package: load it from its folder, never writing bytecode there.
sys.dont_write_bytecode = True
sys.path.insert(0, str(SKILL / "scripts"))
import box_check  # noqa: E402


def run(argv: "Sequence[str] | None" = None) -> int:
    """Run the command line; None reads the process arguments."""
    arguments = sys.argv[1:] if argv is None else argv
    service = TemplateCheckService(
        LocalFileSystem(), StandardConsole(), box_check.count_boxes, LIBRARY
    )
    return main(arguments, service, StandardConsole(), ROOT)
