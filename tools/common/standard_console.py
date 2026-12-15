# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The Console port over the process's standard streams."""

import sys


class StandardConsole:
    """Writes to sys.stdout and sys.stderr, looked up at each call."""

    def out(self, text: str) -> None:
        """Write the text to standard output."""
        sys.stdout.write(text)

    def err(self, text: str) -> None:
        """Write the text to standard error."""
        sys.stderr.write(text)
