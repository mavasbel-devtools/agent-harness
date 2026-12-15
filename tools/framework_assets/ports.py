# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The inbound port of the skill-asset guard."""

from pathlib import Path
from typing import Protocol


class GuardUseCases(Protocol):
    """What the command line may ask of the guard; failures raise.

    Each method raises ValueError for an ownership or input rejection and lets
    OSError from the filesystem propagate.
    """

    def check(self, source: Path, target: Path) -> None:
        """Check ownership of the reserved skill folders and retired templates."""

    def reserve(self, source: Path, target: Path) -> None:
        """Check ownership, then create the missing reserved directories."""

    def copy(self, source: Path, target: Path, filename: str) -> None:
        """Publish one file of the source tree into the target."""
