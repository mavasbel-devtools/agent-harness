# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""A Console port that records what each stream received."""


class RecordingConsole:
    """Keeps every text written to standard output and standard error."""

    def __init__(self) -> None:
        """Start with both streams empty."""
        self.stdout: list[str] = []
        self.stderr: list[str] = []

    def out(self, text: str) -> None:
        """Record a standard-output write."""
        self.stdout.append(text)

    def err(self, text: str) -> None:
        """Record a standard-error write."""
        self.stderr.append(text)
