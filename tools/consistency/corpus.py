# ruff: noqa: CPY001
"""Choice of the tracked files the checks and the granularity report read."""

from __future__ import annotations

import posixpath

DOCUMENT_SUFFIXES = (".md", ".yaml", ".yml", ".graphql", ".drawio")
# docs/ holds project records, not harness text; tests/fixtures/ holds frozen
# copies of old templates that tests compare byte for byte.
EXCLUDED_PREFIXES = ("docs/", "tests/fixtures/")


def tracked_documents(paths: list[str]) -> list[str]:
    """Return the Markdown, YAML, GraphQL and draw.io paths the checks read."""
    return sorted(
        path
        for path in paths
        if path.endswith(DOCUMENT_SUFFIXES) and not path.startswith(EXCLUDED_PREFIXES)
    )


def scenario_sources(paths: list[str]) -> list[str]:
    """Return the test files under `tests/` that may carry scenario tags."""
    return sorted(
        path
        for path in paths
        if path.startswith("tests/")
        and not path.startswith(EXCLUDED_PREFIXES)
        and posixpath.basename(path).startswith("test")
        and path.endswith((".py", ".sh"))
    )
