# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The lock directory, its owner file, release and stale-lock recovery."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.fakes.workflow_agents_fixtures import LOCK, OWNER, ROOT, Case, Folder, loads
from tools.workflow_agents import locking
from tools.workflow_agents.errors import ConfigError, RecoveryError

if TYPE_CHECKING:
    from pathlib import Path

SECOND = 2
UNVERIFIED = (
    "^lock owner cannot be verified; inspect the lock manually before recovery$"
)


class LockTests(Case):
    """with_lock creates the directory and owner file; release removes both."""

    def setUp(self) -> None:
        """Create an empty configuration folder."""
        self.folder = Folder()
        self.fs = self.folder.fs

    def test_lock_creation_cleanup_and_failures(self) -> None:
        """The owner records this pid; any failure removes the partial lock."""
        lock = locking.with_lock(self.fs, self.folder.probe, ROOT)
        self.assertEqual(lock, LOCK)
        self.assertEqual(loads(self.folder.text(OWNER)), {"pid": 123})
        self.assertEqual(self.folder.text(OWNER), '{"pid": 123}')
        self.assertEqual(
            (self.fs.nodes[LOCK].perm, self.fs.nodes[OWNER].perm), (0o700, 0o600)
        )
        self.assertEqual(
            self.fs.calls,
            [
                ("mkdir", LOCK, 0o700, False, False),
                ("create_exclusive", OWNER, 0o600, True),
            ],
        )
        with self.assertRaisesRegex(
            ConfigError,
            "^configuration lock exists: /virtual/opencode/"
            ".agent-harness-workflow-lock$",
        ):
            locking.with_lock(self.fs, self.folder.probe, ROOT)
        self.fs.calls.clear()
        locking.release_lock(self.fs, lock)
        self.assertEqual(self.fs.calls, [("unlink", OWNER), ("rmdir", LOCK)])
        self.assertFalse(self.folder.has(LOCK))
        self.fs.before("create_exclusive", OWNER, OSError("injected"))
        with self.assertRaisesRegex(OSError, "^injected$"):
            locking.with_lock(self.fs, self.folder.probe, ROOT)
        self.assertFalse(self.folder.has(LOCK))

    def test_failure_after_owner_created_removes_it(self) -> None:
        """An owner file left by a failed write is removed with the lock."""

        def create_then_fail() -> None:
            self.folder.put(OWNER, "partial")
            message = "flush"
            raise OSError(message)

        self.fs.before("create_exclusive", OWNER, create_then_fail)
        with self.assertRaisesRegex(OSError, "^flush$"):
            locking.with_lock(self.fs, self.folder.probe, ROOT)
        self.assertFalse(self.folder.has(OWNER))
        self.assertFalse(self.folder.has(LOCK))


class RecoveryLockTests(Case):
    """A stale lock is replaced only when its owner provably exited."""

    def setUp(self) -> None:
        """Create a folder holding a lock owned by pid 77."""
        self.folder = Folder()
        self.fs = self.folder.fs
        self.probe = self.folder.probe
        self.fs.add_dir(LOCK, 0o700)
        self.folder.put(OWNER, '{"pid": 77}')

    def test_absent_lock_is_simply_taken(self) -> None:
        """Without a lock, recovery takes a new one."""
        self.folder.remove(OWNER)
        self.folder.remove(LOCK)
        self.assertEqual(locking.recovery_lock(self.fs, self.probe, ROOT), LOCK)
        self.assertEqual(self.probe.calls, [("own_pid",)])

    def test_recovery_lock_proof_and_unknown_owners(self) -> None:
        """Malformed, linked, live or unprovable owners refuse recovery.

        Scenario: workflow-configuration/recover-transaction/unit/negative
        """
        for text in (
            "[]",
            "{}",
            "{broken",
            '{"pid":true}',
            '{"pid":0}',
            '{"pid":-1}',
            '{"pid":"7"}',
            '{"pid":123,"extra":1}',
            "\udcff",
        ):
            with self.subTest(text=text):
                self.fs.nodes[OWNER].data = text.encode("utf-8", "surrogateescape")
                with self.assertRaisesRegex(RecoveryError, UNVERIFIED):
                    locking.recovery_lock(self.fs, self.probe, ROOT)
                self.assertTrue(self.folder.has(LOCK))
        self.folder.put(OWNER, '{"pid": 1}')
        self.probe.alive[1] = True
        with self.assertRaisesRegex(
            RecoveryError,
            "^configuration lock owner is still running; recovery refused$",
        ):
            locking.recovery_lock(self.fs, self.probe, ROOT)
        self.probe.alive[1] = PermissionError()
        with self.assertRaisesRegex(
            RecoveryError, "^lock owner exit cannot be proved; recovery refused$"
        ):
            locking.recovery_lock(self.fs, self.probe, ROOT)
        self.probe.hold_error = BlockingIOError()
        with self.assertRaisesRegex(RecoveryError, UNVERIFIED):
            locking.recovery_lock(self.fs, self.probe, ROOT)
        self.assertTrue(self.folder.has(OWNER))

    def test_linked_or_missing_owner_refuses(self) -> None:
        """A linked lock, a linked owner or a missing owner cannot be verified."""
        self.folder.remove(OWNER)
        with self.assertRaisesRegex(RecoveryError, UNVERIFIED):
            locking.recovery_lock(self.fs, self.probe, ROOT)
        self.fs.add_link(OWNER, "elsewhere")
        with self.assertRaisesRegex(RecoveryError, UNVERIFIED):
            locking.recovery_lock(self.fs, self.probe, ROOT)
        self.folder.remove(OWNER)
        self.folder.remove(LOCK)
        self.fs.add_dir(ROOT / "real")
        self.fs.add_link(LOCK, "real")
        with self.assertRaisesRegex(RecoveryError, UNVERIFIED):
            locking.recovery_lock(self.fs, self.probe, ROOT)
        self.assertEqual(self.probe.calls, [("hold", OWNER)])

    def test_exited_owner_lock_is_replaced(self) -> None:
        """A lock whose owner exited is replaced by this process's lock.

        Scenario: workflow-configuration/recover-transaction/unit/positive
        """
        self.probe.alive[77] = False
        self.assertEqual(locking.recovery_lock(self.fs, self.probe, ROOT), LOCK)
        self.assertEqual(loads(self.folder.text(OWNER)), {"pid": 123})
        self.assertEqual(
            self.probe.calls,
            [("hold", OWNER), ("process_exists", 77), ("own_pid",), ("unhold", OWNER)],
        )
        changes = [
            call for call in self.fs.calls if call[0] in {"unlink", "rmdir", "mkdir"}
        ]
        self.assertEqual(
            changes,
            [("unlink", OWNER), ("rmdir", LOCK), ("mkdir", LOCK, 0o700, False, False)],
        )

    def test_inodes_compare_by_value_not_identity(self) -> None:
        """Equal inodes held as distinct objects match; a smaller inode refuses.

        Real inode numbers exceed CPython's small-integer cache, so a stat
        returns a new int object each time.
        """
        self.probe.alive[77] = False
        large = 10**12
        self.fs.nodes[LOCK].inode = large
        self.fs.nodes[OWNER].inode = large + 1

        def fresh_lock_inode() -> None:
            self.fs.nodes[LOCK].inode = int(str(large))

        def fresh_owner_inode() -> None:
            self.fs.nodes[OWNER].inode = int(str(large + 1))

        self.fs.before("stat", LOCK, fresh_lock_inode)
        self.fs.before("stat", OWNER, fresh_owner_inode)
        self.assertEqual(locking.recovery_lock(self.fs, self.probe, ROOT), LOCK)
        changed = "^configuration lock changed during verification; recovery refused$"
        for path in (LOCK, OWNER):
            with self.subTest(path=path):
                self.setUp()
                self.probe.alive[77] = False
                stats = 0

                def shrink_on_second_stat(target: Path = path) -> None:
                    nonlocal stats
                    stats += 1
                    if stats == SECOND:
                        self.fs.nodes[target].inode -= 1

                self.fs.before("stat", path, shrink_on_second_stat)
                with self.assertRaisesRegex(RecoveryError, changed):
                    locking.recovery_lock(self.fs, self.probe, ROOT)

    def test_lock_changes_during_verification_refuse(self) -> None:
        """A replaced lock, a replaced owner or changed owner text refuses."""
        self.probe.alive[77] = False
        changed = "^configuration lock changed during verification; recovery refused$"
        lock_stats = 0

        def replace_lock_on_second_stat() -> None:
            nonlocal lock_stats
            lock_stats += 1
            if lock_stats == SECOND:
                self.fs.nodes[LOCK].inode += 1000

        self.fs.before("stat", LOCK, replace_lock_on_second_stat)
        with self.assertRaisesRegex(RecoveryError, changed):
            locking.recovery_lock(self.fs, self.probe, ROOT)
        del self.fs.hooks["stat", LOCK]

        def replace_owner() -> None:
            self.fs.nodes[OWNER].inode += 1000

        self.fs.before("stat", OWNER, replace_owner)
        with self.assertRaisesRegex(RecoveryError, changed):
            locking.recovery_lock(self.fs, self.probe, ROOT)
        del self.fs.hooks["stat", OWNER]
        # Universal-newline reading hides the CR that the exact reread sees.
        self.folder.put(OWNER, '{"pid": 77}\r\n')
        with self.assertRaisesRegex(RecoveryError, changed):
            locking.recovery_lock(self.fs, self.probe, ROOT)
        self.assertTrue(self.folder.has(OWNER))
        # An edit after the hold to text that sorts before the recorded text.
        self.folder.put(OWNER, '{"pid": 77}')
        owner_stats = 0

        def shrink_on_second_stat() -> None:
            nonlocal owner_stats
            owner_stats += 1
            if owner_stats == SECOND:
                self.fs.nodes[OWNER].data = b'{"pid": 70}'

        self.fs.before("stat", OWNER, shrink_on_second_stat)
        with self.assertRaisesRegex(RecoveryError, changed):
            locking.recovery_lock(self.fs, self.probe, ROOT)
