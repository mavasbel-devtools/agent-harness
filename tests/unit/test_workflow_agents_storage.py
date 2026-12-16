# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Durable reads and writes, path checks and the journaled commit."""

from __future__ import annotations

from tests.fakes.workflow_agents_fixtures import (
    CONFIG,
    LOCK,
    ROOT,
    STATE,
    Case,
    Folder,
    amend,
    image_text,
    keyword_only,
    loads,
    owned,
    pending,
    raise_on,
    transaction,
)
from tools.workflow_agents import storage
from tools.workflow_agents.errors import ConfigError, PendingTransaction, RecoveryError
from tools.workflow_agents.state import config_image, render_state

CONFIG_TMP = ROOT / ".opencode.jsonc.harness-tmp"
STATE_TMP = ROOT / ".state.json.harness-tmp"


class ReadWriteTests(Case):
    """Reads keep exact text; writes go through an exclusive temporary."""

    def setUp(self) -> None:
        """Create an empty configuration folder."""
        self.folder = Folder()
        self.fs = self.folder.fs

    def test_read_write_atomic_and_directory_durability(self) -> None:
        """Exact reads, atomic writes with mode, durable removal, bad states."""
        self.folder.put(CONFIG, "// bytes\r\n{}")
        self.assertEqual(storage.read_document(self.fs, CONFIG), "// bytes\r\n{}")
        self.folder.put(STATE, '{"version":1}\r\n')
        self.assertEqual(storage.read_state(self.fs, STATE), {"version": 1})
        self.assertEqual(self.fs.encodings, [("utf-8", ""), (None, None)])
        self.fs.calls.clear()
        storage.atomic_write(self.fs, CONFIG, '{"new":"é"}', 0o640)
        self.assertEqual(self.fs.data(CONFIG), '{"new":"é"}'.encode())
        self.assertEqual(self.fs.nodes[CONFIG].perm, 0o640)
        self.assertEqual(
            self.fs.calls,
            [
                ("create_exclusive", CONFIG_TMP, 0o640, True),
                ("replace", CONFIG_TMP, CONFIG),
                ("fsync_directory", ROOT),
            ],
        )
        self.fs.calls.clear()
        storage.unlink_durable(self.fs, CONFIG)
        self.assertEqual(self.fs.calls, [("unlink", CONFIG), ("fsync_directory", ROOT)])
        self.assertFalse(self.folder.has(CONFIG))
        for raw, message in (
            (None, "^cannot read configuration state: "),
            ("{broken", "^cannot read configuration state: Expecting"),
            ("null", "^configuration state is invalid: null is not absent ownership$"),
        ):
            if raw is not None:
                self.folder.put(CONFIG, raw)
            with self.subTest(raw=raw), self.assertRaisesRegex(ConfigError, message):
                storage.read_state(self.fs, CONFIG)

    def test_atomic_errors_preserve_existing_and_remove_only_owned_temp(self) -> None:
        """A foreign temporary is kept; an own temporary is removed on failure."""
        self.folder.put(CONFIG, "old")
        self.folder.put(CONFIG_TMP, "unowned")
        with self.assertRaisesRegex(
            ConfigError,
            "^temporary file exists: /virtual/opencode/.opencode.jsonc.harness-tmp$",
        ):
            storage.atomic_write(self.fs, CONFIG, "new", 0o600)
        self.assertEqual(self.folder.text(CONFIG_TMP), "unowned")
        self.folder.remove(CONFIG_TMP)
        self.fs.before("replace", CONFIG_TMP, OSError("injected"))
        with self.assertRaisesRegex(OSError, "^injected$"):
            storage.atomic_write(self.fs, CONFIG, "new", 0o600)
        self.assertFalse(self.folder.has(CONFIG_TMP))
        self.assertEqual(self.folder.text(CONFIG), "old")
        del self.fs.hooks["replace", CONFIG_TMP]
        self.fs.calls.clear()
        self.fs.before("fsync_directory", ROOT, OSError("after replace"))
        with self.assertRaisesRegex(OSError, "^after replace$"):
            storage.atomic_write(self.fs, CONFIG, "new", 0o600)
        self.assertEqual(self.folder.text(CONFIG), "new")
        self.assertFalse(self.folder.has(CONFIG_TMP))
        self.assertNotIn("unlink", self.fs.methods())

    def test_unwritable_folder_raises_without_cleanup(self) -> None:
        """A create failure other than an existing temporary propagates."""
        self.fs.nodes[ROOT].perm = 0o555
        with self.assertRaises(PermissionError):
            storage.atomic_write(self.fs, CONFIG, "new", 0o600)
        self.assertEqual(self.fs.methods(), ["create_exclusive"])

    def test_image_writes_equal_changed_and_absent(self) -> None:
        """An equal image writes nothing; None removes; other text replaces."""
        for name in ("config", "state"):
            with self.subTest(name=name):
                for text in (None, "first", "first", "second"):
                    if name == "config":
                        storage.write_config_image(
                            self.fs, CONFIG, config_image(text, 0o640)
                        )
                    else:
                        storage.write_state_image(self.fs, CONFIG, text)
                self.assertEqual(self.folder.text(CONFIG), "second")
                self.assertEqual(
                    self.fs.nodes[CONFIG].perm, 0o640 if name == "config" else 0o600
                )
                self.assertEqual(self.fs.methods().count("create_exclusive"), 2)
                if name == "config":
                    storage.write_config_image(
                        self.fs, CONFIG, config_image(None, 0o600)
                    )
                else:
                    storage.write_state_image(self.fs, CONFIG, None)
                self.assertFalse(self.folder.has(CONFIG))
                self.fs.calls.clear()

    def test_transaction_matches_either_image(self) -> None:
        """The configuration must equal the before or the after image exactly."""
        body = pending(transaction())
        with self.assertRaisesRegex(
            RecoveryError,
            "^configuration differs from transaction evidence; recovery refused$",
        ):
            storage.transaction_matches(self.fs, CONFIG, body)
        for name in ("before_config", "after_config"):
            self.folder.put(CONFIG, str(image_text(body, name)))
            storage.transaction_matches(self.fs, CONFIG, body)
        self.folder.put(CONFIG, "{}\n")
        with self.assertRaises(RecoveryError):
            storage.transaction_matches(self.fs, CONFIG, body)
        forged = amend(
            body, before_config={"text": "{}\n", "sha256": "wrong", "mode": 0o600}
        )
        with self.assertRaises(RecoveryError):
            storage.transaction_matches(self.fs, CONFIG, forged)
        self.folder.remove(CONFIG)
        storage.transaction_matches(
            self.fs, CONFIG, amend(body, before_config=config_image(None, 0o600))
        )


class CommitTests(Case):
    """Journal first, then configuration, then final state; roll back on errors."""

    def setUp(self) -> None:
        """Create a folder holding '{}' and the apply transaction of it."""
        self.folder = Folder()
        self.fs = self.folder.fs
        self.folder.put(CONFIG, "{}")
        self.installed, state = owned()
        self.rendered = render_state(state)
        self.body: dict[str, object] = {
            "operation": "apply",
            "before_config": config_image("{}", 0o600),
            "after_config": config_image(self.installed, 0o644),
            "before_state": None,
            "after_state": self.rendered,
        }

    def test_commit_writes_journal_config_then_state(self) -> None:
        """The journal is written before both after-images."""
        storage.commit_transaction(self.fs, CONFIG, STATE, self.body)
        self.assertEqual(self.folder.text(CONFIG), self.installed)
        self.assertEqual(self.fs.nodes[CONFIG].perm, 0o644)
        self.assertEqual(self.folder.text(STATE), self.rendered)
        replaced = [call[1] for call in self.fs.calls if call[0] == "create_exclusive"]
        self.assertEqual(replaced, [STATE_TMP, CONFIG_TMP, STATE_TMP])
        self.assertEqual(self.fs.calls[0], ("create_exclusive", STATE_TMP, 0o600, True))
        self.assertNotIn("phase", self.body)

    def test_journal_records_the_pending_transaction(self) -> None:
        """An abrupt stop after the journal leaves the sealed pending transaction."""

        class Stop(BaseException):
            pass

        self.fs.before("create_exclusive", CONFIG_TMP, Stop())
        with self.assertRaises(Stop):
            storage.commit_transaction(self.fs, CONFIG, STATE, self.body)
        journal = loads(self.folder.text(STATE))
        self.assertEqual(journal["version"], 2)
        self.assertEqual(pending(journal), amend(self.body, phase="pending"))
        self.assertEqual(
            self.folder.text(STATE),
            render_state(
                {
                    "version": 2,
                    "pending_transaction": amend(self.body, phase="pending"),
                }
            ),
        )
        self.assertEqual(self.folder.text(CONFIG), "{}")

    def test_ordinary_error_restores_before_images(self) -> None:
        """A failed final write restores the configuration and removes the journal."""
        self.fs.before("create_exclusive", STATE_TMP, raise_on(OSError("final"), 2))
        with self.assertRaisesRegex(OSError, "^final$"):
            storage.commit_transaction(self.fs, CONFIG, STATE, self.body)
        self.assertEqual(self.folder.text(CONFIG), "{}")
        self.assertFalse(self.folder.has(STATE))

    def test_rollback_refuses_unknown_edit(self) -> None:
        """An edit made during the commit is never overwritten by the rollback."""

        def edit_then_fail() -> None:
            self.folder.put(CONFIG, "{} // user")
            message = "injected"
            raise OSError(message)

        self.fs.before("replace", CONFIG_TMP, edit_then_fail)
        with self.assertRaisesRegex(RecoveryError, "^configuration differs"):
            storage.commit_transaction(self.fs, CONFIG, STATE, self.body)
        self.assertEqual(self.folder.text(CONFIG), "{} // user")
        self.assertIn("pending_transaction", loads(self.folder.text(STATE)))


class SignatureTests(Case):
    """Boolean options can only be passed by name."""

    def test_path_options_are_keyword_only(self) -> None:
        """Preflight and recovery are keyword-only."""
        self.assertEqual(
            keyword_only(storage.validate_paths), ["preflight", "recovery"]
        )


class PathValidationTests(Case):
    """Aliases, links, unfinished writes, journals and locks are refused."""

    def test_path_validation(self) -> None:
        """Each unsafe condition raises its own error.

        Scenario: workflow-configuration/preflight-apply/unit/negative
        """
        folder = Folder()
        fs = folder.fs
        with self.assertRaisesRegex(
            ConfigError, "^configuration and state paths must differ$"
        ):
            storage.validate_paths(fs, CONFIG, CONFIG)
        fs.add_link(ROOT / "alias", "opencode.jsonc")
        with self.assertRaisesRegex(
            ConfigError, "^configuration and state paths must differ$"
        ):
            storage.validate_paths(fs, ROOT / "alias", CONFIG)
        folder.remove(ROOT / "alias")
        for path in (CONFIG, STATE):
            fs.add_link(path, "elsewhere")
            with self.assertRaisesRegex(
                ConfigError, "^configuration and state must not be symbolic links$"
            ):
                storage.validate_paths(fs, CONFIG, STATE)
            folder.remove(path)
        for temporary in (CONFIG_TMP, STATE_TMP):
            folder.put(temporary, "old evidence")
            with self.assertRaisesRegex(
                RecoveryError,
                "^unfinished atomic file needs manual verification; recovery refused$",
            ):
                storage.validate_paths(fs, CONFIG, STATE)
            folder.remove(temporary)
        folder.put(STATE, "[]")
        storage.validate_paths(fs, CONFIG, STATE)
        folder.put(STATE, "{broken")
        with self.assertRaisesRegex(ConfigError, "^cannot read configuration state"):
            storage.validate_paths(fs, CONFIG, STATE)
        storage.validate_paths(fs, CONFIG, STATE, recovery=True)
        folder.put(STATE, render_state(transaction()))
        with self.assertRaisesRegex(
            PendingTransaction,
            "^pending configuration transaction; "
            "run recover after the lock owner exits$",
        ):
            storage.validate_paths(fs, CONFIG, STATE)
        folder.put(STATE, render_state(amend(transaction(), version=3)))
        with self.assertRaisesRegex(
            ConfigError, "^configuration transaction state is invalid$"
        ):
            storage.validate_paths(fs, CONFIG, STATE)
        storage.validate_paths(fs, CONFIG, STATE, recovery=True)
        folder.remove(STATE)
        fs.add_dir(LOCK)
        storage.validate_paths(fs, CONFIG, STATE)
        with self.assertRaisesRegex(
            RecoveryError,
            "^configuration lock exists; inspect its owner before explicit recovery$",
        ):
            storage.validate_paths(fs, CONFIG, STATE, preflight=True)
        missing = ROOT / "missing"
        storage.validate_paths(
            fs, missing / "config", missing / "state", preflight=True
        )
