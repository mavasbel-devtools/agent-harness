# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Provision pinned harness dependencies without changing OpenCode configuration.

The tool lives in `tools/dependencies/`; this launcher keeps the command path
and the importable `main(argv)`.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.dont_write_bytecode = True

from tools.dependencies.cli import run  # noqa: E402


def main(argv: "list[str] | None" = None) -> int:
    """Run the dependency command line; None reads the process arguments."""
    return run(argv)


if __name__ == "__main__":
    sys.exit(main())
