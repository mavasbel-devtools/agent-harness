# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Errors of the workflow configuration tool; the CLI prints their class names."""


class ConfigError(Exception):
    """The configuration cannot be changed safely."""


class RecoveryError(ConfigError):
    """A static, credential-free recovery diagnostic suitable for the CLI."""


class PendingTransaction(RecoveryError):  # noqa: N818 - name fixed by the architecture tree
    """A durable transaction requires explicit recovery."""
