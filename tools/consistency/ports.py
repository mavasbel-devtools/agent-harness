# ruff: noqa: CPY001
"""Inbound port of the consistency checker."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:  # pragma: no mutate  equivalent: AddNot: annotation-only imports
    from pathlib import Path


class ConsistencyUseCases(Protocol):
    """What the command line may ask of the consistency checker."""

    def check_documents(self, root: Path) -> list[str]:
        """Return every finding of checks (a) to (j) for the repository `root`."""

    def granularity(self, root: Path, register: Path) -> tuple[list[str], str]:
        """Return the granularity defects and the register's count summary."""
