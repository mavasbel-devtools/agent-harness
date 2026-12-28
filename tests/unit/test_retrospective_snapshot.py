# ruff: noqa: CPY001, PT009, PT027, SLF001, FLY002
# SLF001: unit tests call the script's own helpers directly. FLY002: tests build
# equal strings at run time so `is` and `==` can differ.
"""Unit tests of `opencode/skills/coding-knowledge/scripts/snapshot.py`."""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "opencode/skills/coding-knowledge/scripts"
# The script is installed from its skill folder: never write bytecode there.
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))

import snapshot  # noqa: E402 - the script directory is not a package

SOURCE_SCHEMA = """
create table session_v2 (
  id text primary key, parent_id text, slug text, title text, directory text,
  agent text, model text, cost real, tokens_input integer, tokens_output integer,
  tokens_reasoning integer, tokens_cache_read integer, tokens_cache_write integer,
  time_created integer, time_updated integer
);
create table session_message (
  id text primary key, session_id text, type text, seq integer,
  time_created integer, time_updated integer, data text
);
create table session_part (
  message_id text, session_id text, ordinal integer, type text, call_id text,
  time_created integer, time_updated integer, data text
);
create table instruction_state (
  session_id text, initial_values text, current_values text
);
create table instruction_blob (hash text primary key, value text);
"""
WINDOW = snapshot.Window(0, 1_000_000)
HOME_ENV: dict[str, str] = {"HOME": "/Users/mavasbel"}


def dump(payload: object) -> str:
    """Return the JSON text of a fixture payload."""
    return json.dumps(payload)


def connection() -> sqlite3.Connection:
    """Return an in-memory source database with the five allowed tables."""
    database = sqlite3.connect(":memory:")
    database.executescript(SOURCE_SCHEMA)
    return database


def add_session(database: sqlite3.Connection, identity: str, created: int) -> None:
    """Insert one session created at `created` epoch milliseconds."""
    database.execute(
        "insert into session_v2 (id, slug, title, directory, agent, model, cost,"
        " tokens_input, tokens_output, tokens_reasoning, tokens_cache_read,"
        " tokens_cache_write, time_created, time_updated)"
        " values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            identity,
            "slug",
            "title",
            "/dir",
            "build",
            "model",
            0.5,
            1,
            2,
            3,
            4,
            5,
            created,
            created,
        ),
    )


def add_message(
    database: sqlite3.Connection,
    identity: str,
    session_id: str,
    message_type: str,
    data: dict[str, object],
) -> None:
    """Insert one message with `data` as its JSON payload."""
    database.execute(
        "insert into session_message values (?,?,?,?,?,?,?)",
        (identity, session_id, message_type, 0, 500, 500, json.dumps(data)),
    )


def add_part(  # noqa: PLR0913, PLR0917 - one parameter per source column
    database: sqlite3.Connection,
    message_id: str,
    session_id: str,
    ordinal: int,
    part_type: str,
    data: dict[str, object],
) -> None:
    """Insert one new-format part at `ordinal`."""
    database.execute(
        "insert into session_part values (?,?,?,?,?,?,?,?)",
        (message_id, session_id, ordinal, part_type, None, 500, 500, json.dumps(data)),
    )


def text_item(text: str) -> dict[str, object]:
    """Return a text part item of the old content format."""
    return {"type": "text", "text": text, "time": 500}


def tool_item(name: str, path: str) -> dict[str, object]:
    """Return a tool part item of the old content format."""
    return {
        "type": "tool",
        "name": name,
        "state": {"status": "completed", "input": {"path": path}},
        "time": 500,
    }


class ReadWindowTest(unittest.TestCase):
    """The source reader over an in-memory database."""

    def test_rows_for_both_part_formats(self) -> None:
        """Both part formats yield the same part rows.

        Scenario: snapshot/create/unit/positive
        """
        database = connection()
        add_session(database, "ses_one", 1_000)
        add_message(database, "msg_new", "ses_one", "assistant", {"text": "hello"})
        add_part(
            database, "msg_new", "ses_one", 0, "text", {"type": "text", "text": "hello"}
        )
        add_part(
            database,
            "msg_new",
            "ses_one",
            1,
            "tool",
            {
                "type": "tool",
                "name": "read",
                "state": {"status": "completed", "input": {"path": "/x"}},
            },
        )
        add_message(
            database,
            "msg_old",
            "ses_one",
            "assistant",
            {"content": [text_item("hello"), tool_item("read", "/x")]},
        )
        parts = snapshot.read_window(database, WINDOW).parts
        fresh = [part for part in parts if part.message_id == "msg_new"]
        old = [part for part in parts if part.message_id == "msg_old"]
        expected_fresh = [
            snapshot.PartRow("msg_new", "ses_one", 0, "text", None, None, "hello", 500),
            snapshot.PartRow(
                "msg_new", "ses_one", 1, "tool", "read", "completed", "read: /x", 500
            ),
        ]
        self.assertEqual(fresh, expected_fresh)
        fresh_shape = [
            (
                part.ordinal,
                part.type,
                part.tool,
                part.status,
                part.text,
                part.created_at_ms,
            )
            for part in fresh
        ]
        old_shape = [
            (
                part.ordinal,
                part.type,
                part.tool,
                part.status,
                part.text,
                part.created_at_ms,
            )
            for part in old
        ]
        self.assertEqual(fresh_shape, old_shape)

    def test_window_excludes_sessions_outside_bounds(self) -> None:
        """A session outside `[start, end)` yields no row.

        Scenario: snapshot/create/unit/negative
        """
        database = connection()
        add_session(database, "ses_in", 1_000)
        add_session(database, "ses_out", 2_000_000)
        add_message(database, "msg_in", "ses_in", "user", {"text": "in"})
        add_message(database, "msg_out", "ses_out", "user", {"text": "out"})
        add_part(
            database, "msg_in", "ses_in", 0, "text", {"type": "text", "text": "in"}
        )
        add_part(
            database, "msg_out", "ses_out", 0, "text", {"type": "text", "text": "out"}
        )
        result = snapshot.read_window(database, WINDOW)
        expected_session = ["ses_in"]
        expected_message = ["msg_in"]
        session_ids = [row.id for row in result.sessions]
        message_ids = [row.id for row in result.messages]
        part_ids = [row.message_id for row in result.parts]
        self.assertEqual(session_ids, expected_session)
        self.assertEqual(message_ids, expected_message)
        self.assertEqual(part_ids, expected_message)


class ClassifyPathTest(unittest.TestCase):
    """Attribution of tool paths to the designed harness artifact kinds."""

    def test_tool_paths_are_attributed_to_harness_artifact_kinds(self) -> None:
        """Each artifact path shape gives its kind and name; unrelated paths give None.

        Scenario: snapshot/create/unit/positive
        """
        cases = (
            (
                "/repo/opencode/AGENTS.md",
                snapshot.ArtifactUse("rule", "AGENTS.md"),
            ),
            (
                "/Users/mavasbel/.config/opencode/AGENTS.md",
                snapshot.ArtifactUse("rule", "AGENTS.md"),
            ),
            (
                "/Users/mavasbel/.config/opencode/skills/coding-diagrams/SKILL.md",
                snapshot.ArtifactUse("skill", "coding-diagrams"),
            ),
            (
                "/repo/worktrees/feat/opencode/skills/coding-knowledge/SKILL.md",
                snapshot.ArtifactUse("skill", "coding-knowledge"),
            ),
            (
                "/repo/opencode/skills/coding-planning/assets/templates/plans/plan.md",
                snapshot.ArtifactUse("template", "plans/plan.md"),
            ),
            (
                "/repo/assets/templates/plans/assets/templates/nested.md",
                snapshot.ArtifactUse("template", "plans/assets/templates/nested.md"),
            ),
            (
                "/repo/opencode/skills/coding-knowledge/scripts/snapshot.py",
                snapshot.ArtifactUse("script", "coding-knowledge/scripts/snapshot.py"),
            ),
            (
                "/repo/opencode/skills/coding-knowledge/references/snapshot.md",
                snapshot.ArtifactUse(
                    "reference", "coding-knowledge/references/snapshot.md"
                ),
            ),
            (
                "/repo/opencode/managed/dependencies.md",
                snapshot.ArtifactUse("managed", "managed/dependencies.md"),
            ),
            (
                "/Users/mavasbel/.config/opencode/agents/coding-builder.md",
                snapshot.ArtifactUse("profile", "coding-builder"),
            ),
            ("/scratch/opencode/notes.md", None),
            ("/scratch/skills/coding-x/notes.md", None),
            ("/scratch/opencode/skills/other/scripts/tool.py", None),
            ("/scratch/agents/worker.txt", None),
            ("/repo/tools/installer/service.py", None),
            ("/scratch/AGENTS.md", None),
        )
        for path, expected in cases:
            with self.subTest(path=path):
                self.assertEqual(snapshot.classify_path(path), expected)


class ArgumentsTest(unittest.TestCase):
    """Argument parsing, the window and refusals."""

    def test_explicit_now_makes_the_window_deterministic(self) -> None:
        """Two calls with one `--now` give equal bounds; one day spans a day.

        Scenario: snapshot/refuse/unit/positive
        """
        argv = ["--out", "out.db", "--now", "2026-01-01T00:00:00Z", "--days", "1"]
        first, second = snapshot.parse_args(argv), snapshot.parse_args(argv)
        self.assertEqual(first, second)
        window = snapshot.window_bounds(first.now_ms, first.days)
        self.assertEqual(window.end_ms - window.start_ms, 86_400_000)
        self.assertEqual(window, snapshot.window_bounds(second.now_ms, second.days))

    def test_bad_arguments_are_refused(self) -> None:
        """Each invalid argument raises a refusal with its reason.

        Scenario: snapshot/refuse/unit/negative
        """
        cases = (
            (["--out", "out.db", "--days", "0"], "positive"),
            (["--out", "out.db", "--days", "x"], "integer"),
            (["--out", "out.db", "--days", "8"], "maximum of 7"),
            (["--out", "out.db", "--now", "not-a-date"], "ISO-8601"),
            (["--out", "out.db", "--unknown", "1"], "unknown argument"),
        )
        for argv, reason in cases:
            with self.subTest(argv=argv), self.assertRaises(snapshot.Refusal) as caught:
                snapshot.parse_args(list(argv))
            self.assertIn(reason, str(caught.exception))

    def test_writing_to_an_existing_path_is_refused(self) -> None:
        """The exclusive create maps to the same refusal without touching the file.

        The path is this test file itself, so unlink is mocked: a mutant that
        lets the open succeed would otherwise delete this file in the copy.
        """
        existing = Path(__file__).resolve()
        empty = snapshot.Snapshot(WINDOW, [], [], [], [], [], [], 0, 0)
        with (
            mock.patch.object(Path, "unlink") as unlink,
            self.assertRaises(snapshot.Refusal) as caught,
        ):
            snapshot.write_snapshot(str(existing), empty)
        self.assertEqual(str(caught.exception), f"output {existing} already exists")
        unlink.assert_not_called()

    def test_failed_write_removes_created_file_and_reraises(self) -> None:
        """A failure after the exclusive create unlinks only the new file and re-raises.

        Scenario: snapshot/create/unit/negative
        """
        existing = Path(__file__).resolve()
        empty = snapshot.Snapshot(WINDOW, [], [], [], [], [], [], 0, 0)
        fake_target = _FakeTarget()
        boom = RuntimeError("boom")
        with (
            mock.patch.object(snapshot, "Path", return_value=fake_target),
            mock.patch.object(os, "open", return_value=7),
            mock.patch.object(os, "close"),
            mock.patch.object(snapshot, "_write_tables", side_effect=boom),
            self.assertRaises(RuntimeError) as caught,
        ):
            snapshot.write_snapshot(str(existing), empty)
        self.assertIs(caught.exception, boom)
        self.assertEqual(fake_target.unlinked, 1)


class _FakeTarget:
    """A typed output path that counts unlink calls."""

    def __init__(self) -> None:
        self.unlinked = 0

    def unlink(self) -> None:
        """Record that the failed write removed its new file."""
        self.unlinked += 1


class RedactTest(unittest.TestCase):
    """Home paths and the named secret patterns."""

    def test_home_path_and_secrets_are_replaced(self) -> None:
        """Home paths become `~` and each named kind becomes its placeholder.

        Scenario: snapshot/redact/unit/positive
        """
        secrets = (
            ("aws_access_key", "AKIAIOSFODNN7EXAMPLE"),
            ("github_token", "ghp_" + "a" * 36),
            ("github_token", "github_pat_" + "b" * 22),
            ("openai_key", "sk-" + "c" * 16),
            ("slack_token", "xoxb-" + "d" * 10),
            ("bearer", "Bearer " + "e" * 8),
            ("private_key", "-----BEGIN RSA " + "PRIVATE KEY-----"),
        )
        home = {"HOME": "/Users/mavasbel"}
        with mock.patch.dict("os.environ", home):
            self.assertEqual(snapshot.redact("/Users/mavasbel/x"), "~/x")
            self.assertEqual(snapshot.redact("echo /Users/mavasbel/x"), "echo ~/x")
            for kind, secret in secrets:
                with self.subTest(kind=kind):
                    self.assertEqual(
                        snapshot.redact(f"a {secret} b"),
                        f"a [redacted: {kind}] b",
                    )
            self.assertEqual(
                snapshot.redact("nothing secret here"), "nothing secret here"
            )

    def test_secret_only_text_keeps_a_placeholder(self) -> None:
        """A text that is only a secret becomes its placeholder.

        Scenario: snapshot/redact/unit/negative
        """
        secrets = (
            ("aws_access_key", "AKIAIOSFODNN7EXAMPLE"),
            ("github_token", "ghp_" + "a" * 36),
            ("openai_key", "sk-" + "c" * 16),
            ("slack_token", "xoxp-" + "d" * 10),
            ("bearer", "Bearer " + "e" * 8),
            ("private_key", "-----BEGIN PRIVATE KEY-----"),
        )
        for kind, secret in secrets:
            with self.subTest(kind=kind):
                self.assertEqual(snapshot.redact(secret), f"[redacted: {kind}]")


class EdgeBehaviourTest(unittest.TestCase):
    """One test per mutant-prone branch of the snapshot script."""

    def test_numeric_helpers_and_snapshot_defaults(self) -> None:
        """Helpers default to zero/empty and a snapshot starts with zero source values.

        Scenario: snapshot/create/unit/positive
        """
        empty = snapshot.Snapshot(WINDOW, [], [], [], [], [], [], 0, 0)
        self.assertEqual(
            (empty.days, empty.source_path, empty.source_bytes, empty.source_mtime_ns),
            (7, "", 0, 0),
        )
        self.assertEqual(snapshot._integer("x"), 0)
        self.assertEqual(snapshot._integer(5), 5)
        self.assertEqual(snapshot._number("x"), 0.0)
        self.assertEqual(snapshot._number(3), 3.0)
        self.assertEqual(snapshot._number(2.5), 2.5)
        self.assertEqual(snapshot._text(3), "")

    def test_session_columns_and_redaction(self) -> None:
        """Every session column lands in its field; home paths redact; bad numbers zero.

        Scenario: snapshot/redact/unit/positive
        """
        database = connection()
        insert = "insert into session_v2 values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
        database.execute(
            insert,
            (
                "ses_a",
                "parent",
                "slugv",
                "title /Users/mavasbel/t",
                "/Users/mavasbel/d",
                "agentv",
                "modelv",
                0.25,
                11,
                22,
                33,
                44,
                55,
                1000,
                2000,
            ),
        )
        database.execute(
            insert,
            ("ses_b", None, "", "", "", "", "", "bad", "x", 2, 3, 4, 5, 3000, 4000),
        )
        with mock.patch.dict("os.environ", HOME_ENV):
            sessions = snapshot.read_window(database, WINDOW).sessions
        expected = [
            snapshot.SessionRow(
                "ses_b", None, "", "", "", "", "", 3000, 4000, 0.0, 0, 2, 3, 4, 5
            ),
            snapshot.SessionRow(
                "ses_a",
                "parent",
                "slugv",
                "title ~/t",
                "~/d",
                "agentv",
                "modelv",
                1000,
                2000,
                0.25,
                11,
                22,
                33,
                44,
                55,
            ),
        ]
        self.assertEqual(sessions, expected)

    def test_message_columns_error_codes_and_malformed_row(self) -> None:
        """Message fields, error name or text and a malformed row map exactly.

        Scenario: snapshot/create/unit/negative
        """
        database = connection()
        add_session(database, "ses_cols", 1000)
        statement = "insert into session_message values (?,?,?,?,?,?,?)"
        database.execute(
            statement,
            (
                "msg_dict",
                "ses_cols",
                "assistant",
                9,
                500,
                500,
                dump({"text": "in /Users/mavasbel/x", "error": {"name": "Abort"}}),
            ),
        )
        database.execute(
            statement,
            (
                "msg_text",
                "ses_cols",
                "assistant",
                10,
                500,
                500,
                dump({"text": "plain", "error": "boom"}),
            ),
        )
        database.execute(
            statement,
            (
                "msg_bad",
                "ses_cols",
                "user",
                7,
                500,
                500,
                "{not json",
            ),
        )
        with mock.patch.dict("os.environ", HOME_ENV):
            result = snapshot.read_window(database, WINDOW)
        expected = [
            snapshot.MessageRow(
                "msg_text", "ses_cols", 10, "assistant", 500, "plain", "boom"
            ),
            snapshot.MessageRow(
                "msg_dict", "ses_cols", 9, "assistant", 500, "in ~/x", "Abort"
            ),
            snapshot.MessageRow(
                "msg_bad", "ses_cols", 7, "user", 500, "[unparsable]", None
            ),
        ]
        self.assertEqual(result.messages, expected)
        self.assertEqual(result.unparsable, 1)

    def test_parse_now_z_naive_offset_and_refusal(self) -> None:
        """Z, naive and offset forms give the same instant; a bad value is a refusal.

        Scenario: snapshot/refuse/unit/negative
        """
        absolute = 1_767_225_600_000
        self.assertEqual(snapshot._parse_now("2026-01-01T00:00:00Z"), absolute)
        self.assertEqual(snapshot._parse_now("2026-01-01T00:00:00"), absolute)
        self.assertEqual(snapshot._parse_now("2026-01-01T02:00:00+02:00"), absolute)
        with self.assertRaises(snapshot.Refusal) as caught:
            snapshot._parse_now("nope")
        self.assertIn("ISO-8601", str(caught.exception))

    def test_parse_args_boundaries_and_long_argument_list(self) -> None:
        """Day limits, missing values and a list longer than the small-int cache behave.

        Scenario: snapshot/refuse/unit/negative
        """
        seven = snapshot.parse_args(["--out", "o", "--days", "7"])
        self.assertEqual(seven.days, 7)
        with self.assertRaises(snapshot.Refusal) as caught:
            snapshot.parse_args(["--out", "o", "--days", "-1"])
        self.assertIn("positive", str(caught.exception))
        with self.assertRaises(snapshot.Refusal) as caught:
            snapshot.parse_args(["--out"])
        self.assertIn("requires a value", str(caught.exception))
        long_valid = snapshot.parse_args(["--days", "1"] * 128 + ["--out", "x"])
        self.assertEqual((long_valid.out, long_valid.days), ("x", 1))
        with self.assertRaises(snapshot.Refusal) as caught:
            snapshot.parse_args(["--days", "1"] * 128 + ["--out"])
        self.assertIn("requires a value", str(caught.exception))
        before = int(time.time() * 1000)
        parsed = snapshot.parse_args(["--out", "o", "--days", "1"])
        after = int(time.time() * 1000)
        self.assertLessEqual(before - 1000, parsed.now_ms)
        self.assertLessEqual(parsed.now_ms, after + 1000)

    def test_window_bounds_exact_start(self) -> None:
        """One day before a fixed instant is an exact span of DAY_MS.

        Scenario: snapshot/create/unit/positive
        """
        window = snapshot.window_bounds(1_766_000_000_000, 1)
        expected = snapshot.Window(1_765_913_600_000, 1_766_000_000_000)
        self.assertEqual(window, expected)

    def test_bounded_length_limit(self) -> None:
        """A length at the limit stays; one over is cut with a one-character ellipsis.

        Scenario: snapshot/redact/unit/negative
        """
        exact = "a" * 300
        self.assertEqual(snapshot._bounded(exact, 300), exact)
        self.assertEqual(snapshot._bounded("a" * 299, 300), "a" * 299)
        self.assertEqual(snapshot._bounded("a" * 301, 300), "a" * 299 + "…")

    def test_output_and_bound_limits_are_exact_design_constants(self) -> None:
        """The three bounds have the designed numeric values at their boundaries.

        Scenario: snapshot/redact/unit/negative
        """
        self.assertEqual(snapshot.TEXT_LIMIT, 2000)
        self.assertEqual(snapshot.TOOL_LIMIT, 300)
        self.assertEqual(snapshot.OVERSIZED_BYTES, 2_097_152)
        self.assertEqual(snapshot._bounded("a" * 2000, snapshot.TEXT_LIMIT), "a" * 2000)
        self.assertEqual(
            snapshot._bounded("a" * 2001, snapshot.TEXT_LIMIT), "a" * 1999 + "…"
        )

    def test_summarize_tool_branches(self) -> None:
        """Each tool name selects its argument; other tools dump sorted JSON.

        Scenario: snapshot/create/unit/positive
        """
        shell = "".join(["sh", "ell"])
        grep = "".join(["gr", "ep"])
        upload = "".join(["up", "load"])
        alpha = "".join(["al", "pha"])
        read = "".join(["re", "ad"])
        cases: tuple[tuple[tuple[str, dict[str, object]], str], ...] = (
            ((shell, {"command": "echo hi"}), "shell: echo hi"),
            ((read, {"path": "/p"}), "read: /p"),
            (("write", {"path": "/p"}), "write: /p"),
            (("edit", {"path": "/p"}), "edit: /p"),
            ((grep, {"pattern": "pat"}), "grep: pat"),
            ((upload, {"pattern": "p"}), 'upload: {"pattern": "p"}'),
            ((alpha, {"pattern": "p"}), 'alpha: {"pattern": "p"}'),
            (("other", {"b": "é", "a": 2}), 'other: {"a": 2, "b": "é"}'),
            ((read, {}), "read"),
            ((read, {"path": ""}), "read"),
        )
        for (name, payload), expected in cases:
            with self.subTest(name=name, payload=payload):
                self.assertEqual(snapshot.summarize_tool(name, payload), expected)

    def test_tool_parts_status_and_oversize_boundary(self) -> None:
        """Status, name fallback, the exact 2 MiB boundary and non-ASCII length count.

        Scenario: snapshot/redact/unit/negative
        """
        data: dict[str, object] = {
            "tool": "read",
            "state": {"status": "completed", "input": {"path": "/x"}},
        }
        self.assertEqual(snapshot._tool_parts(data), ("read", "completed", "read: /x"))
        named: dict[str, object] = {
            "name": "grep",
            "state": {"status": "running", "input": {"pattern": "p"}},
        }
        self.assertEqual(
            snapshot._tool_parts(named),
            ("grep", "running", "grep: p"),
        )
        no_status: dict[str, object] = {
            "tool": "read",
            "state": {"input": {"path": "/x"}},
        }
        self.assertEqual(
            snapshot._tool_parts(no_status),
            ("read", None, "read: /x"),
        )
        empty_input: dict[str, object] = {"command": ""}
        prefix = len(json.dumps(empty_input, ensure_ascii=False, sort_keys=True))
        exact = snapshot.OVERSIZED_BYTES - prefix
        boundary_input: dict[str, object] = {"command": "x" * exact}
        boundary: dict[str, object] = {
            "tool": "shell",
            "state": {"status": "completed", "input": boundary_input},
        }
        encoded = json.dumps(
            boundary_input,
            ensure_ascii=False,
            sort_keys=True,
        )
        self.assertEqual(len(encoded), snapshot.OVERSIZED_BYTES)
        self.assertEqual(snapshot._tool_parts(boundary)[2], "[oversized]")
        just_under: dict[str, object] = {
            "tool": "shell",
            "state": {"status": "completed", "input": {"command": "x" * (exact - 1)}},
        }
        text = snapshot._tool_parts(just_under)[2]
        self.assertNotEqual(text, "[oversized]")
        self.assertEqual(len(text), snapshot.TOOL_LIMIT)
        self.assertTrue(text.endswith("…"))
        wide: dict[str, object] = {"command": "é" * 349_526}
        self.assertLess(
            len(json.dumps(wide, ensure_ascii=False, sort_keys=True)),
            snapshot.OVERSIZED_BYTES,
        )
        self.assertGreaterEqual(
            len(json.dumps(wide, ensure_ascii=True, sort_keys=True)),
            snapshot.OVERSIZED_BYTES,
        )
        wide_part: dict[str, object] = {
            "tool": "shell",
            "state": {"status": "completed", "input": wide},
        }
        self.assertNotEqual(snapshot._tool_parts(wide_part)[2], "[oversized]")

    def test_part_values_tool_and_text(self) -> None:
        """A tool part and a text part take their fields; oversized is exact equality.

        Scenario: snapshot/create/unit/positive
        """
        tool: dict[str, object] = {
            "type": "tool",
            "tool": "shell",
            "state": {"status": "completed", "input": {"command": "echo hi"}},
        }
        self.assertEqual(
            snapshot._part_values(tool, "tool"),
            ("shell", "completed", "shell: echo hi", False),
        )
        plain: dict[str, object] = {"type": "text", "text": "plain"}
        self.assertEqual(
            snapshot._part_values(plain, "text"),
            (None, None, "plain", False),
        )
        empty_name: dict[str, object] = {
            "type": "tool",
            "tool": "",
            "state": {"input": {"x": 1}},
        }
        self.assertEqual(
            snapshot._part_values(empty_name, "tool"),
            (None, None, ': {"x": 1}', False),
        )
        fake_text = "".join(["[over", "sized]"])
        with mock.patch.object(
            snapshot, "_tool_parts", return_value=("read", "completed", fake_text)
        ):
            self.assertEqual(
                snapshot._part_values(tool, "tool"),
                ("read", "completed", fake_text, True),
            )
        for kind in ("text", "tool", "z"):
            with self.subTest(kind=kind):
                self.assertEqual(
                    snapshot._part_values(tool, kind)[0],
                    "shell" if kind == "tool" else None,
                )

    def test_part_rows_ordinals_and_default_time(self) -> None:
        """Old-format items expand in order and default to the message time.

        Scenario: snapshot/create/unit/positive
        """
        items: list[dict[str, object]] = [
            {"type": "text", "text": "t"},
            {"type": "reasoning", "text": "r", "time": 777},
        ]
        rows = snapshot.part_rows("m1", "s1", 555, items)
        expected = [
            snapshot.PartRow("m1", "s1", 0, "text", None, None, "t", 555),
            snapshot.PartRow("m1", "s1", 1, "reasoning", None, None, "r", 777),
        ]
        self.assertEqual(rows, expected)

    def test_new_parts_rows_and_malformed_continue(self) -> None:
        """New parts keep every column; malformed rows are marked and the loop goes on.

        Scenario: snapshot/create/unit/negative
        """
        database = connection()
        add_session(database, "s-1", 1000)
        insert = "insert into session_part values (?,?,?,?,?,?,?,?)"
        database.execute(
            insert,
            (
                "m-1",
                "s-1",
                3,
                "tool",
                None,
                777,
                777,
                dump(
                    {
                        "type": "tool",
                        "tool": "read",
                        "state": {"status": "completed", "input": {"path": "/x"}},
                    }
                ),
            ),
        )
        database.execute(insert, ("m-2", "s-1", 5, "text", None, 888, 888, "{bad"))
        database.execute(
            insert,
            (
                "m-3",
                "s-1",
                7,
                "text",
                None,
                999,
                999,
                dump({"type": "text", "text": "after"}),
            ),
        )
        result = snapshot.read_window(database, WINDOW)
        expected = [
            snapshot.PartRow(
                "m-1", "s-1", 3, "tool", "read", "completed", "read: /x", 777
            ),
            snapshot.PartRow("m-2", "s-1", 5, "text", None, None, "[unparsable]", 888),
            snapshot.PartRow("m-3", "s-1", 7, "text", None, None, "after", 999),
        ]
        self.assertEqual(result.parts, expected)
        self.assertEqual(result.unparsable, 1)
        self.assertEqual(result.oversized, 0)

    def test_old_parts_and_artifacts_with_new_parts_present(self) -> None:
        """Old content expands only without new parts; only tool paths attribute.

        Scenario: snapshot/create/unit/positive
        """
        database = connection()
        add_session(database, "s-1", 1000)
        skill = "/repo/opencode/skills/coding-knowledge/SKILL.md"
        template = "/repo/opencode/skills/coding-diagrams/assets/templates/x.drawio"
        dynamic_tool = "".join(["to", "ol"])
        upload = "".join(["up", "load"])
        statement = "insert into session_message values (?,?,?,?,?,?,?)"
        database.execute(
            statement,
            (
                "m_a",
                "s-1",
                "assistant",
                1,
                500,
                500,
                dump(
                    {
                        "text": "msg",
                        "content": [{"type": "text", "text": "dup", "time": 500}],
                    }
                ),
            ),
        )
        database.execute(
            statement,
            (
                "m_b",
                "s-1",
                "assistant",
                0,
                500,
                500,
                dump(
                    {
                        "content": [
                            {"type": "text", "text": "old text", "time": 501},
                            {
                                "type": dynamic_tool,
                                "name": "read",
                                "state": {
                                    "status": "completed",
                                    "path": skill,
                                    "input": {"path": "/x"},
                                },
                                "time": 502,
                            },
                            {
                                "type": "text",
                                "state": {"path": template},
                                "time": 503,
                            },
                            {
                                "type": upload,
                                "name": "read",
                                "state": {"status": "completed", "path": template},
                                "time": 504,
                            },
                        ]
                    }
                ),
            ),
        )
        database.execute(
            "insert into session_part values (?,?,?,?,?,?,?,?)",
            (
                "m_a",
                "s-1",
                0,
                "text",
                None,
                500,
                500,
                dump({"type": "text", "text": "fresh"}),
            ),
        )
        result = snapshot.read_window(database, WINDOW)
        expected = [
            snapshot.PartRow("m_a", "s-1", 0, "text", None, None, "fresh", 500),
            snapshot.PartRow("m_b", "s-1", 0, "text", None, None, "old text", 501),
            snapshot.PartRow(
                "m_b", "s-1", 1, "tool", "read", "completed", "read: /x", 502
            ),
            snapshot.PartRow("m_b", "s-1", 2, "text", None, None, "", 503),
            snapshot.PartRow("m_b", "s-1", 3, upload, None, None, "", 504),
        ]
        self.assertEqual(result.parts, expected)
        expected_artifacts: list[snapshot.ArtifactRow] = [
            snapshot.ArtifactRow("s-1", "m_b", "skill", "coding-knowledge")
        ]
        self.assertEqual(result.artifacts, expected_artifacts)

    def test_new_part_artifacts_skip_malformed_data_and_keep_later_rows(self) -> None:
        """Malformed part data is skipped and a later tool path still attributes.

        Scenario: snapshot/create/unit/negative
        """
        database = connection()
        add_session(database, "ses_art", 1000)
        insert = "insert into session_part values (?,?,?,?,?,?,?,?)"
        database.execute(
            insert, ("msg_0_bad", "ses_art", 0, "tool", None, 500, 500, "{bad")
        )
        valid: dict[str, object] = {
            "type": "tool",
            "tool": "read",
            "state": {
                "status": "completed",
                "input": {"path": "/repo/opencode/skills/coding-diagrams/SKILL.md"},
            },
        }
        database.execute(
            insert, ("msg_1_art", "ses_art", 1, "tool", None, 500, 500, dump(valid))
        )
        result = snapshot.read_window(database, WINDOW)
        expected_artifacts: list[snapshot.ArtifactRow] = [
            snapshot.ArtifactRow("ses_art", "msg_1_art", "skill", "coding-diagrams")
        ]
        self.assertEqual(result.artifacts, expected_artifacts)

    def test_instruction_rows_malformed_continue_and_rules(self) -> None:
        """Malformed instruction values count; the next row stays; rules use core text.

        Scenario: snapshot/create/unit/negative
        """
        database = connection()
        add_session(database, "s-1", 1000)
        state_insert = "insert into instruction_state values (?,?,?)"
        database.execute(state_insert, ("s-1", "{}", "{bad"))
        values: dict[str, object] = {
            "zeta": "hz",
            "core/instructions": "hcore",
            "alpha": "ha",
        }
        database.execute(state_insert, ("s-1", "{}", dump(values)))
        blob_insert = "insert into instruction_blob values (?,?)"
        database.execute(blob_insert, ("hcore", "Always run from /Users/mavasbel/Dev."))
        database.execute(blob_insert, ("hz", "other blob"))
        database.execute(blob_insert, ("", "empty hash blob"))
        with mock.patch.dict("os.environ", HOME_ENV):
            result = snapshot.read_window(database, WINDOW)
        expected_instructions: list[snapshot.InstructionRow] = [
            snapshot.InstructionRow("s-1", "alpha", "ha"),
            snapshot.InstructionRow("s-1", "core/instructions", "hcore"),
            snapshot.InstructionRow("s-1", "zeta", "hz"),
        ]
        self.assertEqual(result.instructions, expected_instructions)
        self.assertEqual(result.unparsable, 1)
        expected_rules: list[snapshot.RuleRow] = [
            snapshot.RuleRow("hcore", "Always run from ~/Dev.")
        ]
        self.assertEqual(result.rules, expected_rules)

    def test_rules_filter_by_key_and_nonempty_hash(self) -> None:
        """Only the core/instructions key with a non-empty hash loads a rule.

        Scenario: snapshot/create/unit/negative
        """
        database = connection()
        insert = "insert into instruction_blob values (?,?)"
        database.execute(insert, ("h1", "blob one"))
        database.execute(insert, ("", "empty hash blob"))
        cases: tuple[tuple[snapshot.InstructionRow, list[snapshot.RuleRow]], ...] = (
            (
                snapshot.InstructionRow("s", "core/instructions", "h1"),
                [snapshot.RuleRow("h1", "blob one")],
            ),
            (snapshot.InstructionRow("s", "a", "h1"), []),
            (snapshot.InstructionRow("s", "z", "h1"), []),
            (snapshot.InstructionRow("s", "core/instructions", ""), []),
            (snapshot.InstructionRow("s", "core/instructions", "missing"), []),
        )
        for row, expected in cases:
            with self.subTest(row=row):
                self.assertEqual(snapshot._read_rules(database, [row]), expected)

    def test_unparsable_and_oversized_totals_sum_both_sources(self) -> None:
        """Totals add message, part, instruction and old-format counts exactly.

        Scenario: snapshot/create/unit/negative
        """
        database = connection()
        add_session(database, "s-1", 1000)
        message_insert = "insert into session_message values (?,?,?,?,?,?,?)"
        for index in range(2):
            database.execute(
                message_insert,
                (f"msg_bad_{index}", "s-1", "assistant", index, 500, 500, "{bad"),
            )
        state_insert = "insert into instruction_state values (?,?,?)"
        for index in range(2):
            database.execute(state_insert, ("s-1", "{}", f"{{bad{index}"))
        oversized_command: dict[str, object] = {
            "tool": "shell",
            "state": {
                "status": "completed",
                "input": {"command": "x" * snapshot.OVERSIZED_BYTES},
            },
        }
        part_insert = "insert into session_part values (?,?,?,?,?,?,?,?)"
        for index in range(3):
            database.execute(
                part_insert,
                (
                    f"msg_big_{index}",
                    "s-1",
                    index,
                    "tool",
                    None,
                    500,
                    500,
                    dump(oversized_command),
                ),
            )
        old_item = {
            "type": "tool",
            "name": "shell",
            "state": {
                "status": "completed",
                "input": {"command": "x" * snapshot.OVERSIZED_BYTES},
            },
            "time": 500,
        }
        database.execute(
            message_insert,
            (
                "msg_old",
                "s-1",
                "assistant",
                9,
                500,
                500,
                dump({"content": [old_item]}),
            ),
        )
        result = snapshot.read_window(database, WINDOW)
        self.assertEqual(result.unparsable, 4)
        self.assertEqual(result.oversized, 4)


class ReverseOrderTest(unittest.TestCase):
    """Latest activity and messages come first; `--session` narrows the source."""

    def test_latest_updated_sessions_messages_and_parts_are_first(self) -> None:
        """Sessions sort by update time, messages by descending seq, parts ascend.

        Scenario: snapshot/create/unit/positive
        """
        database = connection()
        add_session(database, "ses_old", 1_000)
        database.execute(
            "update session_v2 set time_updated = 4_000 where id = 'ses_old'"
        )
        add_session(database, "ses_new", 2_000)
        database.execute(
            "update session_v2 set time_updated = 9_000 where id = 'ses_new'"
        )
        add_session(database, "ses_tie", 3_000)
        database.execute(
            "update session_v2 set time_updated = 4_000 where id = 'ses_tie'"
        )
        add_message(database, "msg_low", "ses_new", "assistant", {"text": "low"})
        database.execute(
            "update session_message set seq = 1, time_updated = 9_000"
            " where id = 'msg_low'"
        )
        add_message(database, "msg_high", "ses_new", "assistant", {"text": "high"})
        database.execute(
            "update session_message set seq = 2, time_updated = 9_000"
            " where id = 'msg_high'"
        )
        add_part(
            database, "msg_high", "ses_new", 0, "text", {"type": "text", "text": "a"}
        )
        add_part(
            database, "msg_high", "ses_new", 1, "text", {"type": "text", "text": "b"}
        )
        result = snapshot.read_window(database, WINDOW)
        session_ids = [row.id for row in result.sessions]
        message_ids = [row.id for row in result.messages]
        part_ids = [(row.message_id, row.ordinal) for row in result.parts]
        expected_sessions = ["ses_new", "ses_tie", "ses_old"]
        expected_messages = ["msg_high", "msg_low"]
        expected_parts = [("msg_high", 0), ("msg_high", 1)]
        self.assertEqual(session_ids, expected_sessions)
        self.assertEqual(message_ids, expected_messages)
        self.assertEqual(part_ids, expected_parts)

    def test_orphan_part_sorts_between_known_messages(self) -> None:
        """An orphan part ranks after the first message and before the second.

        Scenario: snapshot/create/unit/positive
        """
        database = connection()
        add_session(database, "ses_order", 1_000)
        add_message(database, "msg_a", "ses_order", "assistant", {"text": "a"})
        database.execute(
            "update session_message set seq = 2, time_updated = 1_000"
            " where id = 'msg_a'"
        )
        add_message(database, "msg_b", "ses_order", "assistant", {"text": "b"})
        database.execute(
            "update session_message set seq = 1, time_updated = 1_000"
            " where id = 'msg_b'"
        )
        add_part(
            database, "msg_a", "ses_order", 0, "text", {"type": "text", "text": "a"}
        )
        add_part(
            database, "msg_b", "ses_order", 0, "text", {"type": "text", "text": "b"}
        )
        orphan = "insert into session_part values (?,?,?,?,?,?,?,?)"
        database.execute(
            orphan,
            (
                "msg_z",
                "ses_order",
                0,
                "text",
                None,
                1_000,
                1_000,
                dump({"type": "text", "text": "z"}),
            ),
        )
        result = snapshot.read_window(database, WINDOW)
        part_ids = [row.message_id for row in result.parts]
        expected_parts = ["msg_a", "msg_z", "msg_b"]
        self.assertEqual(part_ids, expected_parts)

    def test_session_option_returns_only_that_updated_session(self) -> None:
        """A named session excludes other sessions and an inactive target is empty.

        Scenario: snapshot/create/unit/positive
        """
        database = connection()
        add_session(database, "ses_keep", 1_000)
        database.execute(
            "update session_v2 set time_updated = 5_000 where id = 'ses_keep'"
        )
        add_session(database, "ses_drop", 2_000)
        database.execute(
            "update session_v2 set time_updated = 5_000 where id = 'ses_drop'"
        )
        add_message(database, "msg_keep", "ses_keep", "assistant", {"text": "keep"})
        add_message(database, "msg_drop", "ses_drop", "assistant", {"text": "drop"})
        result = snapshot.read_window(database, WINDOW, "ses_keep")
        session_ids = [row.id for row in result.sessions]
        message_ids = [row.id for row in result.messages]
        expected_sessions = ["ses_keep"]
        expected_messages = ["msg_keep"]
        self.assertEqual(session_ids, expected_sessions)
        self.assertEqual(message_ids, expected_messages)
        stale = snapshot.read_window(database, snapshot.Window(0, 4_000), "ses_keep")
        self.assertEqual((stale.sessions, stale.messages), ([], []))

    def test_session_argument_parsing_and_blank_refusal(self) -> None:
        """`--session` is optional, retained in options, and an empty id refuses.

        Scenario: snapshot/refuse/unit/negative
        """
        parsed = snapshot.parse_args(["--out", "o", "--session", "ses_target"])
        self.assertEqual(parsed.session, "ses_target")
        self.assertIsNone(snapshot.parse_args(["--out", "o"]).session)
        with self.assertRaises(snapshot.Refusal) as caught:
            snapshot.parse_args(["--out", "o", "--session", "   "])
        self.assertIn("non-empty", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
