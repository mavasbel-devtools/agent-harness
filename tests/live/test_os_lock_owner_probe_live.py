# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""OsLockOwnerProbe against the real os, open and fcntl."""

import fcntl
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.workflow_agents.os_lock_owner_probe import OsLockOwnerProbe


class OsLockOwnerProbeLiveTests(unittest.TestCase):
    """The probe reports this process, holds owner files and probes pids."""

    def setUp(self) -> None:
        """Create a run-owned folder with one owner file."""
        temporary = tempfile.TemporaryDirectory(prefix="lock-owner-live-")
        self.addCleanup(temporary.cleanup)
        self.owner = Path(temporary.name) / "owner.json"
        self.owner.write_bytes(b'{"pid": 1}\r\n')
        self.probe = OsLockOwnerProbe()

    def enter(self, owner: Path) -> None:
        """Hold owner; reaching the body means the hold was granted."""
        with self.probe.hold(owner):
            self.fail("hold was granted")

    def test_own_pid_exists_and_flock_holds(self) -> None:
        """The own pid exists; a held owner reads its text and blocks other locks.

        Scenario: live/lock-owner/positive
        """
        self.assertEqual(self.probe.own_pid(), os.getpid())
        self.assertTrue(self.probe.process_exists(os.getpid()))
        with self.probe.hold(self.owner) as held:
            self.assertEqual(held.read(), '{"pid": 1}\n')
            self.assertEqual(held.inode(), self.owner.stat().st_ino)
            with self.owner.open() as other, self.assertRaises(BlockingIOError):
                fcntl.flock(other.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        with self.owner.open() as other:
            fcntl.flock(other.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_exited_child_is_absent_and_second_flock_fails(self) -> None:
        """An exited child does not exist; a second hold and a missing owner fail.

        Scenario: live/lock-owner/negative
        """
        exited = subprocess.Popen([sys.executable, "-c", "pass"])
        exited.wait(timeout=30)
        self.assertFalse(self.probe.process_exists(exited.pid))
        with self.probe.hold(self.owner), self.assertRaises(BlockingIOError):
            self.enter(self.owner)
        with self.assertRaises(FileNotFoundError):
            self.enter(self.owner.with_name("missing"))
        if os.getuid() != 0:
            with self.assertRaises(PermissionError):
                self.probe.process_exists(1)


if __name__ == "__main__":
    unittest.main()
