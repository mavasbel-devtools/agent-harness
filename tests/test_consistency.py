# ruff: noqa: CPY001
"""Consistency checker: `python3 tests/test_consistency.py [--granularity REGISTER]`."""

from __future__ import annotations

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.consistency.cli import run  # noqa: E402 - needs the repository root on sys.path


def main() -> int:
    """Run the checker with the process arguments."""
    return run(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
