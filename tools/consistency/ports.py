# ruff: noqa: CPY001
"""Inbound port of the consistency checker."""

from __future__ import annotations

# Runtime imports: an `if TYPE_CHECKING:` block would only add an equivalent
# mutant (`if not TYPE_CHECKING:`) to the mutation tier.
from pathlib import Path  # noqa: TC003
from typing import Protocol


class ConsistencyUseCases(Protocol):
    """What the command line may ask of the consistency checker."""

    def check_documents(self, root: Path) -> list[str]:
        """Return every finding of checks (a) to (j) for the repository `root`."""

    def granularity(self, root: Path, register: Path) -> tuple[list[str], str]:
        """Return the granularity defects and the register's count summary."""
