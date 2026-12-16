# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""A ProcessRunner port that records each child and returns scripted results."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, NamedTuple

from tools.common.ports import ProcessResult

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from pathlib import Path


class Child(NamedTuple):
    """One recorded child: its argv, working directory and capture flag."""

    argv: tuple[str, ...]
    cwd: Path | None
    capture: bool


class RecordingRunner:
    """Records every run; an argv word selects a scripted result and a hook."""

    def __init__(self) -> None:
        """Start with no children and every child exiting 0."""
        self.children: list[Child] = []
        self.results: dict[str, ProcessResult] = {}
        self.hooks: dict[str, Callable[[tuple[str, ...]], object]] = {}

    def run(  # noqa: PLR0913 - the port's options
        self,
        argv: Sequence[str],
        *,
        cwd: Path | None,
        env: Mapping[str, str] | None,
        stdin: bytes | None,
        capture: bool,
        discard: bool,
        timeout: float | None,
    ) -> ProcessResult:
        """Record the child, run its hook and return its scripted result."""
        assert (env, stdin, discard, timeout) == (None, None, False, None)  # noqa: S101 - fake contract
        child = Child(tuple(argv), cwd, capture)
        self.children.append(child)
        for word in argv:
            if word in self.hooks:
                self.hooks[word](child.argv)
        for word in argv:
            if word in self.results:
                return self.results[word]
        return ProcessResult(0, b"")

    def actions(self) -> list[str]:
        """Return each child's script name and action word."""
        named = []
        for child in self.children:
            script = next(word for word in child.argv if word.endswith(".py"))
            index = child.argv.index(script)
            action = child.argv[index + 3 if "framework" in script else index + 1]
            named.append(script.rsplit("/", 1)[-1] + " " + action)
        return named
