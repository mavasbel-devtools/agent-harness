# ruff: noqa: CPY001, PT009, FLY002
# No copyright-header policy exists (pyproject.toml, CPY001 note); PT009 asks
# for pytest idioms while this project writes unittest cases. FLY002: the entry
# guard test builds an equal, non-interned __main__ string at run time.
"""Component tests of the snapshot script over a fixture source database.

Every case drives `main(argv)` in process, with a source built by
`tests/fixtures/retrospective/make_source.py` and an output under a temporary
directory inside this test file's own directory.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import re
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, cast
from unittest import mock

from tests.fixtures.retrospective import make_source

if TYPE_CHECKING:
    from collections.abc import Iterator

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "opencode/skills/workflow-retrospective/scripts"
# The script is installed from its skill folder: never write bytecode there.
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))

import snapshot  # noqa: E402 - the script directory is not a package

NOW = datetime.fromtimestamp(make_source.NOW_MS / 1000, tz=timezone.utc)
OUTPUT_TABLES = {
    "meta",
    "session",
    "message",
    "part",
    "artifact_use",
    "instruction",
    "rule",
}
COUNTS = {
    "session": ("rows_session", "select count(*) from session"),
    "message": ("rows_message", "select count(*) from message"),
    "part": ("rows_part", "select count(*) from part"),
    "artifact_use": ("rows_artifact_use", "select count(*) from artifact_use"),
    "instruction": ("rows_instruction", "select count(*) from instruction"),
    "rule": ("rows_rule", "select count(*) from rule"),
}
HOME_COUNTS = {
    "message": "select count(*) from message where instr(text, ?) > 0",
    "part": "select count(*) from part where instr(text, ?) > 0",
    "rule": "select count(*) from rule where instr(text, ?) > 0",
}
SECRET_COUNTS = {
    "message": "select count(*) from message where text regexp ?",
    "part": "select count(*) from part where text regexp ?",
    "rule": "select count(*) from rule where text regexp ?",
}
TABLE_READ = re.compile(r"\b(?:from|join)\s+([A-Za-z_][A-Za-z0-9_]*)", re.IGNORECASE)
TABLE_PRAGMA = re.compile(
    r"\bpragma\s+table_info\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)", re.IGNORECASE
)


def rows(
    connection: sqlite3.Connection,
    statement: str,
    parameters: tuple[object, ...] = (),
) -> list[tuple[object, ...]]:
    """Return every row of one literal statement as plain tuples."""
    cursor = connection.execute(statement, parameters)
    return cast("list[tuple[object, ...]]", cursor.fetchall())


def count(
    connection: sqlite3.Connection,
    statement: str,
    parameters: tuple[object, ...] = (),
) -> int:
    """Return the first column of one count statement."""
    found = rows(connection, statement, parameters)
    return integer(found[0][0]) if found else 0


def integer(value: object) -> int:
    """Return `value` when it is an integer, else zero."""
    return value if isinstance(value, int) else 0


def text(value: object) -> str:
    """Return `value` when it is a string, else the empty string."""
    return value if isinstance(value, str) else ""


def meta_rows(connection: sqlite3.Connection) -> dict[str, str]:
    """Return the output's `meta` table as a mapping."""
    return {
        text(row[0]): text(row[1])
        for row in rows(connection, "select key, value from meta")
    }


def referenced_tables(statements: list[str]) -> set[str]:
    """Return every table name the recorded statements read from."""
    found: set[str] = set()
    for statement in statements:
        found.update(match[1] for match in TABLE_READ.finditer(statement))
        found.update(match[1] for match in TABLE_PRAGMA.finditer(statement))
    return found


def regexp(pattern: str, value: str | None) -> int:
    """Answer SQLite's `regexp` operator with Python's search."""
    if value is None:
        return 0
    return int(re.search(pattern, value) is not None)


@contextlib.contextmanager
def recorded_source_statements() -> Iterator[list[str]]:
    """Record every statement the run executes against its read-only source."""
    statements: list[str] = []
    connect = sqlite3.connect

    def traced(database: str, *, uri: bool = False) -> sqlite3.Connection:
        connection = connect(database, uri=uri)
        # Only the source is opened with `uri=True`; the output writer is not.
        if uri:
            connection.set_trace_callback(statements.append)
        return connection

    with mock.patch.object(sqlite3, "connect", traced):
        yield statements


class SnapshotComponentTests(unittest.TestCase):
    """The whole script over a fixture source and a file output."""

    def setUp(self) -> None:
        """Build one fixture source and one free output path."""
        self.directory = tempfile.TemporaryDirectory(
            prefix="snapshot-component-", dir=str(Path(__file__).resolve().parent)
        )
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.source = make_source.build(self.root / "source.db")
        self.output = self.root / "snapshot.db"

    def run_snapshot(
        self,
        source: Path | None = None,
        output: Path | None = None,
        now: datetime | None = None,
    ) -> tuple[int, str, str]:
        """Run `main` over the fixture; return exit code, stdout and stderr."""
        argv = [
            "--source",
            str(self.source if source is None else source),
            "--out",
            str(self.output if output is None else output),
            "--now",
            (NOW if now is None else now).isoformat(),
            "--days",
            "1",
        ]
        stdout, stderr = io.StringIO(), io.StringIO()
        environment = {"HOME": make_source.HOME}
        with (
            mock.patch.dict("os.environ", environment),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            code = snapshot.main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def output_connection(self) -> sqlite3.Connection:
        """Open the written snapshot for reading and close it after the test."""
        connection = sqlite3.connect(self.output)
        self.addCleanup(connection.close)
        return connection

    def test_create_writes_every_table(self) -> None:
        """All seven tables exist and every `meta` count equals `count(*)`.

        Scenario: snapshot/create/component/positive
        """
        with recorded_source_statements() as statements:
            code, stdout, stderr = self.run_snapshot()
        self.assertEqual(code, 0, stderr)
        self.assertIn("snapshot ", stdout)
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)
        self.assertTrue(statements)
        outside = referenced_tables(statements) - set(snapshot.TABLES)
        self.assertFalse(outside)
        connection = self.output_connection()
        names = {
            text(row[0])
            for row in rows(
                connection, "select name from sqlite_master where type = 'table'"
            )
        }
        self.assertEqual(names, OUTPUT_TABLES)
        meta = meta_rows(connection)
        for table, (key, statement) in COUNTS.items():
            with self.subTest(table=table):
                self.assertEqual(int(meta[key]), count(connection, statement))

    def test_failing_insert_leaves_no_output(self) -> None:
        """A read-only output directory leaves no output and no temporary file.

        Scenario: snapshot/create/component/negative
        """
        blocked = self.root / "blocked"
        blocked.mkdir()
        output = blocked / "snapshot.db"
        blocked.chmod(0o500)
        try:
            code, stdout, stderr = self.run_snapshot(output=output)
        finally:
            blocked.chmod(0o700)
        self.assertEqual(code, 2, stderr)
        self.assertTrue(stderr.startswith("snapshot: "))
        self.assertEqual(stdout, "")
        self.assertFalse(output.exists())
        entries: list[Path] = list(blocked.iterdir())
        self.assertFalse(entries)

    def test_existing_output_is_refused_untouched(self) -> None:
        """An existing output exits 2 and keeps the same sha-256.

        Scenario: snapshot/refuse/component/positive
        """
        self.output.write_bytes(b"existing bytes")
        before = hashlib.sha256(self.output.read_bytes()).hexdigest()
        code, stdout, stderr = self.run_snapshot()
        after = hashlib.sha256(self.output.read_bytes()).hexdigest()
        self.assertEqual(code, 2)
        self.assertEqual(stdout, "")
        self.assertIn("already exists", stderr)
        self.assertEqual(before, after)

    def test_missing_table_is_refused_before_writing(self) -> None:
        """A source without `session_part` exits 2 naming the table.

        Scenario: snapshot/refuse/component/negative
        """
        source = make_source.build(self.root / "missing.db", omit="session_part")
        code, stdout, stderr = self.run_snapshot(source=source)
        self.assertEqual(code, 2)
        self.assertEqual(stdout, "")
        self.assertIn("source is missing table session_part", stderr)
        self.assertFalse(self.output.exists())

    def test_no_stored_text_holds_a_home_path_or_secret(self) -> None:
        """No message, part or rule text holds the home prefix or a secret.

        Scenario: snapshot/redact/component/positive
        """
        code, _, stderr = self.run_snapshot()
        self.assertEqual(code, 0, stderr)
        connection = self.output_connection()
        connection.create_function("regexp", 2, regexp)
        for table, statement in HOME_COUNTS.items():
            with self.subTest(table=table):
                self.assertEqual(count(connection, statement, (make_source.HOME,)), 0)
        for kind, pattern in snapshot.SECRETS:
            for table, statement in SECRET_COUNTS.items():
                with self.subTest(kind=kind, table=table):
                    self.assertEqual(
                        count(connection, statement, (pattern.pattern,)), 0
                    )
        messages = {
            text(row[0]) for row in rows(connection, "select text from message")
        }
        self.assertIn("working in ~/Dev", messages)
        rules = [text(row[0]) for row in rows(connection, "select text from rule")]
        expected: list[str] = ["Always run from ~/Dev."]
        self.assertEqual(rules, expected)

    def test_oversized_payload_is_bounded(self) -> None:
        """The 2 MiB tool payload stores `[oversized]` and `meta` counts it.

        Scenario: snapshot/redact/component/negative
        """
        code, _, stderr = self.run_snapshot()
        self.assertEqual(code, 0, stderr)
        connection = self.output_connection()
        self.assertEqual(int(meta_rows(connection)["rows_oversized"]), 1)
        texts = [
            text(row[0])
            for row in rows(connection, "select text from part where tool = 'shell'")
        ]
        self.assertEqual(texts.count("[oversized]"), 1)

    def test_malformed_part_json_is_marked(self) -> None:
        """A part whose `data` is not JSON stores `[unparsable]` and is counted.

        Scenario: snapshot/create/component/negative
        """
        code, _, stderr = self.run_snapshot()
        self.assertEqual(code, 0, stderr)
        connection = self.output_connection()
        planted = [
            text(row[0])
            for row in rows(
                connection,
                "select text from part where message_id = ? and ordinal = ?",
                (make_source.MALFORMED_MESSAGE, make_source.MALFORMED_ORDINAL),
            )
        ]
        expected: list[str] = ["[unparsable]"]
        self.assertEqual(planted, expected)
        meta = meta_rows(connection)
        self.assertEqual(int(meta["rows_unparsable"]), 1)
        self.assertEqual(
            count(connection, "select count(*) from part"), int(meta["rows_part"])
        )

    def test_empty_window_writes_zero_counts(self) -> None:
        """A window before every session exits 0 with every count zero.

        Scenario: snapshot/create/component/negative
        """
        code, _, stderr = self.run_snapshot(now=NOW - timedelta(days=2))
        self.assertEqual(code, 0, stderr)
        connection = self.output_connection()
        meta = meta_rows(connection)
        self.assertEqual(len(meta), 17)
        counters = sorted(key for key in meta if key.startswith("rows_"))
        self.assertEqual(len(counters), 8)
        for key in counters:
            with self.subTest(key=key):
                self.assertEqual(meta[key], "0")

    def test_artifact_use_rows_come_from_tool_paths(self) -> None:
        """`artifact_use` holds the skill, template and profile paths only.

        Scenario: snapshot/create/component/positive
        """
        code, _, stderr = self.run_snapshot()
        self.assertEqual(code, 0, stderr)
        connection = self.output_connection()
        found: set[tuple[str, str]] = {
            (text(row[0]), text(row[1]))
            for row in rows(connection, "select kind, name from artifact_use")
        }
        expected: set[tuple[str, str]] = {
            (kind, name) for kind, name in make_source.ARTIFACTS
        }
        self.assertEqual(found, expected)

    def test_corrupt_source_is_refused(self) -> None:
        """A source file that is not SQLite exits 2 with the source name in stderr.

        Scenario: snapshot/refuse/component/negative
        """
        corrupt = self.root / "corrupt.db"
        corrupt.write_bytes(b"not a sqlite database")
        code, stdout, stderr = self.run_snapshot(source=corrupt)
        self.assertEqual(code, 2)
        self.assertEqual(stdout, "")
        self.assertTrue(stderr.startswith("snapshot: source "))
        self.assertIn("file is not a database", stderr)

    def run_module(self, name: str, argv: list[str]) -> tuple[object, str, str]:
        """Execute the script source in a fresh namespace with `__name__` set."""
        script = SCRIPTS / "snapshot.py"
        namespace: dict[str, object] = {"__name__": name}
        stdout, stderr = io.StringIO(), io.StringIO()
        raised: object = None
        with (
            mock.patch.object(sys, "argv", argv),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            try:
                exec(  # noqa: S102 - runs the fixed script source under test
                    compile(script.read_text(encoding="utf-8"), str(script), "exec"),
                    namespace,
                )
            except SystemExit as error:
                raised = error.code
        return raised, stdout.getvalue(), stderr.getvalue()

    def test_script_entry_guard_and_argv_slice(self) -> None:
        """The guard needs __name__ equal to __main__; argv drops the script name.

        Scenario: snapshot/create/component/negative
        """
        code, _, stderr = self.run_module("__main__", ["snapshot.py"])
        self.assertEqual(code, 2)
        self.assertIn("missing required --out", stderr)
        equal = "".join(["__", "main__"])
        code, _, stderr = self.run_module(equal, ["snapshot.py"])
        self.assertEqual(code, 2)
        self.assertIn("missing required --out", stderr)
        code, stdout, stderr = self.run_module("__a__", ["snapshot.py"])
        self.assertIsNone(code)
        self.assertEqual((stdout, stderr), ("", ""))
        code, _, stderr = self.run_module("__main__", ["snapshot.py", "--bogus"])
        self.assertEqual(code, 2)
        self.assertIn("unknown argument --bogus", stderr)


if __name__ == "__main__":
    unittest.main()
