# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Ownership state rules: creation, validation, migration, release, journals."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.fakes.workflow_agents_fixtures import (
    BAD_DIGESTS,
    Case,
    amend,
    dumps,
    keyword_only,
    legacy,
    loads,
    owned,
    owned_with_builtins,
    pending,
    seal,
    transaction,
)
from tools.workflow_agents import state as config
from tools.workflow_agents.errors import ConfigError, PendingTransaction
from tools.workflow_agents.fields import (
    OWNED_PATHS,
    RELEASABLE_PATHS,
    managed_document,
    raw_field,
    semantic,
    set_field,
)

if TYPE_CHECKING:
    from tools.workflow_agents.state import Record

VERSION = 2
EMPTY_TEXT_SHA = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
EMPTY_SHA = "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"


class OwnershipTests(Case):
    """prepare() builds the managed document and its ownership."""

    def test_managed_fields_keep_unrelated_source(self) -> None:
        """Unrelated source, comments and secrets are kept.

        Scenario: workflow-configuration/preflight-apply/unit/positive
        """
        original = (
            '// header\n{"agents":{"plan":{"color":"red"}},"provider":{/* secret */}}\n'
        )
        candidate, state = config.prepare(original, None)
        self.assertIn('"color":"red"', candidate)
        self.assertIn('"provider":{/* secret */}', candidate)
        self.assertIn("// header", candidate)
        self.assertEqual(len(config.items(state["fields"])), 1)
        self.assertIsNone(raw_field(candidate, ("agents", "plan", "disabled")))
        self.assertIsNone(raw_field(candidate, ("agents", "build", "disabled")))

    def test_drawio_default_and_explicit_enable(self) -> None:
        """A new drawio server is disabled unless explicitly enabled.

        Scenario: workflow-configuration/apply/unit/positive
        """
        for enabled in (False, True):
            candidate, state = config.prepare(
                "{}", None, ["drawio", "--stdio"], drawio_enabled=enabled
            )
            server = semantic(raw_field(candidate, ("mcp", "servers", "drawio")) or "")
            self.assertEqual(
                server,
                {
                    "type": "local",
                    "command": ["drawio", "--stdio"],
                    "disabled": not enabled,
                },
            )
            self.assertEqual(len(config.items(state["fields"])), 2)
        self.assertEqual(
            raw_field(candidate, ("mcp", "servers", "drawio")),
            '{"type": "local", "command": ["drawio", "--stdio"], "disabled": false}',
        )
        self.assertEqual(
            state["created_parents"],
            [["mcp"], ["mcp", "servers"]],
        )
        self.assertEqual(
            config.items(state["fields"])[1],
            {
                "path": ["mcp", "servers", "drawio"],
                "original": None,
                "installed": raw_field(candidate, ("mcp", "servers", "drawio")),
            },
        )

    def test_existing_drawio_is_not_owned_or_modified(self) -> None:
        """A drawio server the user wrote is neither owned nor changed."""
        raw = (
            '{"mcp":{"servers":{"drawio":'
            '{/* user */"disabled":false,"command":["custom"]}}}}'
        )
        candidate, state = config.prepare(raw, None, ["new"])
        self.assertEqual(
            raw_field(candidate, ("mcp", "servers", "drawio")),
            raw_field(raw, ("mcp", "servers", "drawio")),
        )
        self.assertEqual(len(config.items(state["fields"])), 1)

    def test_drawio_added_to_existing_state(self) -> None:
        """An owned state gains the drawio field and its created parents."""
        current, state = owned()
        candidate, extended = config.prepare(current, state, ["d"])
        self.assertEqual(len(config.items(extended["fields"])), 2)
        self.assertEqual(
            extended["created_parents"],
            [["mcp"], ["mcp", "servers"]],
        )
        self.assertNotEqual(candidate, current)
        unchanged, same = config.prepare(current, owned()[1])
        self.assertEqual((unchanged, len(config.items(same["fields"]))), (current, 1))

    def test_invalid_shapes_and_commands(self) -> None:
        """Bad documents and bad drawio options are rejected.

        Scenario: workflow-configuration/preflight-apply/unit/negative
        """
        for raw in ("[]", '{"a":1,"a":2}'):
            with self.subTest(raw=raw), self.assertRaises(ConfigError):
                config.prepare(raw, None)
        for raw in ('{"agents":null}', '{"agents":{"plan":false}}'):
            with self.subTest(raw=raw):
                candidate, _ = config.prepare(raw, None)
                self.assertEqual(
                    raw_field(candidate, ("agents",)), raw_field(raw, ("agents",))
                )
        for command in ("oops", [], [3], [""], ["a", ""]):
            with (
                self.subTest(command=command),
                self.assertRaisesRegex(
                    ConfigError,
                    "^--drawio-command must be a nonempty JSON array of strings$",
                ),
            ):
                config.prepare("{}", None, command)
        with self.assertRaisesRegex(
            ConfigError, "^--drawio-enabled requires --drawio-command$"
        ):
            config.prepare("{}", None, None, drawio_enabled=True)
        with self.assertRaises(ConfigError):
            config.prepare('{"mcp":false}', None, ["drawio"])

    def test_ownership_records_originals_and_new_parents(self) -> None:
        """Each path keeps its original and installed text; new parents once."""
        original = '{"agents":{"plan":{"disabled":false}}}'
        state = config.ownership(
            original, list(OWNED_PATHS), managed_document(original)
        )
        self.assertEqual(
            state,
            {
                "version": 2,
                "fields": [
                    {
                        "path": ["default_agent"],
                        "original": None,
                        "installed": '"coding-planner"',
                    },
                ],
                "created_parents": [],
            },
        )

    def test_legacy_hash_validation(self) -> None:
        """A version-1 state migrates only with both digests intact.

        Scenario: workflow-configuration/migrate-legacy-state/unit/positive
        """
        original = "{}"
        installed = managed_document(original)
        state = legacy(original)
        migrated = config.validate_state(state, installed)
        self.assertEqual(migrated["legacy_evidence"], state)
        self.assertEqual(
            migrated["restoration_source"],
            {
                "original": "{}",
                "original_exists": True,
                "installed_sha256": config.digest(installed),
            },
        )
        self.assertEqual(migrated["version"], 2)
        for field in ("original_sha256", "installed_sha256"):
            corrupt = amend(state, **{field: "bad"})
            with self.assertRaises(ConfigError):
                config.validate_state(corrupt, installed)

    def test_released_fields_disable_exact_original_shortcut(self) -> None:
        """Released paths force field-by-field restoration."""
        current = (
            '{"default_agent":"coding-planner",'
            '"agents":{"plan":{"custom":1},"build":{}}}'
        )
        original = '{"agents":{"plan":{"disabled":true},"build":{"disabled":true}}}'
        state = config.ownership(
            original, list(OWNED_PATHS), managed_document(original)
        )
        state["released_paths"] = [list(path) for path in RELEASABLE_PATHS]
        state["restoration_source"] = {
            "original": original,
            "original_exists": True,
            "installed_sha256": config.digest(current),
        }
        restored = semantic(config.restored_document(current, state) or "")
        self.assertEqual(restored, {"agents": {"plan": {"custom": 1}, "build": {}}})


class StateRuleTests(Case):
    """Every malformed state is rejected; valid states are returned."""

    def invalid(
        self, state: object, current: str, *, released: bool = False, message: str = ""
    ) -> None:
        """Assert that the (sealed, for version 2) state is rejected."""
        if isinstance(state, dict) and config.record(state).get("version") == VERSION:
            state = seal(config.record(state))
        with self.assertRaisesRegex(ConfigError, message):
            config.validate_state(state, current, allow_release=released)

    def test_legacy_shapes_and_all_integrity_fields(self) -> None:
        """Every legacy key and digest is checked.

        Scenario: workflow-configuration/migrate-legacy-state/unit/negative
        """
        fields_message = "^legacy configuration state has invalid fields$"
        invalid_message = "^legacy configuration state is invalid$"
        cases: list[tuple[object, str]] = [
            (None, fields_message),
            ([], fields_message),
            ({}, fields_message),
            (amend(legacy(), extra=1), fields_message),
            (amend(legacy(), version=True), fields_message),
            (amend(legacy(), version=3), fields_message),
            (amend(legacy(), original=3), invalid_message),
            (amend(legacy(), original_sha256="bad"), invalid_message),
            *(
                (amend(legacy(), original_sha256=bad), invalid_message)
                for bad in BAD_DIGESTS
            ),
            *(
                (amend(legacy(), installed_sha256=bad), invalid_message)
                for bad in BAD_DIGESTS
            ),
            (amend(legacy(), original_exists=1), invalid_message),
            (amend(legacy(), installed_sha256="bad"), invalid_message),
        ]
        for value, message in cases:
            with (
                self.subTest(value=value),
                self.assertRaisesRegex(ConfigError, message),
            ):
                config.validate_legacy_evidence(value)
        config.validate_legacy_evidence(legacy())

    def test_state_envelope_shapes(self) -> None:
        """Envelope, field and parent shapes are all checked."""
        current, valid = owned()
        self.invalid(None, current, message="^configuration state is invalid$")
        self.invalid([], current, message="^configuration state is invalid$")
        for value in ({}, {"version": True}, {"version": "2"}):
            self.invalid(
                value, current, message="^configuration state version is invalid$"
            )
        self.invalid(
            {"version": 3}, current, message="^unsupported configuration state version$"
        )
        self.invalid(
            amend(valid, unknown=True),
            current,
            message="^configuration state has unknown fields$",
        )
        with self.assertRaisesRegex(
            ConfigError, "^configuration state checksum is invalid$"
        ):
            config.validate_state(amend(valid, state_sha256="bad"), current)
        for bad in BAD_DIGESTS:
            with self.assertRaisesRegex(ConfigError, "^configuration state checksum"):
                config.validate_state(amend(valid, state_sha256=bad), current)
        self.assertEqual(config.validate_state(valid, current), valid)
        with self.assertRaises(PendingTransaction):
            config.validate_state(transaction(), current)
        state_invalid = "^configuration state is invalid$"
        source_invalid = "^configuration restoration source is invalid$"
        for change, message in (
            ({"fields": None}, state_invalid),
            ({"created_parents": None}, state_invalid),
            ({"fields": []}, "^configuration ownership fields are missing$"),
            (
                {"legacy_evidence": None},
                "^legacy configuration state has invalid fields$",
            ),
            ({"restoration_source": []}, source_invalid),
            (
                {"restoration_source": {"original": "{}", "original_exists": True}},
                source_invalid,
            ),
            (
                {
                    "restoration_source": [
                        "original",
                        "original_exists",
                        "installed_sha256",
                    ]
                },
                source_invalid,
            ),
            (
                {
                    "restoration_source": {
                        "original": "{}",
                        "original_exists": True,
                        "installed_sha256": "x",
                        "extra": 1,
                    }
                },
                source_invalid,
            ),
            (
                {
                    "restoration_source": {
                        "original": "{}",
                        "original_exists": True,
                        "installed_sha256": 1,
                    }
                },
                source_invalid,
            ),
            (
                {
                    "restoration_source": {
                        "original": 1,
                        "original_exists": True,
                        "installed_sha256": "x",
                    }
                },
                source_invalid,
            ),
            (
                {
                    "restoration_source": {
                        "original": "{}",
                        "original_exists": 1,
                        "installed_sha256": "x",
                    }
                },
                source_invalid,
            ),
            (
                {
                    "restoration_source": {
                        "original": "{",
                        "original_exists": True,
                        "installed_sha256": "x",
                    }
                },
                "^expected",
            ),
        ):
            self.invalid(amend(valid, **change), current, message=message)
        first = config.record(config.items(valid["fields"])[0])
        rest = config.items(valid["fields"])[1:]
        path_invalid = "^configuration ownership path is invalid$"
        for field, message in (
            (None, state_invalid),
            ({}, state_invalid),
            (amend(first, extra=1), state_invalid),
            (
                {
                    "path": "default_agent",
                    "original": None,
                    "installed": '"coding-planner"',
                },
                state_invalid,
            ),
            ({"path": [1], "original": None, "installed": "true"}, path_invalid),
            ({"path": [[1]], "original": None, "installed": "true"}, path_invalid),
            (
                {"path": ["unowned"], "original": None, "installed": "true"},
                path_invalid,
            ),
            (amend(first, original=3), state_invalid),
            (amend(first, installed=3), state_invalid),
            (amend(first, original="{"), "^expected"),
            (amend(first, installed="{"), "^expected"),
        ):
            self.invalid(amend(valid, fields=[field, *rest]), current, message=message)
        self.invalid(
            amend(valid, fields=[*config.items(valid["fields"]), first]),
            current,
            message=path_invalid,
        )
        for parent in (None, [], [1], ["unowned"], ["agents", "plan", "disabled"]):
            self.invalid(
                amend(valid, created_parents=[parent]),
                current,
                message="^configuration ownership parent is invalid$",
            )
        changed = "^harness-owned configuration field changed: "
        self.invalid(valid, "{}", message=changed + "default_agent$")
        self.invalid(
            valid,
            set_field(current, ("default_agent",), '"other"'),
            message=changed + "default_agent$",
        )
        current, restored = owned(
            '{"default_agent":"original","agents":{"plan":{"disabled":false}}}'
        )
        config.validate_state(restored, current)
        drawio = amend(
            valid,
            fields=[
                *config.items(valid["fields"]),
                {
                    "path": ["mcp", "servers", "drawio"],
                    "original": None,
                    "installed": "{}",
                },
            ],
            created_parents=[["mcp"], ["mcp", "servers"]],
        )
        config.validate_state(
            seal(drawio),
            set_field(owned()[0], ("mcp", "servers", "drawio"), "{ /* c */ }"),
        )

    def test_release_history_shapes_and_reconstruction(self) -> None:
        """Released paths need intact, version-checked history."""
        current, valid = owned_with_builtins()
        absent = current
        for path in RELEASABLE_PATHS:
            absent = set_field(absent, path, None)
        released = amend(
            valid,
            released_paths=[list(path) for path in RELEASABLE_PATHS],
            pre_release_state=config.render_state(valid),
        )
        self.assertEqual(
            config.validate_state(seal(released), absent)["released_paths"],
            released["released_paths"],
        )
        config.validate_state(seal(released), current)
        config.validate_state(valid, absent, allow_release=True)
        self.invalid(
            valid,
            current,
            released=True,
            message="^both builtin disabled fields must be absent before release$",
        )
        self.invalid(
            valid,
            set_field(current, ("agents", "plan", "disabled"), None),
            released=True,
            message="^both builtin disabled fields must be absent before release$",
        )
        evidence_invalid = "^configuration release evidence is invalid$"
        fields = config.items(valid["fields"])
        for change, message in (
            ({"released_paths": None}, "^configuration released paths are invalid$"),
            (
                {"released_paths": [["default_agent"]]},
                "^configuration released paths are invalid$",
            ),
            (
                {"released_paths": []},
                "^configuration release evidence has no released paths$",
            ),
            (
                {"pre_release_state": None},
                "^configuration release evidence is missing$",
            ),
            ({"pre_release_state": "{broken"}, evidence_invalid),
            ({"pre_release_state": "[]"}, evidence_invalid),
            ({"pre_release_state": "{}"}, evidence_invalid),
            (
                {"pre_release_state": dumps(amend(valid, version=3))},
                evidence_invalid,
            ),
            (
                {"pre_release_state": dumps(amend(valid, released_paths=[]))},
                evidence_invalid,
            ),
            (
                {"pre_release_state": dumps(amend(valid, pre_release_state="x"))},
                evidence_invalid,
            ),
            (
                {"pre_release_state": dumps(amend(valid, fields=None))},
                evidence_invalid,
            ),
            (
                {"pre_release_state": dumps(amend(valid, fields=[None]))},
                evidence_invalid,
            ),
            (
                {"pre_release_state": dumps(amend(valid, fields=[{"path": []}]))},
                evidence_invalid,
            ),
            (
                {
                    "pre_release_state": dumps(
                        amend(valid, fields=[{"path": "x", "installed": "true"}])
                    )
                },
                evidence_invalid,
            ),
            (
                {
                    "pre_release_state": dumps(
                        amend(valid, fields=[{"path": [1], "installed": "true"}])
                    )
                },
                evidence_invalid,
            ),
            (
                {
                    "pre_release_state": dumps(
                        amend(
                            valid,
                            fields=[{"path": ["default_agent"], "installed": None}],
                        )
                    )
                },
                evidence_invalid,
            ),
            (
                {
                    "pre_release_state": dumps(
                        seal(
                            amend(
                                valid,
                                fields=[
                                    *fields,
                                    {"path": ["x"], "original": None, "installed": "1"},
                                ],
                            )
                        )
                    )
                },
                "^configuration ownership path is invalid$",
            ),
            (
                {"pre_release_state": dumps(amend(valid, state_sha256="bad"))},
                "^configuration state checksum is invalid$",
            ),
            (
                {"pre_release_state": dumps(amend(legacy(), installed_sha256="bad"))},
                "^legacy configuration state is invalid$",
            ),
        ):
            self.invalid(amend(released, **change), absent, message=message)
        self.invalid(
            amend(valid, pre_release_state="x"),
            current,
            message="^configuration release evidence has no released paths$",
        )
        self.invalid(
            amend(valid, released_paths=[]),
            current,
            message="^configuration release evidence has no released paths$",
        )
        config.validate_state(
            seal(amend(released, pre_release_state=dumps(legacy()))), absent
        )

    def test_versions_beside_the_supported_ones_are_rejected(self) -> None:
        """Version 0, and a history version true, never pass as a supported one."""
        current, valid = owned()
        with self.assertRaisesRegex(
            ConfigError, "^legacy configuration state has invalid fields$"
        ):
            config.validate_legacy_evidence(amend(legacy(), version=0))
        self.invalid(
            {"version": 0}, current, message="^unsupported configuration state version$"
        )
        with self.assertRaisesRegex(
            ConfigError, "^configuration transaction state is invalid$"
        ):
            config.validate_transaction(seal(amend(transaction(), version=0)))
        absent = current
        for path in RELEASABLE_PATHS:
            absent = set_field(absent, path, None)
        history = dumps(amend(legacy(), version=True))
        released = amend(
            valid,
            released_paths=[list(path) for path in RELEASABLE_PATHS],
            pre_release_state=history,
        )
        with self.assertRaisesRegex(
            ConfigError, "^legacy configuration state has invalid fields$"
        ):
            config.validate_state(seal(released), absent)

    def test_transactions_accept_valid_images_and_reject_malformed_images(self) -> None:
        """Journal envelopes, images and evidence are checked."""
        valid = transaction()
        self.assertEqual(config.validate_transaction(valid), pending(valid))
        config.validate_transaction(transaction("restore"))
        for state, message in (
            ({}, "^configuration transaction state is invalid$"),
            (amend(valid, extra=1), "^configuration transaction state is invalid$"),
            (
                amend(valid, version=True),
                "^configuration transaction state is invalid$",
            ),
            (amend(valid, version=3), "^configuration transaction state is invalid$"),
            *(
                (amend(valid, state_sha256=bad), "^configuration transaction checksum")
                for bad in BAD_DIGESTS
            ),
            (
                amend(valid, state_sha256="bad"),
                "^configuration transaction checksum is invalid$",
            ),
        ):
            with self.assertRaisesRegex(ConfigError, message):
                config.validate_transaction(state)
        body = pending(valid)
        changes: tuple[object, ...] = (
            None,
            {},
            amend(body, extra=1),
            amend(body, phase="done"),
            amend(body, phase="zzz"),
            amend(body, operation="unknown"),
        )
        for value in changes:
            with self.assertRaisesRegex(
                ConfigError, "^configuration transaction is invalid$"
            ):
                config.validate_transaction(
                    seal(amend(valid, pending_transaction=value))
                )
        for name in ("before_config", "after_config"):
            for image in (
                None,
                {},
                config.config_image("{}", mode=True),
                config.config_image("{}", -1),
                config.config_image("{}", 0o10000),
                amend(config.config_image("{}", 0o600), extra=1),
                {"text": None, "sha256": "bad", "mode": 0o600},
                {"text": 3, "sha256": "bad", "mode": 0o600},
                amend(config.config_image("{}", 0o600), sha256="bad"),
                *(
                    amend(config.config_image("{}", 0o600), sha256=bad)
                    for bad in BAD_DIGESTS
                ),
            ):
                changed = amend(body, **{name: image})
                with self.assertRaisesRegex(
                    ConfigError, "^configuration transaction image is invalid$"
                ):
                    config.validate_transaction(
                        seal(amend(valid, pending_transaction=changed))
                    )
        with self.assertRaisesRegex(ConfigError, "^expected"):
            config.validate_transaction(
                seal(
                    amend(
                        valid,
                        pending_transaction=amend(
                            body, after_config=config.config_image("{", 0)
                        ),
                    )
                )
            )
        for mode in (0, 0o7777):
            config.validate_transaction(
                seal(
                    amend(
                        valid,
                        pending_transaction=amend(
                            body, before_config=config.config_image("{}", mode)
                        ),
                    )
                )
            )
        for evidence in (3, "{broken", "[]", '{"pending_transaction":{}}'):
            changed = amend(body, after_state=evidence)
            with self.assertRaisesRegex(
                ConfigError, "^configuration transaction evidence is invalid$"
            ):
                config.validate_transaction(
                    seal(amend(valid, pending_transaction=changed))
                )
        with self.assertRaisesRegex(
            ConfigError, "^configuration state checksum is invalid$"
        ):
            bad = dumps(
                amend(
                    loads(str(body["after_state"])),
                    state_sha256="bad",
                )
            )
            config.validate_transaction(
                seal(amend(valid, pending_transaction=amend(body, after_state=bad)))
            )
        restore = pending(transaction("restore"))
        with self.assertRaisesRegex(
            ConfigError, "^configuration state checksum is invalid$"
        ):
            bad = dumps(
                amend(
                    loads(str(restore["before_state"])),
                    state_sha256="bad",
                )
            )
            config.validate_transaction(
                seal(amend(valid, pending_transaction=amend(restore, before_state=bad)))
            )
        operation_invalid = "^configuration transaction operation is invalid$"
        for changed in (
            amend(body, after_state=None),
            amend(restore, before_state=None),
            amend(
                restore,
                after_state=body["after_state"],
                after_config=body["after_config"],
            ),
        ):
            with self.assertRaisesRegex(ConfigError, operation_invalid):
                config.validate_transaction(
                    seal(amend(valid, pending_transaction=changed))
                )
        with self.assertRaisesRegex(
            ConfigError, "^configuration transaction evidence is invalid$"
        ):
            config.validate_transaction(
                seal(
                    amend(
                        valid,
                        pending_transaction=amend(
                            body, after_config=config.config_image(None, 0o600)
                        ),
                    )
                )
            )
        absent = amend(body, before_config=config.config_image(None, 0o600))
        config.validate_transaction(seal(amend(valid, pending_transaction=absent)))

    def test_restore_source_and_parent_cleanup(self) -> None:
        """The exact source is used only for the exact installed document.

        Scenario: workflow-configuration/preflight-restore/unit/positive
        """
        current, state = owned()
        state["restoration_source"] = {
            "original": "{}",
            "original_exists": False,
            "installed_sha256": config.digest(current),
        }
        self.assertIsNone(config.restored_document(current, state))
        config.record(state["restoration_source"])["original_exists"] = True
        self.assertEqual(config.restored_document(current, state), "{}")
        self.assertEqual(
            semantic(config.restored_document(current + "\n// edit", state) or ""), {}
        )
        self.assertEqual(
            config.restored_document(current + "\n// edit", state),
            "{\n  \n}\n// edit",
        )
        commented = set_field(
            current, ("agents", "plan"), '{/* retain */"disabled":true}'
        )
        self.assertIn("/* retain */", config.restored_document(commented, state) or "")
        commented = set_field(
            current, ("agents", "build"), '{// retain\n"disabled":true}'
        )
        self.assertIn("// retain", config.restored_document(commented, state) or "")
        nonempty = set_field(current, ("agents", "plan", "color"), '"red"')
        self.assertEqual(
            semantic(config.restored_document(nonempty, state) or ""),
            {"agents": {"plan": {"color": "red"}}},
        )
        del state["restoration_source"]
        self.assertEqual(config.restored_document(current, state), "{\n  \n}")

    def test_released_parents_are_kept(self) -> None:
        """A parent above a released path is never removed."""
        current, state = owned_with_builtins()
        state["released_paths"] = [list(path) for path in RELEASABLE_PATHS]
        restored = config.restored_document(current, state) or ""
        self.assertEqual(
            semantic(restored),
            {"agents": {"plan": {"disabled": True}, "build": {"disabled": True}}},
        )
        state["created_parents"] = [["mcp"], *config.items(state["created_parents"])]
        with_mcp = set_field(current, ("mcp",), "{}")
        self.assertEqual(
            semantic(config.restored_document(with_mcp, state) or ""),
            semantic(restored),
        )

    def test_render_seal_and_images(self) -> None:
        """Rendering seals sorted keys; images carry digest and mode."""
        self.assertEqual(
            config.render_state({"version": 2, "state_sha256": "old", "a": [1]}),
            '{\n  "a": [\n    1\n  ],\n  "state_sha256": "'
            + config.digest('{"a": [1], "version": 2}')
            + '",\n  "version": 2\n}\n',
        )
        self.assertEqual(
            config.config_image("", 0o640),
            {
                "text": "",
                "sha256": EMPTY_TEXT_SHA,
                "mode": 0o640,
            },
        )
        self.assertEqual(
            config.config_image(None, 0o600),
            {"text": None, "sha256": None, "mode": 0o600},
        )
        self.assertEqual(config.digest("{}"), EMPTY_SHA)
        self.assertEqual((config.STATE_VERSION, config.MAX_MODE), (2, 0o7777))

    def test_released_fields_do_not_stop_later_fields(self) -> None:
        """A drawio field after the released builtins is still restored."""
        current, state = owned_with_builtins()
        current = set_field(current, ("mcp", "servers", "drawio"), "{}")
        state["fields"] = [
            *config.items(state["fields"]),
            {"path": ["mcp", "servers", "drawio"], "original": None, "installed": "{}"},
        ]
        state["created_parents"] = [["mcp"], ["mcp", "servers"]]
        state["released_paths"] = [list(path) for path in RELEASABLE_PATHS]
        restored = semantic(config.restored_document(current, state) or "")
        self.assertEqual(
            restored,
            {"agents": {"plan": {"disabled": True}, "build": {"disabled": True}}},
        )

    def test_exact_source_needs_the_exact_digest(self) -> None:
        """Any edit, whatever its digest order, uses field restoration."""
        current, state = owned()
        state["restoration_source"] = {
            "original": "[]",
            "original_exists": True,
            "installed_sha256": config.digest(current),
        }
        installed = config.digest(current)
        edits = [
            current + suffix for suffix in (" ", "// 0", "// 69", "// 164", "// 171")
        ]
        self.assertEqual(
            {config.digest(edit) < installed for edit in edits}, {True, False}
        )
        for edit in edits:
            self.assertNotEqual(config.restored_document(edit, state), "[]")

    def test_seal_is_independent_of_key_order(self) -> None:
        """A sealed state validates whatever order its keys are held in."""
        current, valid = owned()
        reordered: Record = dict(reversed(list(valid.items())))
        self.assertEqual(config.validate_state(reordered, current), valid)

    def test_options_are_keyword_only(self) -> None:
        """Boolean options can only be passed by name."""
        self.assertEqual(keyword_only(config.validate_state), ["allow_release"])
        self.assertEqual(keyword_only(config.prepare), ["drawio_enabled"])
        self.assertEqual(keyword_only(config._check_fields), ["allow_release"])  # noqa: SLF001

    def test_typed_views(self) -> None:
        """record() and items() return the value itself."""
        value: Record = {"a": 1}
        self.assertIs(config.record(value), value)
        listed: list[object] = [1]
        self.assertIs(config.items(listed), listed)


class OwnershipParentTests(Case):
    """Created parents are recorded once even when paths share a prefix."""

    def test_shared_parent_is_recorded_once(self) -> None:
        """Two paths under a missing parent create that parent once."""
        installed = '{"agents":{"plan":{"disabled":true},"build":{"disabled":true}}}'
        state = config.ownership(
            "{}",
            [
                ("agents", "plan", "disabled"),
                ("agents", "build", "disabled"),
            ],
            installed,
        )
        self.assertEqual(
            state["created_parents"],
            [["agents"], ["agents", "plan"], ["agents", "build"]],
        )
