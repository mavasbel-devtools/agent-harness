# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The error hierarchy whose class names the command line prints."""

from tests.fakes.workflow_agents_fixtures import Case
from tools.workflow_agents import errors


class ErrorHierarchyTests(Case):
    """Recovery diagnostics are configuration errors; pending is a recovery error."""

    def test_hierarchy_and_names(self) -> None:
        """Each class derives from the one before it and keeps its name."""
        self.assertEqual(errors.ConfigError.__mro__[1], Exception)
        self.assertEqual(errors.RecoveryError.__mro__[1], errors.ConfigError)
        self.assertEqual(errors.PendingTransaction.__mro__[1], errors.RecoveryError)
        names = [
            errors.ConfigError.__name__,
            errors.RecoveryError.__name__,
            errors.PendingTransaction.__name__,
        ]
        self.assertEqual(names, ["ConfigError", "RecoveryError", "PendingTransaction"])
