# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""SubprocessRunner against real child processes."""

import sys
import tempfile
import unittest
from pathlib import Path

from tools.common.ports import ProcessResult, ProcessTimeout
from tools.common.subprocess_runner import SubprocessRunner

PRINT = (
    "import os, sys\n"
    "sys.stdout.write(os.getcwd() + '|' + os.environ.get('X', '') + '|')\n"
    "sys.stdout.write(sys.stdin.read())\n"
    "sys.stderr.write('noise')\n"
)


class SubprocessRunnerLiveTests(unittest.TestCase):
    """Capture, discard and inherit modes, start failures and timeouts."""

    def test_capture_and_inherit_modes(self) -> None:
        """Capture returns stdout; discard and inherit return no bytes.

        Scenario: live/processes/positive
        """
        runner = SubprocessRunner()
        with tempfile.TemporaryDirectory(prefix="subprocess-live-") as name:
            cwd = Path(name).resolve()
            argv = [sys.executable, "-B", "-c", PRINT]
            captured = runner.run(
                argv,
                cwd=cwd,
                env={"X": "set"},
                stdin=b"in",
                capture=True,
                discard=False,
                timeout=30,
            )
            self.assertEqual(
                captured, ProcessResult(0, (str(cwd) + "|set|in").encode())
            )
            discarded = runner.run(
                [*argv[:3], "import sys; sys.exit(3)"],
                cwd=None,
                env=None,
                stdin=None,
                capture=False,
                discard=True,
                timeout=None,
            )
            self.assertEqual(discarded, ProcessResult(3, b""))
            inherited = runner.run(
                [sys.executable, "-B", "-c", "pass"],
                cwd=None,
                env=None,
                stdin=None,
                capture=False,
                discard=False,
                timeout=30,
            )
            self.assertEqual(inherited, ProcessResult(0, b""))
        self.assertFalse(cwd.exists())

    def test_missing_executable_and_timeout(self) -> None:
        """A missing program raises OSError; an overrun raises ProcessTimeout.

        Scenario: live/processes/negative
        """
        runner = SubprocessRunner()
        with self.assertRaises(FileNotFoundError):
            runner.run(
                ["/nonexistent/agent-harness-program"],
                cwd=None,
                env=None,
                stdin=None,
                capture=True,
                discard=False,
                timeout=5,
            )
        with self.assertRaises(ProcessTimeout):
            runner.run(
                [sys.executable, "-B", "-c", "import time; time.sleep(30)"],
                cwd=None,
                env=None,
                stdin=None,
                capture=True,
                discard=False,
                timeout=0.5,
            )


if __name__ == "__main__":
    unittest.main()
