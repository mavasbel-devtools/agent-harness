# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The command line: parsing, dispatch, JSON output and error mapping."""

from __future__ import annotations

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout

from tests.fakes.console import RecordingConsole
from tests.fakes.dependencies_json import field, loads
from tools.dependencies import commands
from tools.dependencies.model import DependencyError

SKILL_REQUIRED = (
    "dependencies: --skill-dir is required for provision, check and remove\n"
)
GENERIC = "dependencies: dependency filesystem or metadata operation failed\n"


def same(test: unittest.TestCase, actual: object, expected: object) -> None:
    """Compare two values."""
    test.assertEqual(actual, expected)


def fresh(text: str) -> str:
    """Return an equal string that is not the interned literal."""
    return "".join(list(text))


class RecordingUseCases:
    """A DependencyUseCases fake recording calls and raising a scripted error."""

    def __init__(self, error: BaseException | None = None) -> None:
        """Script the error every call raises, or none."""
        self.calls: list[tuple[object, ...]] = []
        self.error = error
        self.report: dict[str, dict[str, object]] = {"node": {"ok": True}}

    def _call(self, *call: object) -> None:
        self.calls.append(call)
        if self.error is not None:
            raise self.error

    def provision(
        self, config_dir: str, skill_dir: str, scratch_dir: str | None
    ) -> str:
        """Record a provision."""
        self._call("provision", config_dir, skill_dir, scratch_dir)
        return "provisioned"

    def check(self, config_dir: str, skill_dir: str) -> dict[str, object]:
        """Record a check."""
        self._call("check", config_dir, skill_dir)
        return {"ownership": "safe to remove"}

    def remove(self, config_dir: str, skill_dir: str) -> str:
        """Record a removal."""
        self._call("remove", config_dir, skill_dir)
        return "removed"

    def command(self, config_dir: str) -> list[str]:
        """Record a command request."""
        self._call("command", config_dir)
        return ["node", config_dir + "/entry.js"]

    def doctor(self) -> dict[str, dict[str, object]]:
        """Record a doctor run."""
        self._call("doctor")
        return self.report


class CommandTests(unittest.TestCase):
    """Exercise main with a recording port and console."""

    def run_main(
        self, *argv: str, use_cases: RecordingUseCases | None = None
    ) -> tuple[int, RecordingConsole, RecordingUseCases]:
        """Run main; return the status, the console and the port."""
        port = use_cases or RecordingUseCases()
        console = RecordingConsole()
        status = commands.main([fresh(value) for value in argv], port, console)
        return status, console, port

    def test_cli_command_doctor_and_lifecycle_dispatch(self) -> None:
        """Each action calls its use case and prints its JSON result."""
        status, console, port = self.run_main("command", "--config-dir", "/config")
        same(
            self,
            (status, console.stdout, console.stderr),
            (0, ['["node", "/config/entry.js"]\n'], []),
        )
        same(self, port.calls, [("command", "/config")])
        status, console, port = self.run_main("doctor", "--config-dir", "/config")
        same(self, (status, console.stdout), (0, ['{"node": {"ok": true}}\n']))
        doctor = RecordingUseCases()
        doctor.report = {"z": {"ok": True, "b": 1, "a": 2}, "a": {"ok": False}}
        status, console, _ = self.run_main(
            "doctor", "--config-dir", "/config", use_cases=doctor
        )
        same(
            self,
            (status, console.stdout),
            (1, ['{"a": {"ok": false}, "z": {"a": 2, "b": 1, "ok": true}}\n']),
        )
        status, console, port = self.run_main(
            "provision",
            "--config-dir",
            "/config",
            "--skill-dir",
            "/skill",
            "--scratch-dir",
            "/scratch",
        )
        same(self, port.calls, [("provision", "/config", "/skill", "/scratch")])
        same(
            self,
            (status, console.stdout),
            (
                0,
                [
                    (
                        '{"dependency_dir": "/config/.agent-harness-dependencies", '
                        '"result": "provisioned", "skill_dir": "/skill"}\n'
                    )
                ],
            ),
        )
        status, console, port = self.run_main(
            "provision", "--config-dir", "/config", "--skill-dir", "/skill"
        )
        same(self, port.calls, [("provision", "/config", "/skill", None)])
        status, console, port = self.run_main(
            "check", "--config-dir", "/c", "--skill-dir", "/s"
        )
        same(self, port.calls, [("check", "/c", "/s")])
        same(
            self,
            field(loads(console.stdout[0]), "result"),
            {"ownership": "safe to remove"},
        )
        status, console, port = self.run_main(
            "remove", "--config-dir", "/c", "--skill-dir", "/s"
        )
        same(self, (status, port.calls), (0, [("remove", "/c", "/s")]))
        same(self, field(loads(console.stdout[0]), "result"), "removed")

    def test_cli_errors_hide_private_data_and_missing_skill(self) -> None:
        """A missing skill directory and every mapped error exit 1 on stderr."""
        for action in ("provision", "check", "remove"):
            for extra in ((), ("--skill-dir", "")):
                with self.subTest(action=action, extra=extra):
                    status, console, port = self.run_main(
                        action, "--config-dir", "/c", *extra
                    )
                    same(
                        self,
                        (status, console.stdout, console.stderr, port.calls),
                        (
                            1,
                            [],
                            [SKILL_REQUIRED],
                            [],
                        ),
                    )
        for error in (
            OSError("private token"),
            ValueError("private"),
            KeyError("private"),
            TypeError("private"),
        ):
            with self.subTest(error=error):
                port = RecordingUseCases(error)
                status, console, _ = self.run_main(
                    "remove", "--config-dir", "/c", "--skill-dir", "/s", use_cases=port
                )
                same(self, (status, console.stdout, console.stderr), (1, [], [GENERIC]))
        status, console, _ = self.run_main(
            "command",
            "--config-dir",
            "/c",
            use_cases=RecordingUseCases(DependencyError("the reason")),
        )
        same(self, (status, console.stderr), (1, ["dependencies: the reason\n"]))
        with self.assertRaisesRegex(RuntimeError, "unexpected"):
            self.run_main(
                "doctor",
                "--config-dir",
                "/c",
                use_cases=RecordingUseCases(RuntimeError("unexpected")),
            )

    def test_usage_errors_and_help_come_from_the_parser(self) -> None:
        """Unknown actions and a missing configuration exit 2; help exits 0."""
        for argv in (("unknown", "--config-dir", "/c"), ("check",), ()):
            with self.subTest(argv=argv), redirect_stderr(io.StringIO()) as error:
                with self.assertRaises(SystemExit) as raised:
                    self.run_main(*argv)
                same(self, raised.exception.code, 2)
                self.assertIn("usage:", error.getvalue())
        with (
            redirect_stdout(io.StringIO()) as output,
            self.assertRaises(SystemExit) as raised,
        ):
            self.run_main("--help")
        same(self, raised.exception.code, 0)
        self.assertIn(
            "Provision pinned harness dependencies without changing OpenCode "
            "configuration.",
            output.getvalue(),
        )
        self.assertIn("{provision,check,remove,command,doctor}", output.getvalue())


if __name__ == "__main__":
    unittest.main()
