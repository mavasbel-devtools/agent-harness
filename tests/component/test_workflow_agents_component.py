# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The workflow configuration feature through its inbound port, with fakes.

The real core runs over an in-memory filesystem and a scripted lock-owner
probe. Abrupt stops are BaseException subclasses raised by filesystem hooks;
a process exit also blocks the lock release, as a killed process would.
"""

from __future__ import annotations

import unittest
from functools import partial
from typing import TYPE_CHECKING

from tests.fakes.console import RecordingConsole
from tests.fakes.workflow_agents_fixtures import (
    CONFIG,
    LOCK,
    OWNER,
    ROOT,
    STATE,
    Case,
    Folder,
    dumps,
    loads,
    owned_with_builtins,
    pending,
)
from tests.fakes.workflow_agents_probe import FakeLockOwnerProbe
from tools.workflow_agents import locking
from tools.workflow_agents.commands import main
from tools.workflow_agents.errors import ConfigError, PendingTransaction, RecoveryError
from tools.workflow_agents.fields import (
    RELEASABLE_PATHS,
    managed_document,
    raw_field,
    semantic,
    set_field,
)
from tools.workflow_agents.service import WorkflowConfigService
from tools.workflow_agents.state import digest, items, record, render_state

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from tools.workflow_agents.ports import WorkflowConfigUseCases

CONFIG_TMP = ROOT / ".opencode.jsonc.harness-tmp"
STATE_TMP = ROOT / ".state.json.harness-tmp"
FSYNC_AT = {"after-journal": 1, "after-config": 2, "after-final": 3}
CRASHED_PID = 4242


class AbruptStop(BaseException):
    """Simulate a stop that intentionally bypasses ordinary rollback."""


class ProcessExit(BaseException):
    """Simulate os._exit: nothing after it runs, not even the lock release."""


class LifecycleTests(Case):
    """Every use case over one fake configuration folder."""

    def setUp(self) -> None:
        """Create an empty folder and the service over it."""
        self.folder = Folder()
        self.fs = self.folder.fs
        self.config: WorkflowConfigUseCases = WorkflowConfigService(
            self.fs, self.folder.probe
        )

    def put(self, text: str, path: Path = CONFIG) -> None:
        """Write a file in the fake folder."""
        self.folder.put(path, text)

    def text(self, path: Path = CONFIG) -> str:
        """Return a file's text."""
        return self.folder.text(path)

    def snapshot(self) -> tuple[bytes | None, bytes | None]:
        """Return the bytes of the configuration and the state, None when absent."""
        config = self.fs.data(CONFIG) if self.folder.has(CONFIG) else None
        state = self.fs.data(STATE) if self.folder.has(STATE) else None
        return config, state

    def apply(self, drawio: object = None, *, enabled: bool = False) -> str:
        """Apply through the port."""
        return self.config.apply(CONFIG, STATE, drawio, drawio_enabled=enabled)

    def check(self, drawio: object = None) -> str:
        """Preflight apply through the port."""
        return self.config.check(CONFIG, STATE, drawio, drawio_enabled=False)

    def actions(self) -> dict[str, Callable[[], str]]:
        """Return check, check_restore, apply and restore as calls."""
        return {
            "check": self.check,
            "check_restore": lambda: self.config.check_restore(CONFIG, STATE),
            "apply": self.apply,
            "restore": lambda: self.config.restore(CONFIG, STATE),
        }

    def legacy(self) -> dict[str, object]:
        """Install a legacy (version 1) state and its managed document."""
        original = '// original\n{"default_agent":"user","other":1}'
        installed = managed_document(original)
        state: dict[str, object] = {
            "version": 1,
            "original": original,
            "original_exists": True,
            "original_sha256": digest(original),
            "installed_sha256": digest(installed),
        }
        self.put(installed)
        self.put(dumps(state), STATE)
        return state

    def legacy_with_builtins(self) -> str:
        """Install a v2 state that still owns both builtin disabled fields."""
        original = '// original\n{"default_agent":"user","other":1}'
        installed, state = owned_with_builtins(original)
        self.put(installed)
        self.put(render_state(state), STATE)
        return render_state(state)

    def remove_builtin_disabled(self) -> None:
        """Remove both builtin disabled fields, keeping a trailing comment."""
        current = self.text()
        for path in RELEASABLE_PATHS:
            current = set_field(current, path, None)
        self.put(current + "\n// released behavior\n")

    def run_cli(self, *arguments: str) -> tuple[int, RecordingConsole]:
        """Run the command line over the fake folder."""
        console = RecordingConsole()
        argv = [*arguments, "--config", str(CONFIG), "--state", str(STATE)]
        return main(argv, self.config, console), console

    def test_apply_and_restore_existing_configuration_exactly(self) -> None:
        """Apply then restore returns the exact original bytes.

        Scenario: workflow-configuration/apply/component/positive
        """
        original = '{\n  // retained\n  "theme": "dark"\n}\n'
        self.put(original)
        self.assertEqual(self.apply(), "applied")
        self.assertTrue(self.folder.has(STATE))
        self.assertEqual(self.apply(), "already applied")
        self.assertEqual(self.config.restore(CONFIG, STATE), "restored")
        self.assertEqual(self.text(), original)
        self.assertFalse(self.folder.has(STATE))

    def test_apply_writes_journal_then_configuration_then_state(self) -> None:
        """The lock comes first, then journal, configuration, final state, release."""
        self.put("{}")
        self.apply()
        self.assertEqual(
            self.folder.writes(),
            [
                ("mkdir", LOCK, 0o700, False, False),
                ("create_exclusive", OWNER, 0o600, True),
                ("create_exclusive", STATE_TMP, 0o600, True),
                ("replace", STATE_TMP, STATE),
                ("create_exclusive", CONFIG_TMP, 0o600, True),
                ("replace", CONFIG_TMP, CONFIG),
                ("create_exclusive", STATE_TMP, 0o600, True),
                ("replace", STATE_TMP, STATE),
                ("unlink", OWNER),
                ("rmdir", LOCK),
            ],
        )

    def test_apply_creates_and_restore_removes_absent_configuration(self) -> None:
        """An absent configuration is created and removed again."""
        self.assertEqual(self.apply(), "applied")
        self.assertTrue(self.folder.has(CONFIG))
        self.assertEqual(self.config.restore(CONFIG, STATE), "restored")
        self.assertFalse(self.folder.has(CONFIG))

    def test_restore_refuses_changed_configuration_and_keeps_state(self) -> None:
        """A changed owned field refuses restore and keeps the evidence.

        Scenario: workflow-configuration/restore/component/negative
        """
        self.put("{}\n")
        self.apply()
        self.put('{ "user": "edit" }\n')
        with self.assertRaisesRegex(
            ConfigError, "harness-owned configuration field changed: default_agent"
        ):
            self.config.restore(CONFIG, STATE)
        self.assertTrue(self.folder.has(STATE))
        self.assertEqual(self.text(), '{ "user": "edit" }\n')

    def test_apply_refuses_existing_state_with_changed_configuration(self) -> None:
        """A changed owned field refuses a repeated apply."""
        self.put("{}")
        self.apply()
        self.put('{ "other": true }')
        with self.assertRaisesRegex(
            ConfigError, "harness-owned configuration field changed: default_agent"
        ):
            self.apply()

    def test_lock_blocks_apply(self) -> None:
        """An existing lock refuses apply and is kept.

        Scenario: workflow-configuration/apply/component/negative
        """
        self.fs.add_dir(LOCK)
        with self.assertRaisesRegex(ConfigError, "lock exists"):
            self.apply()
        self.assertTrue(self.folder.has(LOCK))
        self.assertEqual(self.folder.writes(), [("mkdir", LOCK, 0o700, False, False)])

    def test_restore_without_state_is_noop(self) -> None:
        """Without a state there is nothing to restore.

        Scenario: workflow-configuration/restore/component/positive
        """
        self.assertEqual(self.config.restore(CONFIG, STATE), "nothing to restore")
        self.assertEqual(self.folder.writes(), [])

    def test_fresh_repeat_restore_with_unrelated_drift(self) -> None:
        """Unrelated drift survives repeated apply and restore.

        Scenario: workflow-configuration/restore/component/positive
        """
        self.put(
            '// heading\n{"default_agent":"user",'
            '"agents":{"plan":{"disabled":false,"color":"red"}}}'
        )
        self.assertEqual(self.apply(), "applied")
        self.assertEqual(self.fs.nodes[STATE].perm, 0o600)
        self.assertEqual(self.apply(), "already applied")
        self.put(set_field(self.text(), ("theme",), '"dark"') + "\n// later comment\n")
        drift = self.text()
        self.assertEqual(self.apply(), "already applied")
        self.assertEqual(self.text(), drift)
        self.assertEqual(self.config.restore(CONFIG, STATE), "restored")
        restored = self.text()
        self.assertIn("// later comment", restored)
        self.assertIn("// heading", restored)
        self.assertEqual(
            semantic(restored),
            {
                "default_agent": "user",
                "agents": {"plan": {"disabled": False, "color": "red"}},
                "theme": "dark",
            },
        )
        self.assertFalse(self.folder.has(STATE))

    def test_exact_original_bytes_and_original_absence(self) -> None:
        """Exact bytes (CRLF, UTF-8) come back; an absent original stays absent."""
        original = (
            b'// heading\r\n{ "default_agent" : "user", "emoji": "\xc3\xa9" }\r\n'
        )
        self.fs.add_file(CONFIG, original, 0o600)
        self.apply()
        self.apply(["drawio"])
        self.config.restore(CONFIG, STATE)
        self.assertEqual(self.fs.data(CONFIG), original)
        self.folder.remove(CONFIG)
        self.apply()
        self.config.restore(CONFIG, STATE)
        self.assertFalse(self.folder.has(CONFIG))

    def test_exact_legacy_original_bytes(self) -> None:
        """A legacy state restores its exact original.

        Scenario: workflow-configuration/migrate-legacy-state/component/positive
        """
        legacy = self.legacy()
        self.apply()
        self.config.restore(CONFIG, STATE)
        self.assertEqual(self.text(), legacy["original"])

    def test_restore_preflight_never_writes_and_rejects_owned_drift(self) -> None:
        """The restore preflight writes nothing and refuses owned drift.

        Scenario: workflow-configuration/preflight-restore/component/positive
        """
        self.assertEqual(self.config.check_restore(CONFIG, STATE), "nothing to restore")
        self.apply()
        before = self.snapshot(), self.fs.names()
        writes = len(self.folder.writes())
        self.assertEqual(
            self.config.check_restore(CONFIG, STATE), "restore preflight passed"
        )
        self.assertEqual((self.snapshot(), self.fs.names()), before)
        self.assertEqual(len(self.folder.writes()), writes)
        self.put(set_field(self.text(), ("default_agent",), '"user"'))
        with self.assertRaises(ConfigError):
            self.config.check_restore(CONFIG, STATE)

    def test_owned_drift_rejects_every_action(self) -> None:
        """Owned drift refuses every action without writing.

        Scenario: workflow-configuration/preflight-apply/component/negative
        """
        self.apply()
        self.put(set_field(self.text(), ("default_agent",), '"changed"'))
        original = self.snapshot()
        for name, action in self.actions().items():
            with self.subTest(action=name), self.assertRaises(ConfigError):
                action()
            self.assertEqual(self.snapshot(), original)

    def test_explicit_legacy_release_is_state_only_and_preserves_evidence(self) -> None:
        """Release keeps the configuration and records the previous evidence.

        Scenario: workflow-configuration/release-absent-builtins/component/positive
        """
        self.legacy_with_builtins()
        self.remove_builtin_disabled()
        before = self.fs.data(CONFIG)
        evidence = self.text(STATE)
        with self.assertRaises(ConfigError):
            self.check()
        self.assertIn(
            "configuration unchanged",
            self.config.release_absent_builtins(CONFIG, STATE),
        )
        self.assertEqual(self.fs.data(CONFIG), before)
        released = loads(self.text(STATE))
        self.assertNotIn("legacy_evidence", released)
        self.assertEqual(released["pre_release_state"], evidence)
        self.assertEqual(
            released["released_paths"], [list(path) for path in RELEASABLE_PATHS]
        )
        self.assertEqual(len(items(released["fields"])), 3)
        self.assertEqual(self.fs.nodes[STATE].perm, 0o600)
        self.assertEqual(self.check(), "preflight passed")
        self.assertEqual(self.apply(), "already applied")
        self.assertEqual(self.fs.data(CONFIG), before)
        state_bytes = self.fs.data(STATE)
        self.assertIn(
            "already released", self.config.release_absent_builtins(CONFIG, STATE)
        )
        self.assertEqual(self.fs.data(STATE), state_bytes)
        self.config.restore(CONFIG, STATE)
        restored = record(semantic(self.text()))
        self.assertEqual(restored["default_agent"], "user")
        self.assertIsNone(raw_field(self.text(), ("agents", "plan", "disabled")))
        self.assertIsNone(raw_field(self.text(), ("agents", "build", "disabled")))
        self.assertIn("// released behavior", self.text())

    def test_v2_release_preserves_later_builtin_customizations_and_drawio(self) -> None:
        """Later builtin customizations survive restore; drawio is removed.

        Scenario: workflow-configuration/release-absent-builtins/component/positive
        """
        self.put('{"agents":{"plan":{"disabled":false},"build":{"disabled":false}}}')
        self.apply(["drawio"])
        before_release = self.text(STATE)
        self.remove_builtin_disabled()
        self.config.release_absent_builtins(CONFIG, STATE)
        released = loads(self.text(STATE))
        self.assertEqual(released["pre_release_state"], before_release)
        current = set_field(self.text(), ("agents", "plan", "disabled"), "false")
        current = set_field(
            current, ("agents", "build"), '{"disabled":"custom","color":"blue"}'
        )
        self.put(current)
        self.check()
        self.apply()
        self.assertEqual(self.text(), current)
        self.config.check_restore(CONFIG, STATE)
        self.config.restore(CONFIG, STATE)
        self.assertEqual(
            record(semantic(self.text()))["agents"],
            {
                "plan": {"disabled": False},
                "build": {"disabled": "custom", "color": "blue"},
            },
        )
        self.assertIsNone(raw_field(self.text(), ("mcp", "servers", "drawio")))

    def test_release_rejects_present_fields_and_other_owned_drift(self) -> None:
        """Release needs both fields absent and the default still owned.

        Scenario: workflow-configuration/release-absent-builtins/component/negative
        """
        for absent_count in (0, 1, 2):
            self.legacy_with_builtins()
            current = self.text()
            for path in RELEASABLE_PATHS[:absent_count]:
                current = set_field(current, path, None)
            if absent_count == len(RELEASABLE_PATHS):
                current = set_field(current, ("default_agent",), '"different"')
            self.put(current)
            before = self.snapshot()
            with (
                self.subTest(absent_count=absent_count),
                self.assertRaises(ConfigError),
            ):
                self.config.release_absent_builtins(CONFIG, STATE)
            self.assertEqual(self.snapshot(), before)

    def test_released_default_drift_still_rejects(self) -> None:
        """After release the default agent is still owned."""
        self.legacy()
        self.remove_builtin_disabled()
        self.config.release_absent_builtins(CONFIG, STATE)
        self.put(set_field(self.text(), ("default_agent",), '"different"'))
        before = self.snapshot()
        for name, action in self.actions().items():
            with self.subTest(action=name), self.assertRaises(ConfigError):
                action()
        self.assertEqual(self.snapshot(), before)

    def test_release_rejects_bad_legacy_hashes(self) -> None:
        """A legacy state with a bad digest cannot be released.

        Scenario: workflow-configuration/migrate-legacy-state/component/negative
        """
        for key in ("original_sha256", "installed_sha256"):
            state = self.legacy()
            self.remove_builtin_disabled()
            state[key] = "invalid"
            self.put(dumps(state), STATE)
            before = self.snapshot()
            with self.subTest(key=key), self.assertRaises(ConfigError):
                self.config.release_absent_builtins(CONFIG, STATE)
            self.assertEqual(self.snapshot(), before)

    def test_release_state_shapes_and_integrity(self) -> None:
        """Tampered release fields are rejected even with a valid seal."""
        self.legacy()
        self.remove_builtin_disabled()
        self.config.release_absent_builtins(CONFIG, STATE)
        original = self.text(STATE)
        changes: tuple[dict[str, object], ...] = (
            {"released_paths": [["default_agent"]]},
            {"released_paths": [["agents", "plan", "disabled"]]},
            {"released_paths": None},
            {"pre_release_state": None},
            {"unknown_release_flag": True},
            {"version": True},
        )
        for change in changes:
            state = loads(original)
            state.update(change)
            state.pop("state_sha256")
            state["state_sha256"] = digest(dumps_sorted(state))
            self.put(dumps(state), STATE)
            with self.subTest(change=change), self.assertRaises(ConfigError):
                self.check()
        self.put(original.replace("pre_release_state", "invalid_evidence"), STATE)
        with self.assertRaises(ConfigError):
            self.check()

    def test_release_failed_atomic_write_retains_original_state(self) -> None:
        """A failure after the state was replaced restores the old state."""
        self.legacy()
        self.remove_builtin_disabled()
        before = self.snapshot()
        self.fs.before("fsync_directory", ROOT, once(OSError("injected after replace")))
        with self.assertRaises(OSError):
            self.config.release_absent_builtins(CONFIG, STATE)
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.folder.has(LOCK))

    def test_release_cli_is_explicit(self) -> None:
        """The release action succeeds and leaves the configuration bytes.

        Scenario: workflow-configuration/release-absent-builtins/component/negative
        """
        self.legacy()
        self.remove_builtin_disabled()
        before = self.fs.data(CONFIG)
        code, console = self.run_cli("release-absent-builtins")
        self.assertEqual(code, 0, console.stderr)
        self.assertEqual(
            console.stdout,
            [
                (
                    "workflow-config: builtin disabled fields released; "
                    "configuration unchanged\n"
                )
            ],
        )
        self.assertEqual(self.fs.data(CONFIG), before)
        code, console = self.run_cli("release-absent-builtins", "--drawio-enabled")
        self.assertEqual(
            (code, console.stderr),
            (
                1,
                [
                    (
                        "workflow-config: ConfigError: "
                        "configuration operation failed safely\n"
                    )
                ],
            ),
        )

    def interrupt(
        self,
        action: Callable[[], str],
        boundary: str,
        error: BaseException | None = None,
    ) -> None:
        """Run action and stop it abruptly at boundary."""
        stop = error or AbruptStop()
        if boundary == "before-journal":
            self.fs.before("create_exclusive", STATE_TMP, stop)
        else:
            self.fs.before("fsync_directory", ROOT, once(stop, FSYNC_AT[boundary]))
        try:
            with self.assertRaises(type(stop)):
                action()
        finally:
            self.fs.hooks.clear()

    def test_abrupt_apply_and_restore_boundaries_recover_consistently(self) -> None:
        """Every interruption point is either clean or completed by recovery.

        Scenario: workflow-configuration/recover-transaction/component/positive
        """
        for operation in ("apply", "restore"):
            for boundary in (
                "before-journal",
                "after-journal",
                "after-config",
                "after-final",
            ):
                with self.subTest(operation=operation, boundary=boundary):
                    self.setUp()
                    original = (
                        '// original secret-value\n{"default_agent":"user","other":1}\n'
                    )
                    self.put(original)
                    if operation == "restore":
                        self.apply()
                    before = self.snapshot()
                    self.interrupt(self.actions()[operation], boundary)
                    if boundary in ("after-journal", "after-config"):
                        envelope = loads(self.text(STATE))
                        self.assertEqual(pending(envelope)["operation"], operation)
                        self.assertEqual(self.fs.nodes[STATE].perm, 0o600)
                        for action in self.actions().values():
                            unchanged = self.snapshot()
                            with self.assertRaises(PendingTransaction):
                                action()
                            self.assertEqual(self.snapshot(), unchanged)
                    self.config.recover(CONFIG, STATE)
                    if boundary == "before-journal":
                        self.assertEqual(self.snapshot(), before)
                    elif operation == "apply":
                        self.assertEqual(self.check(), "preflight passed")
                        self.assertEqual(
                            record(semantic(self.text()))["default_agent"],
                            "coding-planner",
                        )
                        self.assertNotIn("pending_transaction", loads(self.text(STATE)))
                    else:
                        self.assertFalse(self.folder.has(STATE))
                        self.assertEqual(self.text(), original)
                    self.assertFalse(self.folder.has(LOCK))

    def test_recovery_handles_original_absence(self) -> None:
        """Recovery creates or removes an absent original as recorded."""
        self.interrupt(self.apply, "after-journal")
        self.assertFalse(self.folder.has(CONFIG))
        self.config.recover(CONFIG, STATE)
        self.assertTrue(self.folder.has(CONFIG))
        self.interrupt(lambda: self.config.restore(CONFIG, STATE), "after-final")
        self.assertFalse(self.folder.has(CONFIG))
        self.assertFalse(self.folder.has(STATE))
        self.config.recover(CONFIG, STATE)
        self.assertFalse(self.folder.has(CONFIG))

    def test_recovery_rejects_any_unrecorded_config_edit(self) -> None:
        """An edit after the interruption refuses recovery."""
        self.put("{}")
        self.interrupt(self.apply, "after-journal")
        self.put("{}\n// user changed this after interruption\n")
        before = self.snapshot()
        with self.assertRaisesRegex(RecoveryError, "differs from transaction evidence"):
            self.config.recover(CONFIG, STATE)
        self.assertEqual(self.snapshot(), before)

    def test_recovery_rejects_live_and_unverifiable_lock_owners(self) -> None:
        """A live, unprovable or unreadable owner refuses recovery.

        Scenario: workflow-configuration/recover-transaction/component/negative
        """
        self.interrupt(self.apply, "after-journal")
        lock = locking.with_lock(self.fs, self.folder.probe, ROOT)
        before = self.fs.data(STATE), self.fs.data(OWNER)
        self.folder.probe.alive[123] = True
        with self.assertRaisesRegex(RecoveryError, "still running"):
            self.config.recover(CONFIG, STATE)
        self.assertEqual((self.fs.data(STATE), self.fs.data(OWNER)), before)
        self.folder.probe.alive[123] = PermissionError()
        with self.assertRaisesRegex(RecoveryError, "cannot be proved"):
            self.config.recover(CONFIG, STATE)
        locking.release_lock(self.fs, lock)
        self.fs.add_dir(LOCK)
        with self.assertRaisesRegex(RecoveryError, "cannot be verified"):
            self.config.recover(CONFIG, STATE)
        self.assertTrue(self.folder.has(LOCK))

    def test_real_process_exit_retains_lock_and_recovery_proves_exit(self) -> None:
        """An exited process leaves its lock; recovery proves the exit."""
        for operation, boundary in (
            ("apply", "after-journal"),
            ("restore", "after-config"),
            ("apply", "after-final"),
            ("restore", "after-final"),
        ):
            with self.subTest(operation=operation, boundary=boundary):
                self.setUp()
                original = '// private-secret\n{"default_agent":"user"}'
                self.put(original)
                if operation == "restore":
                    self.apply()
                crashed = FakeLockOwnerProbe(self.fs, CRASHED_PID)
                exit_now = ProcessExit()

                def die(exit_now: ProcessExit = exit_now) -> None:
                    self.fs.hooks["unlink", OWNER] = exit_now
                    raise exit_now

                dying: WorkflowConfigUseCases = WorkflowConfigService(self.fs, crashed)
                calls: dict[str, Callable[[], str]] = {
                    "apply": partial(
                        dying.apply, CONFIG, STATE, None, drawio_enabled=False
                    ),
                    "restore": partial(dying.restore, CONFIG, STATE),
                }
                self.fs.before(
                    "fsync_directory", ROOT, once_call(die, FSYNC_AT[boundary])
                )
                with self.assertRaises(ProcessExit):
                    calls[operation]()
                self.fs.hooks.clear()
                self.assertEqual(loads(self.text(OWNER))["pid"], CRASHED_PID)
                before = self.snapshot(), self.fs.data(OWNER)
                code, console = self.run_cli("check")
                self.assertEqual(code, 1)
                expected = (
                    "configuration lock exists"
                    if boundary == "after-final"
                    else "pending configuration transaction"
                )
                self.assertIn(expected, console.stderr[0])
                self.assertIn("recover", console.stderr[0])
                self.assertNotIn(
                    "private-secret", "".join(console.stdout + console.stderr)
                )
                self.assertEqual((self.snapshot(), self.fs.data(OWNER)), before)
                self.folder.probe.alive[CRASHED_PID] = False
                code, console = self.run_cli("recover")
                self.assertEqual(code, 0, console.stderr)
                self.assertFalse(self.folder.has(LOCK))
                if operation == "apply":
                    self.check()
                else:
                    self.assertEqual(self.text(), original)
                    self.assertFalse(self.folder.has(STATE))

    def test_recovery_refuses_corrupted_journal(self) -> None:
        """Every corrupted journal is refused without changes.

        Scenario: workflow-configuration/recover-transaction/component/negative
        """
        self.interrupt(self.apply, "after-journal")
        original = self.text(STATE)
        for mutation in (
            "unknown-field",
            "bad-image-hash",
            "bad-operation",
            "bad-after-state",
        ):
            envelope = loads(original)
            transaction = pending(envelope)
            if mutation == "unknown-field":
                transaction["unknown"] = True
            elif mutation == "bad-image-hash":
                record(transaction["after_config"])["sha256"] = "wrong"
            elif mutation == "bad-operation":
                transaction["operation"] = "release-all"
            else:
                transaction["after_state"] = None
            self.put(render_state(envelope), STATE)
            before = self.fs.data(STATE)
            with self.subTest(mutation=mutation), self.assertRaises(ConfigError):
                self.config.recover(CONFIG, STATE)
            self.assertEqual(self.fs.data(STATE), before)
            self.assertFalse(self.folder.has(CONFIG))

    def test_recovery_preserves_released_builtin_behavior(self) -> None:
        """Recovering a restore keeps released builtin customizations."""
        self.legacy()
        self.remove_builtin_disabled()
        self.config.release_absent_builtins(CONFIG, STATE)
        self.put(set_field(self.text(), ("agents", "plan"), '{"disabled":"custom"}'))
        self.interrupt(lambda: self.config.restore(CONFIG, STATE), "after-config")
        self.config.recover(CONFIG, STATE)
        self.assertFalse(self.folder.has(STATE))
        restored = self.text()
        self.assertEqual(
            semantic(raw_field(restored, ("agents", "plan")) or ""),
            {"disabled": "custom"},
        )
        self.assertIsNone(raw_field(restored, ("agents", "build", "disabled")))

    def test_recovery_can_restart_after_its_own_interruption(self) -> None:
        """A recovery stopped after its configuration write can run again."""
        self.interrupt(self.apply, "after-journal")
        self.interrupt(lambda: self.config.recover(CONFIG, STATE), "after-journal")
        self.assertIn("pending_transaction", loads(self.text(STATE)))
        self.config.recover(CONFIG, STATE)
        self.assertEqual(self.check(), "preflight passed")

    def test_failed_rollback_keeps_a_recoverable_journal(self) -> None:
        """When both the operation and its rollback fail, the journal remains."""
        self.apply()
        before = self.text()
        self.fs.before(
            "create_exclusive",
            STATE_TMP,
            after_first(OSError("both operation and rollback fail")),
        )
        self.fs.before(
            "create_exclusive", CONFIG_TMP, OSError("both operation and rollback fail")
        )
        with self.assertRaises(OSError):
            self.apply(["drawio"])
        self.fs.hooks.clear()
        self.assertEqual(self.text(), before)
        self.assertIn("pending_transaction", loads(self.text(STATE)))
        self.config.recover(CONFIG, STATE)
        self.assertEqual(self.check(), "preflight passed")

    def test_recovery_final_write_failure_retains_restart_evidence(self) -> None:
        """A failed final write of recovery keeps the journal for a restart."""
        self.interrupt(self.apply, "after-config")
        before = self.snapshot()
        self.fs.before("create_exclusive", STATE_TMP, OSError("final write fails"))
        with self.assertRaises(OSError):
            self.config.recover(CONFIG, STATE)
        self.fs.hooks.clear()
        self.assertEqual(self.snapshot(), before)
        self.config.recover(CONFIG, STATE)
        self.check()

    def test_migration_adopts_only_unrelated_drift(self) -> None:
        """A legacy state adopts unrelated drift and restores around it.

        Scenario: workflow-configuration/migrate-legacy-state/component/positive
        """
        legacy = self.legacy()
        drift = set_field(self.text(), ("other",), "2") + "\n// retained\n"
        self.put(drift)
        self.assertEqual(self.check(), "preflight passed")
        self.assertEqual(loads(self.text(STATE)), legacy)
        self.apply()
        self.assertEqual(self.text(), drift)
        self.assertEqual(loads(self.text(STATE))["legacy_evidence"], legacy)
        self.config.restore(CONFIG, STATE)
        self.assertEqual(semantic(self.text()), {"default_agent": "user", "other": 2})
        self.assertIn("// retained", self.text())

    def test_legacy_owned_drift_and_corruption_preserve_evidence(self) -> None:
        """Legacy owned drift or a corrupt digest refuses without changes.

        Scenario: workflow-configuration/migrate-legacy-state/component/negative
        """
        self.legacy_with_builtins()
        self.put(set_field(self.text(), ("agents", "plan", "disabled"), "false"))
        before = self.snapshot()
        with self.assertRaises(ConfigError):
            self.apply()
        self.assertEqual(self.snapshot(), before)
        legacy = self.legacy()
        legacy["installed_sha256"] = "wrong"
        self.put(dumps(legacy), STATE)
        with self.assertRaises(ConfigError):
            self.config.restore(CONFIG, STATE)

    def test_drawio_removal_retains_new_sibling_and_comments(self) -> None:
        """Restore removes the owned drawio server only."""
        self.apply(["drawio"])
        current = set_field(
            self.text(),
            ("mcp", "servers", "other"),
            '{"type":"local","command":["other"]}',
        )
        self.put(current + "\n// keep\n")
        self.config.restore(CONFIG, STATE)
        self.assertEqual(
            semantic(self.text()),
            {"mcp": {"servers": {"other": {"type": "local", "command": ["other"]}}}},
        )
        self.assertIn("// keep", self.text())

    def test_preflight_no_writes_even_when_parent_absent(self) -> None:
        """The apply preflight writes nothing, even below a missing folder.

        Scenario: workflow-configuration/preflight-apply/component/positive
        """
        missing = ROOT / "missing"
        self.assertEqual(
            self.config.check(
                missing / "config", missing / "state", ["drawio"], drawio_enabled=False
            ),
            "preflight passed",
        )
        self.assertFalse(self.folder.has(missing))
        self.check()
        self.assertEqual(self.fs.names(), ["/", "/virtual", "/virtual/opencode"])
        self.assertEqual(self.folder.writes(), [])

    def test_failed_state_write_never_changes_config(self) -> None:
        """A failed journal write leaves everything unchanged."""
        self.put("{}")
        self.fs.before("create_exclusive", STATE_TMP, OSError("injected"))
        with self.assertRaises(OSError):
            self.apply()
        self.assertEqual(self.text(), "{}")
        self.assertFalse(self.folder.has(STATE))
        self.assertFalse(self.folder.has(LOCK))

    def test_failed_config_write_rolls_back(self) -> None:
        """A failed configuration write removes the journal again.

        Scenario: workflow-configuration/apply/component/negative
        """
        for exists in (False, True):
            if exists:
                self.put("{}")
            self.fs.before("create_exclusive", CONFIG_TMP, once(OSError("injected")))
            with self.subTest(exists=exists), self.assertRaises(OSError):
                self.apply()
            self.fs.hooks.clear()
            self.assertEqual(self.folder.has(CONFIG), exists)
            if exists:
                self.assertEqual(self.text(), "{}")
            self.assertFalse(self.folder.has(STATE))

    def test_replace_then_write_failure_rolls_back(self) -> None:
        """A failure after the configuration was replaced restores it."""
        self.put("{}")
        self.fs.before(
            "fsync_directory", ROOT, once(OSError("injected after replace"), 2)
        )
        with self.assertRaises(OSError):
            self.apply()
        self.assertEqual(self.text(), "{}")
        self.assertFalse(self.folder.has(STATE))

    def test_failed_extension_preserves_previous_state(self) -> None:
        """A failed drawio extension keeps the previous configuration and state."""
        self.apply()
        before = self.snapshot()
        self.fs.before("create_exclusive", CONFIG_TMP, OSError("injected"))
        with self.assertRaises(OSError):
            self.apply(["drawio"])
        self.assertEqual(self.snapshot(), before)

    def test_restore_failed_write_retains_evidence(self) -> None:
        """A failed restore write keeps configuration and state.

        Scenario: workflow-configuration/restore/component/negative
        """
        self.apply()
        self.put(self.text() + "\n// user drift\n")
        before = self.snapshot()
        self.fs.before("create_exclusive", STATE_TMP, OSError("injected"))
        with self.assertRaises(OSError):
            self.config.restore(CONFIG, STATE)
        self.assertEqual(self.snapshot(), before)

    def test_lock_and_stale_atomic_file_reject_safely(self) -> None:
        """A lock or a leftover temporary refuses check and apply."""
        self.fs.add_dir(LOCK)
        with self.assertRaises(ConfigError):
            self.check()
        with self.assertRaises(ConfigError):
            self.apply()
        self.assertTrue(self.fs.is_dir(LOCK))
        self.folder.remove(LOCK)
        self.put("unowned evidence", STATE_TMP)
        with self.assertRaises(ConfigError):
            self.check()
        with self.assertRaises(ConfigError):
            self.apply()
        self.assertEqual(self.text(STATE_TMP), "unowned evidence")
        self.assertFalse(self.folder.has(CONFIG))

    def test_symlink_and_alias_rejected_without_changes(self) -> None:
        """A linked configuration and an alias of the state are refused.

        Scenario: workflow-configuration/preflight-apply/component/negative
        """
        target = ROOT / "target"
        self.put("{}", target)
        self.fs.add_link(CONFIG, "target")
        for name, action in self.actions().items():
            with self.subTest(action=name), self.assertRaises(ConfigError):
                action()
        self.assertTrue(self.fs.is_symlink(CONFIG))
        self.assertEqual(self.text(target), "{}")
        with self.assertRaises(ConfigError):
            self.config.check(target, target, None, drawio_enabled=False)

    def test_state_corruption_and_missing_config(self) -> None:
        """Corrupt states and a missing configuration are refused.

        Scenario: workflow-configuration/preflight-restore/component/negative
        """
        self.apply()
        original = self.text(STATE)
        for corrupt in (
            "[]",
            "{broken",
            original.replace("coding-planner", "different"),
        ):
            self.put(corrupt, STATE)
            with self.subTest(corrupt=corrupt), self.assertRaises(ConfigError):
                self.check()
        self.put(original, STATE)
        self.folder.remove(CONFIG)
        with self.assertRaises(ConfigError):
            self.apply()

    def test_cli_compatibility_and_no_secrets_in_failure(self) -> None:
        """Every action exits 0 on a fresh folder; failures never show content.

        Scenario: workflow-configuration/preflight-apply/component/negative
        """
        for action in ("check", "apply", "check-restore", "restore"):
            code, console = self.run_cli(action)
            self.assertEqual(code, 0, console.stderr)
        self.put('{"sensitive-secret":1,"sensitive-secret":2}')
        code, console = self.run_cli("check")
        self.assertEqual(code, 1)
        self.assertEqual(
            console.stderr,
            ["workflow-config: ConfigError: configuration operation failed safely\n"],
        )
        self.assertNotIn("sensitive-secret", "".join(console.stdout + console.stderr))


def dumps_sorted(value: object) -> str:
    """Encode with sorted keys, as the state seal does."""
    import json  # noqa: PLC0415 - only this helper needs sorted encoding

    return json.dumps(value, sort_keys=True)


def once(error: BaseException, nth: int = 1) -> Callable[[], None]:
    """Return a hook that raises error on its nth call only."""
    return once_call(lambda: raise_now(error), nth)


def once_call(action: Callable[[], None], nth: int = 1) -> Callable[[], None]:
    """Return a hook that runs action on its nth call only."""
    count = 0

    def hook() -> None:
        nonlocal count
        count += 1
        if count == nth:
            action()

    return hook


def after_first(error: BaseException) -> Callable[[], None]:
    """Return a hook that raises error on every call after the first."""
    count = 0

    def hook() -> None:
        nonlocal count
        count += 1
        if count > 1:
            raise error

    return hook


def raise_now(error: BaseException) -> None:
    """Raise error."""
    raise error


if __name__ == "__main__":
    unittest.main()
