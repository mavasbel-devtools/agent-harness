# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The guard's command line: arity, dispatch, exit status and messages."""

from __future__ import annotations

import unittest
from typing import TYPE_CHECKING

from tests.fakes.console import RecordingConsole
from tools.framework_assets import commands

if TYPE_CHECKING:
    from pathlib import Path

SOURCE = "/source"
TARGET = "/target"
NAME = "skills/workflow-planning/SKILL.md"
USAGE = "usage: manage_framework_assets.py SOURCE TARGET check|reserve|copy FILE\n"
NONE: list[str] = []
FAILURE = "install: framework ownership preflight/publication failed: "


class RecordingGuard:
    """A GuardUseCases fake recording calls and raising a scripted error."""

    def __init__(self, error: Exception | None = None) -> None:
        """Script the error every call raises, or none."""
        self.calls: list[tuple[str, ...]] = []
        self.error = error

    def _call(self, *call: str) -> None:
        self.calls.append(call)
        if self.error is not None:
            raise self.error

    def check(self, source: Path, target: Path) -> None:
        """Record a check."""
        self._call("check", str(source), str(target))

    def reserve(self, source: Path, target: Path) -> None:
        """Record a reservation."""
        self._call("reserve", str(source), str(target))

    def copy(self, source: Path, target: Path, filename: str) -> None:
        """Record a copy."""
        self._call("copy", str(source), str(target), filename)


def same(test: unittest.TestCase, actual: object, expected: list[object]) -> None:
    """Compare with a typed expected list."""
    test.assertEqual(actual, expected)


def fresh(text: str) -> str:
    """Return an equal string that is not the interned literal."""
    return "".join(list(text))


class CommandTests(unittest.TestCase):
    """Exercise the command line with a recording guard and console."""

    def run_main(
        self, argv: list[str], guard: RecordingGuard
    ) -> tuple[int, RecordingConsole]:
        """Run main and return the status and the console."""
        console = RecordingConsole()
        return commands.main(argv, guard, console), console

    def test_invalid_arity_is_usage_error(self) -> None:
        """Return usage status 2 for any argument count but four.

        Scenario: skill-asset-guard/check-ownership/unit/negative
        """
        for argv in ([], ["--help"], [SOURCE, TARGET, "check"], [SOURCE] * 5):
            guard = RecordingGuard()
            with self.subTest(argv=argv):
                status, console = self.run_main(argv, guard)
                self.assertEqual((status, console.stderr), (2, [USAGE]))
                self.assertEqual(
                    console.stdout + [str(call) for call in guard.calls], NONE
                )

    def test_check_reserve_and_copy_dispatch(self) -> None:
        """Dispatch each action to exactly its use case, silently."""
        for action, call in (
            ("check", ("check", SOURCE, TARGET)),
            ("reserve", ("reserve", SOURCE, TARGET)),
            ("copy", ("copy", SOURCE, TARGET, NAME)),
        ):
            guard = RecordingGuard()
            with self.subTest(action=action):
                status, console = self.run_main(
                    [SOURCE, TARGET, fresh(action), NAME], guard
                )
                self.assertEqual(status, 0)
                same(self, guard.calls, [call])
                self.assertEqual(console.stdout + console.stderr, NONE)

    def test_unknown_action_is_rejected(self) -> None:
        """Reject any other action without calling the guard."""
        for action in ("", "a", "checks", "copy2", "unknown", "zzz", "CHECK"):
            guard = RecordingGuard()
            with self.subTest(action=action):
                status, console = self.run_main([SOURCE, TARGET, action, ""], guard)
                self.assertEqual(status, 1)
                self.assertEqual(
                    "".join(console.stderr),
                    FAILURE + "unknown framework guard action\n",
                )
                self.assertEqual(len(console.stderr), 1)
                self.assertEqual(len(guard.calls), 0)

    def test_failures_produce_nonzero_and_fixed_message(self) -> None:
        """Report OS and ownership failures on stderr with exit 1."""
        for error in (PermissionError(13, "Permission denied"), ValueError("changed")):
            guard = RecordingGuard(error)
            with self.subTest(error=error):
                status, console = self.run_main([SOURCE, TARGET, "copy", NAME], guard)
                self.assertEqual(status, 1)
                same(self, console.stderr, [FAILURE + str(error) + "\n"])
                self.assertEqual(console.stdout, NONE)

    def test_other_errors_propagate(self) -> None:
        """Only OSError and ValueError are mapped to exit 1."""
        guard = RecordingGuard(KeyError("bug"))
        with self.assertRaises(KeyError):
            self.run_main([SOURCE, TARGET, "check", ""], guard)


if __name__ == "__main__":
    unittest.main()
