# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Manage, release, restore and recover harness-owned OpenCode JSONC fields.

The tool lives in `tools/workflow_agents/`; this launcher keeps the command
path and the importable `main()`.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.dont_write_bytecode = True

from tools.workflow_agents.cli import run  # noqa: E402


def main() -> int:
    """Run the command line on the process arguments."""
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
