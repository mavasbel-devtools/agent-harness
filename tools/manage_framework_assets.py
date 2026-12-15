"""Preflight and publish the owned `workflow-*` skill folders.

Callers freeze installation inputs; checks detect observable races but do not
promise whole-install atomicity. The guard lives in `tools/framework_assets/`;
this launcher keeps the command path and the importable `main(argv)`.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.dont_write_bytecode = True

from tools.framework_assets.cli import run  # noqa: E402


def main(argv: "list[str] | None" = None) -> int:
    """Run the guard's command line; None reads the process arguments."""
    return run(argv)


if __name__ == "__main__":
    sys.exit(main())
