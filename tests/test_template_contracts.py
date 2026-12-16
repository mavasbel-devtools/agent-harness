"""Validate template contracts using Python's standard library only.

The checker lives in `tools/template_contracts/`; this launcher keeps the path
`tests/test-templates.sh` and the unit tier execute.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.dont_write_bytecode = True

from tools.common.local_filesystem import LocalFileSystem  # noqa: E402
from tools.template_contracts import resources  # noqa: E402
from tools.template_contracts.cli import run  # noqa: E402


def main(argv: "list[str] | None" = None) -> int:
    """Run the checker's command line; None reads the process arguments."""
    return run(argv)


def package_resources(framework: Path) -> "tuple[dict[str, Path], Path]":
    """Map the framework's templates over the real filesystem.

    Kept for `tests/component/test_framework_distribution.py`, which imports it
    from this path.
    """
    return resources.package_resources(LocalFileSystem(), framework)


if __name__ == "__main__":
    sys.exit(main())
