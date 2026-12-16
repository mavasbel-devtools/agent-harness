# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Composition root of the installer; install.sh and uninstall.sh exec it."""

import sys
from pathlib import Path
from typing import TYPE_CHECKING

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from tools.common.local_filesystem import LocalFileSystem  # noqa: E402
from tools.common.process_host import ProcessHost  # noqa: E402
from tools.common.standard_console import StandardConsole  # noqa: E402
from tools.common.subprocess_runner import SubprocessRunner  # noqa: E402
from tools.installer.commands import main  # noqa: E402
from tools.installer.service import InstallerService  # noqa: E402

if TYPE_CHECKING:
    from collections.abc import Sequence


def run(argv: "Sequence[str] | None" = None) -> int:
    """Run the command line; None reads the process arguments."""
    # Child processes write to the same streams: flush each line before them.
    sys.stdout.reconfigure(line_buffering=True)  # type: ignore[union-attr]
    console = StandardConsole()
    service = InstallerService(
        LocalFileSystem(), SubprocessRunner(), ProcessHost(), console, ROOT
    )
    return main(sys.argv[1:] if argv is None else argv, service, console)


if __name__ == "__main__":
    sys.exit(run())
