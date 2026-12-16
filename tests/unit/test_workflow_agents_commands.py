# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The command line maps arguments to use cases and failures to safe text."""

from __future__ import annotations

import contextlib
import io
from pathlib import Path

from tests.fakes.console import RecordingConsole
from tests.fakes.workflow_agents_fixtures import Case, keyword_only
from tests.fakes.workflow_agents_use_cases import RecordingUseCases
from tools.workflow_agents import commands
from tools.workflow_agents.commands import ACTIONS, main
from tools.workflow_agents.errors import ConfigError, PendingTransaction, RecoveryError

BASE = ["--config", "/virtual/config", "--state", "/virtual/state"]


def safe(name: str) -> str:
    """Return the safe failure line for an error class name."""
    return "workflow-config: " + name + ": configuration operation failed safely\n"


PATHS = (Path("/virtual/config"), Path("/virtual/state"))


def run(
    arguments: list[str], use_cases: RecordingUseCases
) -> tuple[int, RecordingConsole]:
    """Run main with a recording console."""
    console = RecordingConsole()
    return main(arguments, use_cases, console), console


class EntryPointTests(Case):
    """Each action reaches its use case; failures never disclose details."""

    def test_cli_actions_and_known_safe_failures(self) -> None:
        """Results go to stdout; recovery text or the error class to stderr.

        Scenario: workflow-configuration/preflight-apply/unit/negative
        Scenario: workflow-configuration/recover-transaction/unit/negative
        """
        names = {
            "check": "check",
            "apply": "apply",
            "restore": "restore",
            "check-restore": "check_restore",
            "release-absent-builtins": "release_absent_builtins",
            "recover": "recover",
        }
        for action, name in names.items():
            for failure, code, stdout, stderr in (
                (None, 0, ["workflow-config: ok\n"], []),
                (
                    RecoveryError("pending transaction; run recover"),
                    1,
                    [],
                    ["workflow-config: pending transaction; run recover\n"],
                ),
                (PendingTransaction("pending"), 1, [], ["workflow-config: pending\n"]),
                (
                    OSError("private-secret"),
                    1,
                    [],
                    [safe("OSError")],
                ),
                (
                    ConfigError("private-secret"),
                    1,
                    [],
                    [safe("ConfigError")],
                ),
                (
                    ValueError("private-secret"),
                    1,
                    [],
                    [safe("ValueError")],
                ),
                (
                    TypeError("private-secret"),
                    1,
                    [],
                    [safe("TypeError")],
                ),
            ):
                with self.subTest(action=action, failure=failure):
                    use_cases = RecordingUseCases(failure=failure)
                    exit_code, console = run([action, *BASE], use_cases)
                    self.assertEqual(
                        (exit_code, console.stdout, console.stderr),
                        (code, stdout, stderr),
                    )
                    self.assertEqual([call[0] for call in use_cases.calls], [name])
                    self.assertEqual(use_cases.calls[0][1:3], PATHS)

    def test_unexpected_errors_propagate(self) -> None:
        """An error outside the safe set is not converted."""
        with self.assertRaises(KeyError):
            run(["check", *BASE], RecordingUseCases(failure=KeyError("x")))

    def test_drawio_options_are_parsed_and_passed(self) -> None:
        """Apply and check receive the decoded command and the enable flag."""
        for action in ("apply", "check"):
            use_cases = RecordingUseCases(result="applied")
            exit_code, console = run(
                [action, *BASE, "--drawio-command", '["drawio"]', "--drawio-enabled"],
                use_cases,
            )
            self.assertEqual(
                (exit_code, console.stdout), (0, ["workflow-config: applied\n"])
            )
            self.assertEqual(use_cases.calls, [(action, *PATHS, ["drawio"], True)])
            use_cases = RecordingUseCases()
            run([action, *BASE], use_cases)
            self.assertEqual(use_cases.calls, [(action, *PATHS, None, False)])
        use_cases = RecordingUseCases()
        exit_code, console = run(
            ["apply", *BASE, "--drawio-command", "{broken"], use_cases
        )
        self.assertEqual(
            (exit_code, console.stderr),
            (
                1,
                [safe("JSONDecodeError")],
            ),
        )
        self.assertEqual(use_cases.calls, [])

    def test_release_and_recover_reject_drawio_options(self) -> None:
        """Release and recovery refuse either drawio option before any call."""
        for action in ("release-absent-builtins", "recover"):
            for options in (
                ["--drawio-enabled"],
                ["--drawio-command", '["d"]'],
            ):
                with self.subTest(action=action, options=options):
                    use_cases = RecordingUseCases()
                    exit_code, console = run([action, *BASE, *options], use_cases)
                    self.assertEqual(
                        (exit_code, console.stderr),
                        (
                            1,
                            [safe("ConfigError")],
                        ),
                    )
                    self.assertEqual(use_cases.calls, [])

    def test_restore_and_preflight_ignore_drawio_options(self) -> None:
        """Restore and check-restore accept and ignore the drawio options."""
        for action, name in (
            ("restore", "restore"),
            ("check-restore", "check_restore"),
        ):
            use_cases = RecordingUseCases()
            exit_code, _ = run([action, *BASE, "--drawio-enabled"], use_cases)
            self.assertEqual((exit_code, use_cases.calls), (0, [(name, *PATHS)]))

    def test_dispatch_flag_is_keyword_only(self) -> None:
        """drawio_enabled is passed to the dispatcher by name only."""
        self.assertEqual(keyword_only(commands._dispatch), ["drawio_enabled"])  # noqa: SLF001

    def test_usage_errors_exit_two(self) -> None:
        """Unknown actions and missing paths are argparse usage errors."""
        self.assertEqual(
            ACTIONS,
            (
                "check",
                "check-restore",
                "apply",
                "restore",
                "release-absent-builtins",
                "recover",
            ),
        )
        for arguments in (
            ["unknown", *BASE],
            ["check", "--config", "/c"],
            ["check", "--state", "/s"],
            [],
        ):
            with self.subTest(arguments=arguments):
                use_cases = RecordingUseCases()
                stderr = io.StringIO()
                with (
                    contextlib.redirect_stderr(stderr),
                    self.assertRaises(SystemExit) as caught,
                ):
                    run(arguments, use_cases)
                self.assertEqual(caught.exception.code, 2)
                self.assertIn("usage:", stderr.getvalue())
                self.assertEqual(use_cases.calls, [])
