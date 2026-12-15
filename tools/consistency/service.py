# ruff: noqa: CPY001
"""Use cases of the consistency checker."""

from __future__ import annotations

# Runtime imports: an `if TYPE_CHECKING:` block would only add an equivalent
# mutant (`if not TYPE_CHECKING:`) to the mutation tier.
from pathlib import Path  # noqa: TC003
from typing import Callable

from tools.consistency.checks import Corpus, parse_terms, run_all
from tools.consistency.corpus import scenario_sources, tracked_documents
from tools.consistency.granularity import (
    missing,
    parse_register,
    scenario_tags,
    summary,
)

TERMS = "tests/consistency-terms.tsv"


class ConsistencyService:
    """Implements `ConsistencyUseCases` over two injected readers.

    `list_files(root)` returns the repository's tracked paths relative to
    `root`; `read_text(path)` returns a file's text. Both raise on failure.
    """

    def __init__(
        self, list_files: Callable[[Path], list[str]], read_text: Callable[[Path], str]
    ) -> None:
        """Keep the two readers."""
        self._list_files = list_files
        self._read_text = read_text

    def check_documents(self, root: Path) -> list[str]:
        """Return every finding of checks (a) to (j) for the repository `root`."""
        paths = self._list_files(root)
        documents = {
            path: self._read_text(root / path) for path in tracked_documents(paths)
        }
        terms = parse_terms(self._read_text(root / TERMS))
        return run_all(Corpus(documents, frozenset(paths), terms))

    def granularity(self, root: Path, register: Path) -> tuple[list[str], str]:
        """Return the granularity defects and the register's count summary."""
        rows = parse_register(self._read_text(register))
        sources = {
            path.split("/", 1)[1]: self._read_text(root / path)
            for path in scenario_sources(self._list_files(root))
        }
        return missing(rows, scenario_tags(sources)), summary(rows)
