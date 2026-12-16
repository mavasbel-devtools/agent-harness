# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The inbound port of dependency provisioning."""

from typing import Protocol


class DependencyUseCases(Protocol):
    """What the command line may ask of dependency provisioning; failures raise.

    Each method raises DependencyError for a rejection and lets OSError and
    malformed-metadata errors (ValueError, KeyError, TypeError) propagate.
    """

    def provision(
        self, config_dir: str, skill_dir: str, scratch_dir: "str | None"
    ) -> str:
        """Provision or repeat the owned installation; return the result text."""

    def check(self, config_dir: str, skill_dir: str) -> dict[str, object]:
        """Return the removal safety and the prerequisite report."""

    def remove(self, config_dir: str, skill_dir: str) -> str:
        """Remove the verified owned installation; return the result text."""

    def command(self, config_dir: str) -> list[str]:
        """Return the drawio MCP server command line."""

    def doctor(self) -> dict[str, dict[str, object]]:
        """Return the prerequisite report of every probed tool."""
