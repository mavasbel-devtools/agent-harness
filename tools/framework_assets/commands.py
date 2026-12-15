# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The command line of the guard: SOURCE TARGET check|reserve|copy FILE."""

from collections.abc import Sequence
from pathlib import Path

from tools.common.ports import Console
from tools.framework_assets.ports import GuardUseCases

USAGE = "usage: manage_framework_assets.py SOURCE TARGET check|reserve|copy FILE\n"
FAILURE = "install: framework ownership preflight/publication failed: "


def _dispatch(
    guard: GuardUseCases, source: Path, target: Path, action: str, filename: str
) -> None:
    """Call the use case the action names."""
    if action == "check":
        guard.check(source, target)
    elif action == "reserve":
        guard.reserve(source, target)
    elif action == "copy":
        guard.copy(source, target, filename)
    else:
        message = "unknown framework guard action"
        raise ValueError(message)


def main(argv: Sequence[str], guard: GuardUseCases, console: Console) -> int:
    """Run one action; usage errors exit 2, rejections and OS errors exit 1."""
    try:
        source, target, action, filename = argv
    except ValueError:
        console.err(USAGE)
        return 2
    try:
        _dispatch(guard, Path(source), Path(target), action, filename)
    except (OSError, ValueError) as error:
        console.err(FAILURE + str(error) + "\n")
        return 1
    return 0
