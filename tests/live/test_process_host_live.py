# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""ProcessHost against the running interpreter and environment."""

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

from tools.common.process_host import ProcessHost


class ProcessHostLiveTests(unittest.TestCase):
    """Each fact equals what the standard library reports."""

    def test_which_finds_sh_and_reads_interpreter_facts(self) -> None:
        """PATH lookup and interpreter facts are the process's own.

        Scenario: live/host/positive
        """
        host = ProcessHost()
        found = host.which("sh")
        self.assertIsNotNone(found)
        self.assertTrue(os.access(str(found), os.X_OK))
        major, minor, micro = (
            sys.version_info[0],
            sys.version_info[1],
            sys.version_info[2],
        )
        self.assertEqual(host.python_version(), (major, minor, micro))
        self.assertEqual(host.python_executable(), sys.executable)
        self.assertEqual(host.cache_tag(), sys.implementation.cache_tag)
        self.assertEqual(host.bytecode_magic(), importlib.util.MAGIC_NUMBER)
        self.assertEqual(host.home(), Path.home())
        self.assertEqual(host.cwd(), Path.cwd())
        self.assertEqual(host.temp_dir(), Path(tempfile.gettempdir()))
        self.assertIs(host.environ(), os.environ)

    def test_which_missing_name_is_none(self) -> None:
        """An unknown program name is absent, not an error.

        Scenario: live/host/negative
        """
        self.assertIsNone(ProcessHost().which("agent-harness-no-such-program"))


if __name__ == "__main__":
    unittest.main()
