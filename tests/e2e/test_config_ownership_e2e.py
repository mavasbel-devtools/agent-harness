"""Real CLI composition-root tests; no helper imports, mocks, or process hooks."""

from __future__ import annotations

import copy
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import cast

HELPER = Path(__file__).resolve().parents[2] / "tools" / "manage_workflow_agents.py"
RELEASED: list[list[str]] = [
    ["agents", "plan", "disabled"],
    ["agents", "build", "disabled"],
]
PRIVATE_MARKER = "private-token-marker"


def loads(data: str | bytes) -> object:
    """Return the parsed JSON value without exposing json's Any type."""
    return cast("object", json.loads(data))


def field(value: object, *keys: str | int) -> object:
    """Index nested JSON objects (str keys) and arrays (int keys)."""
    for key in keys:
        if isinstance(key, int):
            value = cast("list[object]", value)[key]
        else:
            value = cast("dict[str, object]", value)[key]
    return value


def mapping(value: object) -> dict[str, object]:
    """Return the JSON object value as a string-keyed mapping."""
    return cast("dict[str, object]", value)


def child(value: object, *keys: str) -> dict[str, object]:
    """Return the nested JSON object as a mutable mapping."""
    current = mapping(value)
    for key in keys:
        current = mapping(current[key])
    return current


def array(value: object) -> list[object]:
    """Return the JSON array value as a list."""
    return cast("list[object]", value)


def dumped(value: object) -> str:
    """Return the JSON text of the value, free of json's Any parameter type."""
    return json.dumps(value)


def digest(text: str) -> str:
    """Return the SHA-256 hex digest of the text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def signed(value: dict[str, object]) -> dict[str, object]:
    """Return the state object carrying its recomputed state digest."""
    result = copy.deepcopy(value)
    result.pop("state_sha256", None)
    result["state_sha256"] = digest(json.dumps(result, sort_keys=True))
    return result


def image(text: str | None, mode: int = 0o600) -> dict[str, object]:
    """Return the recorded file image of the text and its mode."""
    return {
        "text": text,
        "sha256": digest(text) if text is not None else None,
        "mode": mode,
    }


class ConfigCliTests(unittest.TestCase):
    """Exercise the real workflow-agent CLI over configuration ownership."""

    temporary: tempfile.TemporaryDirectory[str]
    root: Path
    config: Path
    state: Path
    lock: Path
    env: dict[str, str]

    def setUp(self) -> None:
        """Create the disposable configuration, state and lock paths."""
        self.temporary = tempfile.TemporaryDirectory(prefix="config-cli-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.config = self.root / "opencode.jsonc"
        self.state = self.root / "state.json"
        self.lock = self.root / ".agent-harness-workflow-lock"
        self.env = os.environ.copy()
        self.env.update(HOME=str(self.root), PYTHONDONTWRITEBYTECODE="1")

    def invoke(
        self,
        action: str,
        *options: str,
        success: bool = True,
        config: Path | None = None,
        state: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        """Run the real launcher and require its status and quiet output."""
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                str(HELPER),
                action,
                "--config",
                str(config or self.config),
                "--state",
                str(state or self.state),
                *options,
            ],
            env=self.env,
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        self.assertEqual(
            result.returncode, 0 if success else 1, result.stdout + result.stderr
        )
        self.assertNotIn(PRIVATE_MARKER, result.stdout + result.stderr)
        return result

    def snapshot(self) -> tuple[bytes | None, ...]:
        """Return the current configuration and state bytes, None when absent."""
        return tuple(
            path.read_bytes() if path.is_file() else None
            for path in (self.config, self.state)
        )

    def rejected_without_writes(
        self, action: str = "check", *options: str
    ) -> subprocess.CompletedProcess[str]:
        """Require the action to fail without changing the configuration."""
        before = self.snapshot()
        result = self.invoke(action, *options, success=False)
        self.assertEqual(self.snapshot(), before)
        return result

    def install(
        self, original: str = "{}", *options: str
    ) -> tuple[str, dict[str, object]]:
        """Apply the harness over the original text and return both records."""
        self.config.write_text(original)
        self.invoke("apply", *options)
        return self.config.read_text(), mapping(loads(self.state.read_text()))

    def legacy(self, original: str = "{}") -> tuple[str, dict[str, object]]:
        """Write legacy version-1 state for the installed configuration."""
        installed, _ = self.install(original)
        state: dict[str, object] = {
            "version": 1,
            "original": original,
            "original_exists": True,
            "original_sha256": digest(original),
            "installed_sha256": digest(installed),
        }
        self.state.write_text(dumped(state))
        return installed, state

    def owned_with_builtins(self) -> tuple[str, dict[str, object]]:
        """Write a v2 state that still owns both builtin disabled fields."""
        original = '{"default_agent":"user","other":1}'
        current = (
            '{"default_agent":"coding-planner","other":1,'
            '"agents":{"plan":{"disabled":true},"build":{"disabled":true}}}'
        )
        state = signed(
            {
                "version": 2,
                "fields": [
                    {
                        "path": ["default_agent"],
                        "original": '"user"',
                        "installed": '"coding-planner"',
                    },
                    {
                        "path": ["agents", "plan", "disabled"],
                        "original": None,
                        "installed": "true",
                    },
                    {
                        "path": ["agents", "build", "disabled"],
                        "original": None,
                        "installed": "true",
                    },
                ],
                "created_parents": [
                    ["agents"],
                    ["agents", "plan"],
                    ["agents", "build"],
                ],
                "restoration_source": {
                    "original": original,
                    "original_exists": True,
                    "installed_sha256": digest(current),
                },
            }
        )
        self.config.write_text(current)
        self.state.write_text(dumped(state))
        return current, state

    def release_fixture(self) -> tuple[bytes, str]:
        """Install the owned-builtin state, then drop those fields as a user would."""
        current_text, _ = self.owned_with_builtins()
        current = mapping(loads(current_text))
        for name in ("plan", "build"):
            child(current, "agents", name).pop("disabled")
        self.config.write_text(
            dumped(current) + "\n// behavior intentionally retained\n"
        )
        return self.config.read_bytes(), self.state.read_text()

    def journal(self, operation: str = "apply") -> dict[str, object]:
        """Return a pending-transaction journal for the operation."""
        installed, state = self.install('{"default_agent":"user","other":1}')
        original = cast("str", field(state, "restoration_source", "original"))
        raw = self.state.read_text()
        transaction: dict[str, object] = {
            "phase": "pending",
            "operation": operation,
            "before_config": image(original),
            "after_config": image(installed),
            "before_state": None,
            "after_state": raw,
        }
        if operation == "restore":
            transaction.update(
                before_config=image(installed),
                after_config=image(original),
                before_state=raw,
                after_state=None,
            )
        return signed({"version": 2, "pending_transaction": transaction})

    def write_pending(
        self, journal: dict[str, object], phase: str = "before_config"
    ) -> None:
        """Write the journal and its recorded configuration image."""
        text = field(journal, "pending_transaction", phase, "text")
        if text is None:
            if self.config.exists():
                self.config.unlink()
        else:
            self.config.write_text(cast("str", text))
        self.state.write_text(dumped(journal))

    def test_absent_configuration_preflight_apply_repeat_restore(self) -> None:
        """Absent configuration preflight apply repeat restore.

        Scenario: workflow-configuration/preflight-apply/e2e/positive
        Scenario: workflow-configuration/preflight-restore/e2e/positive
        """
        self.assertIn("preflight passed", self.invoke("check").stdout)
        expected_entries: list[Path] = []
        entries: list[Path] = list(self.root.iterdir())
        self.assertEqual(entries, expected_entries)
        self.invoke("check-restore")
        self.invoke("restore")
        self.invoke("apply")
        self.assertEqual(self.state.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o600)
        self.assertIn("already applied", self.invoke("apply").stdout)
        before = self.snapshot()
        self.invoke("check-restore")
        self.assertEqual(self.snapshot(), before)
        self.invoke("restore")
        self.assertFalse(self.config.exists())
        self.assertFalse(self.state.exists())
        self.assertFalse(self.lock.exists())

    def test_exact_bytes_modes_arrays_escapes_and_comments(self) -> None:
        """Exact bytes modes arrays escapes and comments.

        Scenario: workflow-configuration/apply/e2e/positive
        """
        original = (
            b'// heading\r\n{"default_agent":"user","array":[1,2,],"text":"a\\"b\\\\c",'
            b'"agents":{"plan":{"disabled":false},"build":{}}}\r\n'
        )
        self.config.write_bytes(original)
        self.config.chmod(0o640)
        self.invoke("apply")
        self.assertIn('"array":[1,2,]', self.config.read_text())
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o640)
        self.invoke("restore")
        self.assertEqual(self.config.read_bytes(), original)
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o640)

    def test_trailing_object_commas_and_empty_arrays_remain_valid(self) -> None:
        """Trailing object commas and empty arrays survive apply and restore."""
        original = '{"agents":{"plan":{"disabled":false,},},"other":[],}'
        self.install(original)
        self.invoke("check")
        self.invoke("restore")
        self.assertEqual(self.config.read_text(), original)

    def test_unrelated_drift_and_new_parent_comments_survive_restore(self) -> None:
        """Unrelated drift and new parent comments survive restore.

        Scenario: workflow-configuration/restore/e2e/positive
        """
        self.install('{"other":1}')
        current = mapping(loads(self.config.read_text()))
        current.update(
            other=2,
            theme="dark",
            agents={"plan": {"color": "red"}, "build": {}},
        )
        text = dumped(current).replace('"build": {', '"build": {/* user comment */')
        self.config.write_text(text + "\n// eof comment")
        self.invoke("apply")
        self.invoke("restore")
        restored = self.config.read_text()
        self.assertIn('"theme": "dark"', restored)
        self.assertIn('"color": "red"', restored)
        self.assertIn("/* user comment */", restored)
        self.assertIn("// eof comment", restored)
        self.assertNotIn('"disabled"', restored)

    def test_whole_new_parent_cleanup_and_line_comment_retention(self) -> None:
        """A whole generated parent is cleaned up and line comments are retained."""
        self.install("{}", "--drawio-command", '["drawing-program"]')
        self.invoke("restore")
        self.assertNotIn('"mcp"', self.config.read_text())
        original = '{"agents":{"plan":{"color":"red"}}}\n// retain parent\n'
        self.config.write_text(original)
        self.invoke("apply")
        self.invoke("restore")
        self.assertEqual(self.config.read_text(), original)

    def test_provision_disabled_and_explicitly_enabled_drawio(self) -> None:
        """Provision disabled and explicitly enabled drawio.

        Scenario: workflow-configuration/apply/e2e/positive
        """
        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                options = ["--drawio-command", '["drawing-program","--stdio"]']
                if enabled:
                    options.append("--drawio-enabled")
                self.install("{}", *options)
                server = field(
                    loads(self.config.read_text()), "mcp", "servers", "drawio"
                )
                expected_server: dict[str, object] = {
                    "type": "local",
                    "command": ["drawing-program", "--stdio"],
                    "disabled": not enabled,
                }
                self.assertEqual(server, expected_server)
                self.invoke("apply", *options)
                self.invoke("restore")

    def test_existing_drawio_object_is_preserved_unowned(self) -> None:
        """An existing user drawio object is preserved as unowned."""
        object_text = (
            '{/* user */"command":["custom"],"disabled":false,"environment":{"TOKEN":"'
            + PRIVATE_MARKER
            + '"}}'
        )
        original = '{"mcp":{"servers":{"drawio":' + object_text + "}}}"
        self.install(original, "--drawio-command", '["new"]', "--drawio-enabled")
        self.assertIn(object_text, self.config.read_text())
        fields = array(field(loads(self.state.read_text()), "fields"))
        self.assertEqual(len(fields), 1)
        self.invoke("restore")
        self.assertEqual(self.config.read_text(), original)

    def test_drawio_extension_and_sibling_preservation(self) -> None:
        """A provisioned drawio server is removed while siblings are kept."""
        for original in ("{}", '{"mcp":{}}', '{"mcp":{"servers":{}}}'):
            with self.subTest(original=original):
                self.install(original)
                self.invoke("apply", "--drawio-command", '["drawing-program"]')
                current = mapping(loads(self.config.read_text()))
                child(current, "mcp", "servers")["other"] = {
                    "type": "local",
                    "command": ["other"],
                }
                self.config.write_text(dumped(current))
                self.invoke("restore")
                restored = mapping(loads(self.config.read_text()))
                servers = mapping(field(restored, "mcp", "servers"))
                self.assertNotIn("drawio", servers)
                self.assertIn("other", servers)

    def test_parser_rejects_malformed_documents_without_writes(self) -> None:
        """Parser rejects malformed documents without writes.

        Scenario: workflow-configuration/preflight-apply/e2e/negative
        """
        for text in (
            "[]",
            "{} {}",
            "{x:1}",
            '{"a" 1}',
            "invalid",
            "",
            '"unfinished',
            "/* unfinished",
            "/",
            '{"x":}',
            "[1 2]",
            '{"' + PRIVATE_MARKER + '":1,"' + PRIVATE_MARKER + '":2}',
        ):
            with self.subTest(text=text):
                self.config.write_text(text)
                self.rejected_without_writes()
                self.rejected_without_writes("apply")
        self.config.write_text("{}// eof")
        self.invoke("apply")
        self.invoke("restore")

    def test_builtin_agents_are_never_disabled_or_rewritten(self) -> None:
        """Builtin agents stay enabled and are not owned fields."""
        for original in ('{"agents":null}', '{"agents":{"plan":false}}'):
            with self.subTest(original=original):
                installed, state = self.install(original)
                self.assertEqual(
                    field(loads(installed), "agents"),
                    field(loads(original), "agents"),
                )
                self.assertEqual(len(array(field(state, "fields"))), 1)
                self.invoke("check")
                self.invoke("restore")
                self.assertEqual(self.config.read_text(), original)

    def test_invalid_provisioning_and_incompatible_mcp_shapes(self) -> None:
        """Invalid provisioning and incompatible mcp shapes.

        Scenario: workflow-configuration/apply/e2e/negative
        """
        self.config.write_text("{}")
        for command in ("not-json", '"string"', "[]", "[3]", '[""]'):
            with self.subTest(command=command):
                self.rejected_without_writes("check", "--drawio-command", command)
        self.rejected_without_writes("check", "--drawio-enabled")
        self.config.write_text('{"mcp":false}')
        self.rejected_without_writes("check", "--drawio-command", '["drawing-program"]')
        for action in ("release-absent-builtins", "recover"):
            self.rejected_without_writes(
                action, "--drawio-command", '["drawing-program"]'
            )
            self.rejected_without_writes(action, "--drawio-enabled")

    def test_owned_drift_rejects_apply_restore_and_preflights(self) -> None:
        """Owned drift rejects apply restore and preflights.

        Scenario: workflow-configuration/preflight-restore/e2e/negative
        """
        paths: list[tuple[str, ...]] = [("default_agent",)]
        for path in paths:
            with self.subTest(path=path):
                self.install("{}")
                current = mapping(loads(self.config.read_text()))
                parent = current
                for part in path[:-1]:
                    parent = mapping(parent[part])
                parent[path[-1]] = "user-change"
                self.config.write_text(dumped(current))
                for action in ("check", "apply", "check-restore", "restore"):
                    self.rejected_without_writes(action)
                self.state.unlink()

    def test_legacy_migration_unrelated_drift_and_exact_restore(self) -> None:
        """Legacy migration unrelated drift and exact restore.

        Scenario: workflow-configuration/migrate-legacy-state/e2e/positive
        """
        original = '// original\n{"default_agent":"user","other":1}'
        _, old = self.legacy(original)
        self.invoke("apply")
        self.assertEqual(field(loads(self.state.read_text()), "legacy_evidence"), old)
        self.invoke("restore")
        self.assertEqual(self.config.read_text(), original)
        _, old = self.legacy('{"other":1}')
        current = mapping(loads(self.config.read_text()))
        current["other"] = 2
        self.config.write_text(dumped(current) + "\n// later")
        before = self.config.read_bytes()
        self.invoke("check")
        self.invoke("apply")
        self.assertEqual(self.config.read_bytes(), before)
        self.assertEqual(field(loads(self.state.read_text()), "legacy_evidence"), old)
        self.invoke("restore")
        self.assertIn('"other": 2', self.config.read_text())
        self.assertIn("// later", self.config.read_text())

    def test_legacy_invalid_shapes_and_hashes(self) -> None:
        """Legacy invalid shapes and hashes.

        Scenario: workflow-configuration/migrate-legacy-state/e2e/negative
        """
        _, old = self.legacy("{}")
        changes: list[dict[str, object]] = [
            {"extra": True},
            {"original": 3},
            {"original_sha256": "bad"},
            {"original_exists": 1},
            {"installed_sha256": "bad"},
        ]
        for change in changes:
            with self.subTest(change=change):
                self.state.write_text(dumped(dict(old, **change)))
                self.rejected_without_writes()
        self.state.write_text(dumped(old))
        current = mapping(loads(self.config.read_text()))
        current.pop("default_agent")
        self.config.write_text(dumped(current))
        self.rejected_without_writes("apply")

    def test_state_roots_and_v2_integrity_are_rejected(self) -> None:
        """Non-object state roots and a bad v2 digest are rejected."""
        _, valid = self.install("{}")
        for raw in ("[]", "true", "3", '"string"', "{}", "{broken"):
            with self.subTest(raw=raw):
                self.state.write_text(raw)
                self.rejected_without_writes()
        self.state.write_text(dumped(dict(valid, state_sha256="bad")))
        self.rejected_without_writes()

    def test_null_state_is_rejected_without_adopting_or_overwriting_evidence(
        self,
    ) -> None:
        """A null state root is rejected and the evidence is preserved."""
        self.install("{}")
        for action in (
            "check",
            "apply",
            "recover",
            "check-restore",
            "restore",
            "release-absent-builtins",
        ):
            self.state.write_text("null")
            before = self.snapshot()
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(HELPER),
                    action,
                    "--config",
                    str(self.config),
                    "--state",
                    str(self.state),
                ],
                env=self.env,
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
            with self.subTest(action=action, property="reject corrupted root"):
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            with self.subTest(
                action=action, property="preserve configuration and evidence"
            ):
                self.assertEqual(self.snapshot(), before)

    def test_v2_optional_restoration_snapshot_uses_field_restoration(self) -> None:
        """An absent or null restoration snapshot falls back to fields."""
        for absent in (True, False):
            with self.subTest(absent=absent):
                _, state = self.install("{}")
                if absent:
                    state.pop("restoration_source")
                else:
                    state["restoration_source"] = None
                self.state.write_text(dumped(signed(state)))
                self.invoke("check")
                self.invoke("restore")
                expected_config: dict[str, object] = {}
                self.assertEqual(loads(self.config.read_text()), expected_config)

    def test_v2_state_metadata_fields_and_parent_shapes(self) -> None:
        """Invalid v2 metadata, field entries and parents are rejected."""
        _, valid = self.install(
            '{"default_agent":"user","agents":{"plan":{"disabled":false}}}'
        )
        changes: list[dict[str, object]] = [
            {"unknown": True},
            {"version": True},
            {"version": 3},
            {"fields": None},
            {"created_parents": None},
            {"fields": []},
            {"legacy_evidence": None},
            {"restoration_source": []},
            {
                "restoration_source": {
                    "original": "{}",
                    "original_exists": True,
                    "installed_sha256": 1,
                }
            },
            {
                "restoration_source": {
                    "original": 1,
                    "original_exists": True,
                    "installed_sha256": "x",
                }
            },
            {
                "restoration_source": {
                    "original": "{}",
                    "original_exists": 1,
                    "installed_sha256": "x",
                }
            },
            {"pre_release_state": "x"},
            {"released_paths": []},
            {"released_paths": [["default_agent"]]},
        ]
        for change in changes:
            with self.subTest(change=change):
                self.state.write_text(dumped(signed(dict(valid, **change))))
                self.rejected_without_writes()
        fields = array(field(valid, "fields"))
        entries: list[object] = [
            None,
            {},
            {"path": "default_agent", "original": None, "installed": "true"},
            {"path": [1], "original": None, "installed": "true"},
            {"path": ["unowned"], "original": None, "installed": "true"},
            dict(mapping(fields[0]), original=3),
            dict(mapping(fields[0]), installed=3),
        ]
        for entry in entries:
            with self.subTest(field=entry):
                changed = dict(valid, fields=[entry, *fields[1:]])
                self.state.write_text(dumped(signed(changed)))
                self.rejected_without_writes()
        changed = dict(valid, fields=[*fields, fields[0]])
        self.state.write_text(dumped(signed(changed)))
        self.rejected_without_writes()
        for parent in (None, [1], ["unowned"]):
            self.state.write_text(dumped(signed(dict(valid, created_parents=[parent]))))
            self.rejected_without_writes()

    def test_explicit_release_and_later_customizations(self) -> None:
        """Explicit release and later customizations.

        Scenario: workflow-configuration/release-absent-builtins/e2e/positive
        """
        before, evidence = self.release_fixture()
        self.rejected_without_writes()
        self.invoke("release-absent-builtins")
        self.assertEqual(self.config.read_bytes(), before)
        state = mapping(loads(self.state.read_text()))
        self.assertEqual(field(state, "released_paths"), RELEASED)
        self.assertEqual(field(state, "pre_release_state"), evidence)
        self.invoke("release-absent-builtins")
        self.invoke("check")
        self.invoke("apply")
        self.invoke("apply", "--drawio-command", '["drawing-program"]')
        current = mapping(loads(self.config.read_text().split("\n//")[0]))
        child(current, "agents")["plan"] = {
            "disabled": "custom",
            "color": "blue",
        }
        self.config.write_text(dumped(current))
        self.invoke("apply")
        self.invoke("check-restore")
        self.invoke("restore")
        restored = mapping(loads(self.config.read_text()))
        expected_plan: dict[str, object] = {
            "disabled": "custom",
            "color": "blue",
        }
        self.assertEqual(field(restored, "agents", "plan"), expected_plan)
        build = mapping(field(restored, "agents", "build"))
        self.assertNotIn("disabled", build)
        mcp = mapping(restored.get("mcp", {}))
        servers = mapping(mcp.get("servers", {}))
        self.assertNotIn("drawio", servers)

    def test_release_requires_absence_and_preserves_default_ownership(self) -> None:
        """Release requires absence and preserves default ownership.

        Scenario: workflow-configuration/release-absent-builtins/e2e/negative
        """
        self.owned_with_builtins()
        self.rejected_without_writes("release-absent-builtins")
        current = mapping(loads(self.config.read_text()))
        child(current, "agents", "plan").pop("disabled")
        self.config.write_text(dumped(current))
        self.rejected_without_writes("release-absent-builtins")
        child(current, "agents", "build").pop("disabled")
        current["default_agent"] = "changed"
        self.config.write_text(dumped(current))
        self.rejected_without_writes("release-absent-builtins")
        current["default_agent"] = "coding-planner"
        self.config.write_text(dumped(current))
        self.invoke("release-absent-builtins")
        current["default_agent"] = "changed"
        self.config.write_text(dumped(current))
        for action in ("check", "apply", "restore", "check-restore"):
            self.rejected_without_writes(action)

    def test_release_history_shapes_are_rejected(self) -> None:
        """Malformed pre-release history shapes are rejected."""
        self.release_fixture()
        self.invoke("release-absent-builtins")
        valid = mapping(loads(self.state.read_text()))
        previous = mapping(loads(cast("str", field(valid, "pre_release_state"))))
        histories: list[object] = [
            None,
            "{broken",
            "[]",
            "{}",
            dumped(dict(previous, released_paths=[])),
            dumped(dict(previous, pre_release_state="x")),
            dumped(dict(previous, fields=None)),
            dumped(dict(previous, fields=[None])),
            dumped(dict(previous, fields=[{"path": []}])),
            dumped(dict(previous, fields=[{"path": [1], "installed": "true"}])),
            dumped(
                dict(previous, fields=[{"path": ["default_agent"], "installed": None}])
            ),
        ]
        for history in histories:
            with self.subTest(history=history):
                self.state.write_text(
                    dumped(signed(dict(valid, pre_release_state=history)))
                )
                self.rejected_without_writes()

    def test_pending_transactions_recover_both_recorded_images(self) -> None:
        """Pending transactions recover both recorded images.

        Scenario: workflow-configuration/recover-transaction/e2e/positive
        """
        for operation in ("apply", "restore"):
            for phase in ("before_config", "after_config"):
                with self.subTest(operation=operation, phase=phase):
                    journal = self.journal(operation)
                    self.write_pending(journal, phase)
                    self.assertIn(
                        "pending configuration transaction",
                        self.rejected_without_writes().stderr,
                    )
                    self.rejected_without_writes("restore")
                    self.invoke("recover")
                    target = field(
                        journal, "pending_transaction", "after_config", "text"
                    )
                    self.assertEqual(self.config.read_text(), target)
                    self.invoke("recover")
                    if operation == "apply":
                        self.invoke("check")
                        self.invoke("restore")
                    else:
                        self.assertFalse(self.state.exists())

    def test_pending_absence_images_and_unchanged_config_finalize_state(
        self,
    ) -> None:
        """Absent images and an unchanged configuration finalize the state."""
        journal = self.journal()
        pending = mapping(field(journal, "pending_transaction"))
        pending["before_config"] = image(None)
        journal = signed(journal)
        self.write_pending(journal)
        self.invoke("recover")
        self.invoke("restore")
        journal = self.journal("restore")
        child(journal, "pending_transaction")["after_config"] = image(None)
        self.write_pending(signed(journal))
        self.invoke("recover")
        self.assertFalse(self.config.exists())
        self.assertFalse(self.state.exists())
        journal = self.journal()
        transaction = child(journal, "pending_transaction")
        transaction["before_config"] = copy.deepcopy(transaction["after_config"])
        self.write_pending(signed(journal))
        self.invoke("recover")
        self.invoke("check")

    def test_pending_drift_is_refused_without_changing_evidence(self) -> None:
        """Pending drift is refused without changing evidence.

        Scenario: workflow-configuration/recover-transaction/e2e/negative
        """
        journal = self.journal()
        self.write_pending(journal)
        self.config.write_text(self.config.read_text() + "\n// unexpected user edit")
        self.assertIn(
            "differs from transaction evidence",
            self.rejected_without_writes("recover").stderr,
        )

    def test_corrupted_transaction_shapes_and_images(self) -> None:
        """Corrupted transaction shapes and images.

        Scenario: workflow-configuration/recover-transaction/e2e/negative
        """
        journal = self.journal()
        self.write_pending(journal)
        for change in ({"extra": 1}, {"version": True}, {"version": 3}):
            with self.subTest(change=change):
                self.state.write_text(dumped(signed(dict(journal, **change))))
                self.rejected_without_writes("recover")
        self.state.write_text(dumped(dict(journal, state_sha256="bad")))
        self.rejected_without_writes("recover")
        original = mapping(field(journal, "pending_transaction"))
        values: list[object] = [
            None,
            {},
            dict(original, phase="done"),
            dict(original, operation="unknown"),
        ]
        for value in values:
            self.state.write_text(
                dumped(signed(dict(journal, pending_transaction=value)))
            )
            self.rejected_without_writes("recover")
        for entry in (
            None,
            {},
            image("{}", mode=True),
            image("{}", mode=-1),
            image("{}", mode=0o10000),
            {"text": None, "sha256": "bad", "mode": 0o600},
            {"text": 3, "sha256": "bad", "mode": 0o600},
            dict(image("{}"), sha256="bad"),
        ):
            with self.subTest(image=entry):
                changed = dict(original, before_config=entry)
                self.state.write_text(
                    dumped(signed(dict(journal, pending_transaction=changed)))
                )
                self.rejected_without_writes("recover")
        for evidence in (3, "{broken", "[]", '{"pending_transaction":{}}'):
            changed = dict(original, after_state=evidence)
            self.state.write_text(
                dumped(signed(dict(journal, pending_transaction=changed)))
            )
            self.rejected_without_writes("recover")
        for changed in (
            dict(original, after_config=image(None)),
            dict(original, after_state=None),
            dict(original, operation="restore", before_state=None),
        ):
            self.state.write_text(
                dumped(signed(dict(journal, pending_transaction=changed)))
            )
            self.rejected_without_writes("recover")

    def test_lock_owner_live_unknown_symlink_and_flock_contention(self) -> None:
        """Lock owner live unknown symlink and flock contention.

        Scenario: workflow-configuration/recover-transaction/e2e/negative
        """
        journal = self.journal()
        self.write_pending(journal)
        self.lock.mkdir()
        owner = self.lock / "owner.json"
        self.assertIn(
            "cannot be verified", self.rejected_without_writes("recover").stderr
        )
        values: list[object] = [
            [],
            {},
            {"pid": True},
            {"pid": 0},
            {"pid": os.getpid(), "extra": 1},
        ]
        for value in values:
            owner.write_text(dumped(value))
            self.assertIn(
                "cannot be verified", self.rejected_without_writes("recover").stderr
            )
        owner.write_text("{broken")
        self.rejected_without_writes("recover")
        owner.write_text(dumped({"pid": os.getpid()}))
        self.assertIn("still running", self.rejected_without_writes("recover").stderr)
        # Signal zero performs a real, non-mutating permission/existence check.
        # PID 1 is either inaccessible to this user or alive; both must refuse.
        owner.write_text(dumped({"pid": 1}))
        result = self.rejected_without_writes("recover")
        self.assertTrue(
            "cannot be proved" in result.stderr or "still running" in result.stderr
        )
        owner.write_text(dumped({"pid": os.getpid()}))
        with owner.open() as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertIn(
                "cannot be verified", self.rejected_without_writes("recover").stderr
            )
        owner.unlink()
        target = self.root / "owner-target"
        target.write_text(dumped({"pid": os.getpid()}))
        owner.symlink_to(target)
        self.rejected_without_writes("recover")
        owner.unlink()
        self.lock.rmdir()
        target_directory = self.root / "lock-target"
        target_directory.mkdir()
        self.lock.symlink_to(target_directory)
        self.rejected_without_writes("recover")

    def test_verified_exited_owner_lock_is_reclaimed_only_by_recovery(self) -> None:
        """Verified exited owner lock is reclaimed only by recovery.

        Scenario: workflow-configuration/recover-transaction/e2e/positive
        """
        journal = self.journal()
        self.write_pending(journal)
        child = subprocess.Popen([sys.executable, "-B", "-c", "pass"], env=self.env)
        self.assertEqual(child.wait(timeout=20), 0)
        self.lock.mkdir()
        owner = self.lock / "owner.json"
        owner.write_text(dumped({"pid": child.pid}))
        before = owner.read_bytes()
        self.rejected_without_writes()
        self.assertEqual(owner.read_bytes(), before)
        self.invoke("recover")
        self.assertFalse(self.lock.exists())
        self.invoke("check")

    def test_clean_stale_lock_preflights_and_active_apply_lock(self) -> None:
        """Clean stale lock preflights and active apply lock.

        Scenario: workflow-configuration/apply/e2e/negative
        """
        self.install("{}")
        self.lock.mkdir()
        owner = self.lock / "owner.json"
        owner.write_text(dumped({"pid": os.getpid()}))
        self.rejected_without_writes()
        self.rejected_without_writes("apply")
        self.rejected_without_writes("recover")
        owner.unlink()
        self.lock.rmdir()
        self.invoke("recover")

    def test_alias_symlink_and_unfinished_atomic_paths(self) -> None:
        """Alias symlink and unfinished atomic paths.

        Scenario: workflow-configuration/preflight-apply/e2e/negative
        """
        self.config.write_text("{}")
        self.invoke("check", config=self.config, state=self.config, success=False)
        target = self.root / "target"
        target.write_text("{}")
        self.config.unlink()
        self.config.symlink_to(target)
        self.rejected_without_writes()
        self.config.unlink()
        self.config.write_text("{}")
        for path in (self.config, self.state):
            temporary = path.with_name("." + path.name + ".harness-tmp")
            temporary.write_text("pre-existing evidence")
            self.rejected_without_writes("apply")
            self.rejected_without_writes("recover")
            self.assertEqual(temporary.read_text(), "pre-existing evidence")
            temporary.unlink()

    def test_missing_config_state_and_directory(self) -> None:
        """Missing config state and directory.

        Scenario: workflow-configuration/restore/e2e/negative
        """
        self.rejected_without_writes("release-absent-builtins")
        self.install("{}")
        self.config.unlink()
        for action in (
            "check",
            "apply",
            "restore",
            "check-restore",
            "recover",
            "release-absent-builtins",
        ):
            self.rejected_without_writes(action)
        self.state.unlink()
        self.config.write_text("{}")
        self.rejected_without_writes("release-absent-builtins")
        missing = self.root / "missing"
        self.invoke("check", config=missing / "config", state=missing / "state")
        self.invoke("recover", config=missing / "config", state=missing / "state")
        self.assertFalse(missing.exists())
        self.invoke(
            "apply", config=missing / "config", state=missing / "state", success=False
        )
        self.state.mkdir()
        self.rejected_without_writes()

    def test_unwritable_state_parent_rolls_back_cleanly(self) -> None:
        """Unwritable state parent rolls back cleanly.

        Scenario: workflow-configuration/apply/e2e/negative
        """
        self.config.write_text("{}")
        private = self.root / "readonly-state"
        private.mkdir()
        self.addCleanup(private.chmod, 0o700)
        private.chmod(0o500)
        before = self.config.read_bytes()
        self.invoke("apply", state=private / "state.json", success=False)
        self.assertEqual(self.config.read_bytes(), before)
        self.assertFalse((private / "state.json").exists())
        self.assertFalse(self.lock.exists())

    def test_release_denied_state_write_retains_config_and_private_evidence(
        self,
    ) -> None:
        """Release denied state write retains config and private evidence.

        Scenario: workflow-configuration/release-absent-builtins/e2e/negative
        """
        before_config, before_state = self.release_fixture()
        private = self.root / "readonly-evidence"
        private.mkdir()
        state = private / "state.json"
        self.state.rename(state)
        self.addCleanup(private.chmod, 0o700)
        private.chmod(0o500)
        self.invoke("release-absent-builtins", state=state, success=False)
        self.assertEqual(self.config.read_bytes(), before_config)
        self.assertEqual(state.read_text(), before_state)
        self.assertFalse(self.lock.exists())


if __name__ == "__main__":
    unittest.main()
