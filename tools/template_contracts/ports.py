# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The inbound port of the template contract checker."""

from pathlib import Path
from typing import Protocol


class TemplateCheckUseCases(Protocol):
    """What the command line may ask of the checker; failures raise.

    Each method raises ValueError, KeyError, TypeError or re.error for a
    malformed contract or library and lets OSError from the filesystem
    propagate.
    """

    def validate_library(
        self, framework: Path, schemas: Path, content: Path
    ) -> "tuple[list[str], int]":
        """Return the findings over the framework's templates and their count."""

    def self_test(self, scratch: Path) -> None:
        """Run the isolated negative controls in scratch and print the result."""
