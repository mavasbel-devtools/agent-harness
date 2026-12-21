# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The six use-case bodies over an in-memory folder."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.fakes.workflow_agents_fixtures import (
    CONFIG,
    LOCK,
    OWNER,
    ROOT,
    STATE,
    Case,
    Folder,
    amend,
    dumps,
    image_text,
    keyword_only,
    legacy,
    loads,
    owned,
    owned_with_builtins,
    pending,
    raise_on,
    transaction,
)
from tools.workflow_agents import operations as config
from tools.workflow_agents.errors import ConfigError, PendingTransaction, RecoveryError
from tools.workflow_agents.fields import (
    RELEASABLE_PATHS,
    managed_document,
    semantic,
    set_field,
)
from tools.workflow_agents.state import digest, record, render_state

if TYPE_CHECKING:
    from collections.abc import Callable

CONFIG_TMP = ROOT / ".opencode.jsonc.harness-tmp"
STATE_TMP = ROOT / ".state.json.harness-tmp"
MISSING = "^configuration file is missing after installation$"


class Stop(BaseException):
    """An abrupt stop that bypasses ordinary rollback."""


def released_document(original: str = "{}") -> str:
    """Return the managed document of original without the builtin fields."""
    current = managed_document(original)
    for path in RELEASABLE_PATHS:
        current = set_field(current, path, None)
    return current


class LifecycleTests(Case):
    """Apply, check, restore and their preflights."""

    def setUp(self) -> None:
        """Create an empty configuration folder."""
        self.folder = Folder()
        self.fs = self.folder.fs
        self.probe = self.folder.probe

    def test_full_lifecycle_with_unrelated_drift_and_absent_original(self) -> None:
        """Every action succeeds in order; unrelated drift survives restore."""
        fs, probe = self.fs, self.probe
        self.assertEqual(config.check(fs, CONFIG, STATE), "preflight passed")
        self.assertEqual(config.check_restore(fs, CONFIG, STATE), "nothing to restore")
        self.assertEqual(config.restore(fs, probe, CONFIG, STATE), "nothing to restore")
        self.assertEqual(config.apply(fs, probe, CONFIG, STATE), "applied")
        self.assertEqual(self.folder.text(CONFIG), managed_document("{}\n"))
        self.assertEqual((fs.nodes[CONFIG].perm, fs.nodes[STATE].perm), (0o600, 0o600))
        self.assertEqual(config.apply(fs, probe, CONFIG, STATE), "already applied")
        self.assertEqual(
            config.check_restore(fs, CONFIG, STATE), "restore preflight passed"
        )
        self.assertEqual(config.restore(fs, probe, CONFIG, STATE), "restored")
        self.assertFalse(self.folder.has(CONFIG))
        self.assertFalse(self.folder.has(STATE))
        self.folder.put(CONFIG, '// original\n{"default_agent":"user"}', 0o640)
        config.apply(fs, probe, CONFIG, STATE)
        self.assertEqual(fs.nodes[CONFIG].perm, 0o640)
        self.folder.put(CONFIG, self.folder.text(CONFIG) + "\n// unrelated", 0o640)
        self.assertEqual(config.apply(fs, probe, CONFIG, STATE, ["drawio"]), "applied")
        self.assertEqual(config.apply(fs, probe, CONFIG, STATE), "already applied")
        config.check(fs, CONFIG, STATE, ["drawio"])
        config.restore(fs, probe, CONFIG, STATE)
        self.assertEqual(semantic(self.folder.text(CONFIG)), {"default_agent": "user"})
        self.assertIn("// unrelated", self.folder.text(CONFIG))
        self.assertFalse(self.folder.has(LOCK))

    def test_apply_records_restoration_source_and_follows_exact_document(self) -> None:
        """The exact source follows the installed digest across later applies."""
        self.folder.put(CONFIG, "{}")
        config.apply(self.fs, self.probe, CONFIG, STATE)
        source = record(loads(self.folder.text(STATE))["restoration_source"])
        installed = self.folder.text(CONFIG)
        self.assertEqual(
            source,
            {
                "original": "{}",
                "original_exists": True,
                "installed_sha256": digest(installed),
            },
        )
        config.apply(self.fs, self.probe, CONFIG, STATE, ["d"], drawio_enabled=True)
        extended = self.folder.text(CONFIG)
        self.assertEqual(
            record(semantic(extended))["mcp"],
            {
                "servers": {
                    "drawio": {"type": "local", "command": ["d"], "disabled": False}
                }
            },
        )
        state = loads(self.folder.text(STATE))
        self.assertEqual(
            state["restoration_source"],
            amend(source, installed_sha256=digest(extended)),
        )
        config.restore(self.fs, self.probe, CONFIG, STATE)
        self.assertEqual(self.folder.text(CONFIG), "{}")

    def test_drifted_document_keeps_its_source_digest(self) -> None:
        """After unrelated drift the source digest is not moved by an apply."""
        orders = set()
        for suffix in (" ", "// 0", "// 69", "// 164", "// 171"):
            folder = Folder()
            folder.put(CONFIG, "{}")
            config.apply(folder.fs, folder.probe, CONFIG, STATE)
            before = record(loads(folder.text(STATE))["restoration_source"])
            drifted = folder.text(CONFIG) + suffix
            orders.add(digest(drifted) < str(before["installed_sha256"]))
            folder.put(CONFIG, drifted)
            config.apply(folder.fs, folder.probe, CONFIG, STATE, ["d"])
            self.assertEqual(loads(folder.text(STATE))["restoration_source"], before)
        self.assertEqual(orders, {True, False})

    def test_preflights_refuse_an_existing_lock(self) -> None:
        """Both preflights refuse while a lock exists, without writing."""
        self.fs.add_dir(LOCK)
        lock = "^configuration lock exists; inspect its owner before explicit recovery$"
        with self.assertRaisesRegex(RecoveryError, lock):
            config.check(self.fs, CONFIG, STATE)
        with self.assertRaisesRegex(RecoveryError, lock):
            config.check_restore(self.fs, CONFIG, STATE)
        self.assertEqual(self.folder.writes(), [])

    def test_options_are_keyword_only(self) -> None:
        """drawio_enabled can only be passed by name."""
        for function in (config.check, config.apply, config._apply_locked):  # noqa: SLF001
            with self.subTest(function=function.__name__):
                self.assertEqual(keyword_only(function), ["drawio_enabled"])

    def test_missing_config_rejected_without_state_changes(self) -> None:
        """A state without configuration is refused by every action.

        Scenario: workflow-configuration/preflight-restore/unit/negative
        """
        self.folder.put(STATE, dumps(legacy()))
        actions: dict[str, Callable[[], str]] = {
            "check": lambda: config.check(self.fs, CONFIG, STATE),
            "check_restore": lambda: config.check_restore(self.fs, CONFIG, STATE),
            "apply": lambda: config.apply(self.fs, self.probe, CONFIG, STATE),
            "restore": lambda: config.restore(self.fs, self.probe, CONFIG, STATE),
            "recover": lambda: config.recover(self.fs, self.probe, CONFIG, STATE),
        }
        for name, action in actions.items():
            with (
                self.subTest(action=name),
                self.assertRaisesRegex(ConfigError, MISSING),
            ):
                action()
        self.assertEqual(loads(self.folder.text(STATE)), legacy())
        self.assertFalse(self.folder.has(LOCK))
        self.folder.remove(STATE)
        release = "^release requires an existing configuration and ownership state$"
        with self.assertRaisesRegex(ConfigError, release):
            config.release_absent_builtins(self.fs, self.probe, CONFIG, STATE)
        self.folder.put(CONFIG, "{}")
        with self.assertRaisesRegex(ConfigError, release):
            config.release_absent_builtins(self.fs, self.probe, CONFIG, STATE)
        self.assertFalse(self.folder.has(LOCK))

    def test_restore_state_removed_before_lock_acquisition(self) -> None:
        """A state removed while the lock is taken means nothing to restore.

        Scenario: workflow-configuration/restore/unit/negative
        """
        current, state = owned()
        self.folder.put(CONFIG, current)
        self.folder.put(STATE, render_state(state))

        def remove_state() -> None:
            self.folder.remove(STATE)

        self.fs.before("create_exclusive", OWNER, remove_state)
        self.assertEqual(
            config.restore(self.fs, self.probe, CONFIG, STATE), "nothing to restore"
        )
        self.assertEqual(self.folder.text(CONFIG), current)
        self.assertFalse(self.folder.has(STATE))
        self.assertFalse(self.folder.has(LOCK))

    def test_restore_rejects_drift_and_keeps_lockless_preflight(self) -> None:
        """Owned drift refuses restore and its preflight; a lock blocks restore."""
        current, state = owned()
        self.folder.put(CONFIG, set_field(current, ("default_agent",), '"x"'))
        self.folder.put(STATE, render_state(state))
        restore_actions: tuple[Callable[[], str], ...] = (
            lambda: config.restore(self.fs, self.probe, CONFIG, STATE),
            lambda: config.check_restore(self.fs, CONFIG, STATE),
        )
        for action in restore_actions:
            with self.assertRaisesRegex(
                ConfigError,
                "^harness-owned configuration field changed: default_agent$",
            ):
                action()
        self.folder.put(CONFIG, current, 0o640)
        self.fs.add_dir(LOCK)
        with self.assertRaisesRegex(ConfigError, "^configuration lock exists"):
            config.restore(self.fs, self.probe, CONFIG, STATE)
        self.folder.remove(LOCK)
        self.assertEqual(config.restore(self.fs, self.probe, CONFIG, STATE), "restored")
        self.assertEqual(
            (self.folder.text(CONFIG), self.fs.nodes[CONFIG].perm),
            ("{\n  \n}", 0o640),
        )


class ReleaseTests(Case):
    """Releasing the two builtin disabled fields changes only the state."""

    def setUp(self) -> None:
        """Create a folder with a legacy state and released builtins."""
        self.folder = Folder()
        self.fs = self.folder.fs
        self.probe = self.folder.probe
        self.current = released_document()
        self.folder.put(CONFIG, self.current)
        self.folder.put(STATE, dumps(legacy()))

    def test_release_and_repeat_retains_later_customizations(self) -> None:
        """Release is state-only and idempotent; later customizations survive.

        Scenario: workflow-configuration/release-absent-builtins/unit/positive
        """
        previous = self.folder.text(STATE)
        self.assertEqual(
            config.release_absent_builtins(self.fs, self.probe, CONFIG, STATE),
            "builtin disabled fields released; configuration unchanged",
        )
        self.assertEqual(self.folder.text(CONFIG), self.current)
        state = loads(self.folder.text(STATE))
        self.assertEqual(state["pre_release_state"], previous)
        self.assertEqual(
            state["released_paths"], [list(path) for path in RELEASABLE_PATHS]
        )
        self.assertEqual(self.folder.text(STATE), render_state(state))
        self.assertEqual(self.fs.nodes[STATE].perm, 0o600)
        self.assertEqual(
            config.release_absent_builtins(self.fs, self.probe, CONFIG, STATE),
            "builtin disabled fields already released",
        )
        config.apply(self.fs, self.probe, CONFIG, STATE, ["drawio"])
        self.folder.put(
            CONFIG, set_field(self.folder.text(CONFIG), ("agents", "plan"), '"custom"')
        )
        config.apply(self.fs, self.probe, CONFIG, STATE)
        config.restore(self.fs, self.probe, CONFIG, STATE)
        agents = record(record(semantic(self.folder.text(CONFIG)))["agents"])
        self.assertEqual(agents["plan"], "custom")
        self.assertFalse(self.folder.has(LOCK))

    def test_release_write_failure_rolls_back_before_or_after_replace(self) -> None:
        """A failed release write leaves the original state bytes.

        Scenario: workflow-configuration/release-absent-builtins/unit/negative
        """
        # The compact legacy state sorts after the rendered state and the tabbed
        # one before it, so a rollback condition that compared the texts by
        # order instead of `!=` fails for one of them.
        compact = self.folder.text(STATE)
        for prefix in ("", "\t"):
            with self.subTest(prefix=prefix):
                self.folder.put(STATE, prefix + compact)
                self.fs.calls.clear()
                self.assert_failed_release_rolls_back()

    def assert_failed_release_rolls_back(self) -> None:
        """Fail the release write before, then after the replace."""
        original = self.folder.text(STATE)
        self.fs.before("replace", STATE_TMP, raise_on(OSError("before"), 1))
        with self.assertRaisesRegex(OSError, "^before$"):
            config.release_absent_builtins(self.fs, self.probe, CONFIG, STATE)
        self.assertEqual(self.folder.text(STATE), original)
        self.assertEqual(self.fs.methods().count("create_exclusive"), 2)
        del self.fs.hooks["replace", STATE_TMP]
        self.fs.calls.clear()
        self.fs.before("fsync_directory", ROOT, raise_on(OSError("after"), 1))
        with self.assertRaisesRegex(OSError, "^after$"):
            config.release_absent_builtins(self.fs, self.probe, CONFIG, STATE)
        self.assertEqual(self.folder.text(STATE), original)
        self.assertEqual(self.fs.methods().count("create_exclusive"), 3)
        self.assertFalse(self.folder.has(LOCK))
        del self.fs.hooks["fsync_directory", ROOT]

    def test_release_rejects_present_builtin(self) -> None:
        """A present builtin disabled field refuses release."""
        self.folder.put(CONFIG, owned_with_builtins()[0])
        with self.assertRaisesRegex(
            ConfigError, "^both builtin disabled fields must be absent before release$"
        ):
            config.release_absent_builtins(self.fs, self.probe, CONFIG, STATE)
        self.assertFalse(self.folder.has(LOCK))


class CommitTests(Case):
    """Apply's journaled commit under failures and abrupt stops."""

    def test_commit_ordinary_error_rolls_back_and_abrupt_stop_keeps_journal(
        self,
    ) -> None:
        """An error after the configuration write rolls back; a stop keeps the journal.

        Scenario: workflow-configuration/apply/unit/negative
        """
        for exception in (OSError("ordinary"), Stop()):
            with self.subTest(exception=type(exception).__name__):
                folder = Folder()
                fs = folder.fs
                folder.put(CONFIG, "{}")
                replaced = False

                def fail_after_config(
                    exception: BaseException = exception, folder: Folder = folder
                ) -> None:
                    nonlocal replaced
                    if (
                        folder.has(CONFIG)
                        and folder.text(CONFIG) != "{}"
                        and not replaced
                    ):
                        replaced = True
                        raise exception

                fs.before("fsync_directory", ROOT, fail_after_config)
                with self.assertRaises(type(exception)):
                    config.apply(fs, folder.probe, CONFIG, STATE)
                self.assertFalse(folder.has(LOCK))
                if isinstance(exception, OSError):
                    self.assertEqual(folder.text(CONFIG), "{}")
                    self.assertFalse(folder.has(STATE))
                else:
                    self.assertIn("pending_transaction", loads(folder.text(STATE)))
                    self.assertIn(
                        "recovered pending apply",
                        config.recover(fs, folder.probe, CONFIG, STATE),
                    )
                    config.check(fs, CONFIG, STATE)


class RecoverTests(Case):
    """Recovery completes a recorded transaction and refuses anything else."""

    def test_recover_before_after_and_clean_states(self) -> None:
        """Both images complete to the after image; a clean state is a no-op.

        Scenario: workflow-configuration/recover-transaction/unit/positive
        """
        for operation in ("apply", "restore"):
            for image in ("before_config", "after_config"):
                with self.subTest(operation=operation, image=image):
                    folder = Folder()
                    envelope = transaction(operation)
                    body = pending(envelope)
                    folder.put(CONFIG, str(image_text(body, image)))
                    folder.put(STATE, render_state(envelope))
                    self.assertEqual(
                        config.recover(folder.fs, folder.probe, CONFIG, STATE),
                        "recovered pending " + operation + " transaction",
                    )
                    self.assertEqual(
                        folder.text(CONFIG), image_text(body, "after_config")
                    )
                    if operation == "apply":
                        self.assertEqual(folder.text(STATE), body["after_state"])
                    else:
                        self.assertFalse(folder.has(STATE))
                    self.assertEqual(
                        config.recover(folder.fs, folder.probe, CONFIG, STATE),
                        "no pending configuration transaction",
                    )
                    self.assertFalse(folder.has(LOCK))
        folder = Folder()
        folder.remove(ROOT)
        self.assertEqual(
            config.recover(folder.fs, folder.probe, CONFIG, STATE),
            "no pending configuration transaction",
        )
        self.assertEqual(folder.probe.calls, [])
        folder = Folder()
        self.assertEqual(
            config.recover(folder.fs, folder.probe, CONFIG, STATE),
            "no pending configuration transaction",
        )
        self.assertEqual(folder.probe.calls, [("own_pid",)])

    def test_recover_validates_a_settled_state(self) -> None:
        """A state without a journal must still match the configuration."""
        folder = Folder()
        current, state = owned()
        folder.put(CONFIG, set_field(current, ("default_agent",), '"x"'))
        folder.put(STATE, render_state(state))
        with self.assertRaisesRegex(
            ConfigError, "^harness-owned configuration field changed"
        ):
            config.recover(folder.fs, folder.probe, CONFIG, STATE)
        folder.put(CONFIG, current)
        self.assertEqual(
            config.recover(folder.fs, folder.probe, CONFIG, STATE),
            "no pending configuration transaction",
        )

    def test_recovery_rejects_lock_changes_and_config_or_state_drift(self) -> None:
        """Drifted configuration or a state changed under the lock refuses.

        Scenario: workflow-configuration/recover-transaction/unit/negative
        """
        folder = Folder()
        envelope = transaction()
        folder.put(STATE, render_state(envelope))
        folder.put(CONFIG, "{}\n// drift")
        with self.assertRaisesRegex(
            RecoveryError,
            "^configuration differs from transaction evidence; recovery refused$",
        ):
            config.recover(folder.fs, folder.probe, CONFIG, STATE)
        folder.put(CONFIG, "{}")

        def mutate_state() -> None:
            folder.put(STATE, "{}")

        folder.fs.before("create_exclusive", OWNER, mutate_state)
        with self.assertRaisesRegex(
            RecoveryError,
            "^configuration state changed during recovery; recovery refused$",
        ):
            config.recover(folder.fs, folder.probe, CONFIG, STATE)
        self.assertFalse(folder.has(LOCK))
        del folder.fs.hooks["create_exclusive", OWNER]
        folder.put(STATE, render_state(envelope))

        def drift_config() -> None:
            folder.put(CONFIG, "{} ")

        folder.fs.before("create_exclusive", OWNER, drift_config)
        with self.assertRaisesRegex(RecoveryError, "^configuration differs"):
            config.recover(folder.fs, folder.probe, CONFIG, STATE)
        self.assertEqual(folder.text(CONFIG), "{} ")
        del folder.fs.hooks["create_exclusive", OWNER]

        def remove_state() -> None:
            folder.remove(STATE)

        folder.put(CONFIG, "{}")
        folder.fs.before("create_exclusive", OWNER, remove_state)
        with self.assertRaisesRegex(
            RecoveryError, "^configuration state changed during recovery"
        ):
            config.recover(folder.fs, folder.probe, CONFIG, STATE)

    def test_recovery_with_live_owner_is_refused(self) -> None:
        """A lock whose owner still runs blocks recovery and is kept."""
        folder = Folder()
        folder.put(STATE, render_state(transaction()))
        folder.put(CONFIG, "{}")
        folder.fs.add_dir(LOCK)
        folder.put(OWNER, '{"pid": 9}')
        folder.probe.alive[9] = True
        with self.assertRaisesRegex(RecoveryError, "still running"):
            config.recover(folder.fs, folder.probe, CONFIG, STATE)
        self.assertTrue(folder.has(OWNER))
        folder.probe.alive[9] = False
        self.assertEqual(
            config.recover(folder.fs, folder.probe, CONFIG, STATE),
            "recovered pending apply transaction",
        )
        self.assertFalse(folder.has(LOCK))

    def test_pending_journal_blocks_every_other_action(self) -> None:
        """Apply, restore, release and both preflights refuse a pending journal."""
        folder = Folder()
        folder.put(STATE, render_state(transaction()))
        folder.put(CONFIG, "{}")
        pending_actions: tuple[Callable[[], str], ...] = (
            lambda: config.check(folder.fs, CONFIG, STATE),
            lambda: config.check_restore(folder.fs, CONFIG, STATE),
            lambda: config.apply(folder.fs, folder.probe, CONFIG, STATE),
            lambda: config.restore(folder.fs, folder.probe, CONFIG, STATE),
            lambda: config.release_absent_builtins(
                folder.fs, folder.probe, CONFIG, STATE
            ),
        )
        for action in pending_actions:
            with self.assertRaises(PendingTransaction):
                action()
        self.assertEqual(folder.writes(), [])
