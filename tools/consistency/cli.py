# ruff: noqa: CPY001
# TODO(step-13-merge): switch to tools.common adapters  # noqa: FIX002, TD003
"""Composition root of the consistency checker."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from tools.consistency.commands import main
from tools.consistency.service import ConsistencyService

ROOT = Path(__file__).resolve().parents[2]


def list_files(root: Path) -> list[str]:
    """Return the tracked and untracked, not ignored, files below `root`."""
    argv = ["git", "-C", str(root), "ls-files", "--cached", "--others"]
    argv += ["--exclude-standard", "-z"]
    # Fixed argv; git is found through PATH on purpose, as the other tools do.
    result = subprocess.run(argv, capture_output=True, check=False)  # noqa: S603
    if result.returncode != 0:
        msg = f"git ls-files failed with exit {result.returncode}"
        raise RuntimeError(msg)
    return [
        path
        for path in result.stdout.decode("utf-8").split("\0")
        if path and (root / path).is_file()
    ]


def read_text(path: Path) -> str:
    """Return the UTF-8 text of `path`."""
    return path.read_text(encoding="utf-8")


def write_out(text: str) -> None:
    """Write `text` to standard output."""
    sys.stdout.write(text)


def write_err(text: str) -> None:
    """Write `text` to standard error."""
    sys.stderr.write(text)


def run(argv: list[str]) -> int:
    """Check the repository that holds this file."""
    service = ConsistencyService(list_files, read_text)
    return main(argv, service, write_out, write_err, ROOT)
