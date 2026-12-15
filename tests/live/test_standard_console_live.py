# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""StandardConsole against the process's standard streams."""

import contextlib
import io
import unittest

from tools.common.standard_console import StandardConsole


class StandardConsoleLiveTests(unittest.TestCase):
    """Streams are looked up at each call, so redirection reaches them."""

    def test_out_and_err_reach_their_streams(self) -> None:
        """Text is written unchanged to the stream in use at call time.

        Scenario: live/console/positive
        """
        console = StandardConsole()
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            console.out("out\n")
            console.err("err")
        self.assertEqual((stdout.getvalue(), stderr.getvalue()), ("out\n", "err"))

    def test_closed_stream_raises(self) -> None:
        """Writing to a closed stream raises ValueError.

        Scenario: live/console/negative
        """
        closed = io.StringIO()
        closed.close()
        with contextlib.redirect_stderr(closed), self.assertRaises(ValueError):
            StandardConsole().err("lost")


if __name__ == "__main__":
    unittest.main()
