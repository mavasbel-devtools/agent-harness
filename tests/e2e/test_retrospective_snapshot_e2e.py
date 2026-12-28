# ruff: noqa: CPY001, PT009, S603
# No copyright-header policy exists (pyproject.toml, CPY001 note); PT009 asks
# for pytest idioms while this project writes unittest cases; S603 starts only
# this repository's own script through the running interpreter, with fixed argv.
"""The snapshot command line as a child process over a fixture source.

Every case runs `python3 -B snapshot.py ...` against a source built by
`tests/fixtures/retrospective/make_source.py`; the real OpenCode database is
never read. Outputs live in a run-owned temporary directory.
"""

from __future__ import annotations

import json
import os
import pty
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import cast

from tests.fixtures.retrospective import make_source

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "opencode/skills/coding-knowledge/scripts/snapshot.py"
SUMMARY = re.compile(r"^snapshot .*: [0-9]+ sessions, [0-9]+ messages, [0-9]+ parts$")
NOW = "2025-12-18T00:00:00+00:00"
SECRET_TEXT = f"Always run from {make_source.HOME}/Dev."
SECRET_COMMAND = f"echo {make_source.HOME}/notes {make_source.AWS_KEY}"
# The home prefix itself is not scanned: `meta.source_path` stores the caller's
# source path unchanged, so a sandbox under the home directory holds it.
SECRET_VALUES = (make_source.AWS_KEY, SECRET_COMMAND, SECRET_TEXT)
# Imported only to reach the false arc of the script's `__main__` guard; the
# script is installed from its skill folder, which is no package.
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPT.parent))

import snapshot  # noqa: E402 - the script directory is not a package


def encoded(value: dict[str, object]) -> str:
    """Return one JSON object text; the annotation keeps strict mypy exact."""
    return json.dumps(value)


class SnapshotCommandTests(unittest.TestCase):
    """`python3 -B snapshot.py`: summary line, refusals and output file mode."""

    def setUp(self) -> None:
        """Build one fixture source in a run-owned directory."""
        self.directory = tempfile.TemporaryDirectory(
            prefix="snapshot-e2e-", dir=str(Path(__file__).resolve().parent)
        )
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.source = make_source.build(self.root / "source.db")
        self.environment = dict(
            os.environ,
            HOME=make_source.HOME,
            PYTHONDONTWRITEBYTECODE="1",
        )
        self.environment.pop("XDG_DATA_HOME", None)

    def run_cli(
        self, *argv: str, environment: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        """Run the real script in a child process with the fixture environment."""
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *argv],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
            cwd=self.root,
            env=self.environment if environment is None else environment,
        )

    def snapshot_argv(self, out: Path, *extra: str) -> list[str]:
        """Return one complete successful argument list for `out`."""
        return [
            "--source",
            str(self.source),
            "--out",
            str(out),
            "--now",
            NOW,
            "--days",
            "1",
            *extra,
        ]

    def meta(self, path: Path) -> dict[str, str]:
        """Return one written snapshot's `meta` table, read-only."""
        connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        try:
            cursor = connection.execute("select key, value from meta")
            rows = cast("list[tuple[object, object]]", cursor.fetchall())
        finally:
            connection.close()
        return {str(key): str(value) for key, value in rows}

    def extend_source(self) -> Path:
        """Add rows that reach the reader's remaining value and format branches."""
        path = make_source.build(self.root / "extended.db")
        created = make_source.CREATED
        connection = sqlite3.connect(str(path))
        try:
            connection.execute(
                "insert into session_v2 values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    "ses_types",
                    None,
                    "types",
                    "Types",
                    "/scratch",
                    "build",
                    "model",
                    "free",
                    "x",
                    "x",
                    "x",
                    "x",
                    "x",
                    created,
                    created,
                ),
            )
            connection.executemany(
                "insert into session_message values (?,?,?,?,?,?,?)",
                [
                    (
                        "msg_broken",
                        "ses_fixture",
                        "assistant",
                        "x",
                        created,
                        created,
                        "{not json",
                    ),
                    (
                        "msg_mixed",
                        "ses_fixture",
                        "assistant",
                        3,
                        created,
                        created,
                        encoded(
                            {
                                "error": {"name": "Boom"},
                                "content": [
                                    1,
                                    {"type": "text", "text": "y" * 3000},
                                ],
                                "text": "z" * 3000,
                            }
                        ),
                    ),
                    (
                        "msg_strerr",
                        "ses_fixture",
                        "assistant",
                        4,
                        created,
                        created,
                        encoded(
                            {
                                "error": "plain",
                                "content": "not a list",
                                "text": "short",
                            }
                        ),
                    ),
                    (
                        "msg_oldpath",
                        "ses_fixture",
                        "assistant",
                        5,
                        created,
                        created,
                        encoded(
                            {
                                "content": [
                                    {
                                        "type": "tool",
                                        "name": "read",
                                        "state": {
                                            "status": "completed",
                                            "path": (
                                                "/repo/opencode/skills"
                                                "/coding-diagrams/SKILL.md"
                                            ),
                                        },
                                        "time": created,
                                    }
                                ]
                            }
                        ),
                    ),
                ],
            )
            connection.executemany(
                "insert into session_part values (?,?,?,?,?,?,?,?)",
                [
                    (
                        "msg_mixed",
                        "ses_fixture",
                        0,
                        "tool",
                        None,
                        created,
                        created,
                        encoded(
                            {
                                "type": "tool",
                                "tool": "grep",
                                "state": {
                                    "status": "completed",
                                    "input": {"pattern": "needle"},
                                },
                            }
                        ),
                    ),
                    (
                        "msg_mixed",
                        "ses_fixture",
                        1,
                        "tool",
                        None,
                        created,
                        created,
                        encoded(
                            {
                                "type": "tool",
                                "tool": "unknown",
                                "state": {
                                    "status": "completed",
                                    "input": {"b": 1, "a": 2},
                                },
                            }
                        ),
                    ),
                    (
                        "msg_mixed",
                        "ses_fixture",
                        2,
                        "text",
                        None,
                        created,
                        created,
                        "[]",
                    ),
                    (
                        "msg_mixed",
                        "ses_fixture",
                        3,
                        "tool",
                        None,
                        created,
                        created,
                        encoded(
                            {
                                "type": "tool",
                                "tool": "shell",
                                "state": "bad",
                                "input": "not-a-dict",
                            }
                        ),
                    ),
                    (
                        "msg_mixed",
                        "ses_fixture",
                        4,
                        "text",
                        None,
                        created,
                        created,
                        encoded({"type": "text", "text": "q" * 3000}),
                    ),
                    (
                        "msg_mixed",
                        "ses_fixture",
                        5,
                        "tool",
                        None,
                        created,
                        created,
                        encoded(
                            {
                                "type": "tool",
                                "tool": "shell",
                                "state": {
                                    "status": "completed",
                                    "input": {"command": "x" * 400},
                                },
                            }
                        ),
                    ),
                    (
                        "msg_mixed",
                        "ses_fixture",
                        6,
                        "tool",
                        None,
                        created,
                        created,
                        "{not json",
                    ),
                    (
                        "msg_mixed",
                        "ses_fixture",
                        7,
                        "tool",
                        None,
                        created,
                        created,
                        "[]",
                    ),
                ],
            )
            connection.executemany(
                "insert into instruction_state values (?,?,?)",
                [
                    ("ses_fixture", "{}", "{not json"),
                    ("ses_fixture", "{}", encoded({"core/instructions": ""})),
                    (
                        "ses_fixture",
                        "{}",
                        encoded({"core/instructions": "e" * 64}),
                    ),
                    ("ses_types", "{}", encoded({"other/key": "value"})),
                ],
            )
            connection.commit()
        finally:
            connection.close()
        return path

    def test_cli_writes_snapshot_and_prints_counts(self) -> None:
        """One summary line, exit 0 and an output that opens read-only.

        Scenario: snapshot/create/e2e/positive
        """
        output = self.root / "snapshot.db"
        result = self.run_cli(*self.snapshot_argv(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout.strip(), SUMMARY)
        self.assertNotIn("\n", result.stdout.strip())
        self.assertEqual(result.stderr, "")
        meta = self.meta(output)
        self.assertEqual(meta["format"], "1")

    def test_cli_refuses_unsupported_source(self) -> None:
        """A non-SQLite source exits 2 with one reason line and no output.

        Scenario: snapshot/create/e2e/negative
        """
        source = self.root / "broken.db"
        source.write_bytes(b"this is not a database")
        output = self.root / "snapshot.db"
        result = self.run_cli(
            "--source", str(source), "--out", str(output), "--now", NOW
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("snapshot: "), result.stderr)
        self.assertEqual(len(result.stderr.strip().splitlines()), 1)
        self.assertFalse(output.exists())

    def test_cli_without_terminal_keeps_streams(self) -> None:
        """A piped run keeps the exit code and line of a terminal run.

        Scenario: snapshot/refuse/e2e/positive
        """
        output = self.root / "streams.db"
        piped = self.run_cli(*self.snapshot_argv(output))
        output.unlink()
        terminal_output = output
        master, slave = pty.openpty()
        try:
            terminal = subprocess.Popen(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPT),
                    *self.snapshot_argv(terminal_output),
                ],
                stdin=slave,
                stdout=slave,
                stderr=slave,
                cwd=self.root,
                env=self.environment,
            )
            os.close(slave)
            slave = -1
            chunks: list[bytes] = []
            while True:
                try:
                    chunk = os.read(master, 4096)
                except OSError:
                    break
                if not chunk:
                    break
                chunks.append(chunk)
            terminal.wait(timeout=120)
        finally:
            if slave >= 0:
                os.close(slave)
            os.close(master)
        self.assertEqual(piped.returncode, 0, piped.stderr)
        self.assertEqual(terminal.returncode, piped.returncode)
        terminal_line = b"".join(chunks).decode().replace("\r\n", "\n").strip()
        self.assertEqual(terminal_line, piped.stdout.strip())
        self.assertRegex(terminal_line, SUMMARY)

    def test_cli_refuses_missing_out(self) -> None:
        """Missing `--out` exits 2, prints its usage reason and creates no file.

        Scenario: snapshot/refuse/e2e/negative
        """
        before = sorted(self.root.rglob("*"))
        result = self.run_cli("--source", str(self.source))
        after = sorted(self.root.rglob("*"))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("missing required --out", result.stderr)
        self.assertIn("snapshot: ", result.stderr)
        self.assertEqual(after, before)

    def test_cli_snapshot_holds_no_secret_bytes(self) -> None:
        """The output bytes hold none of the fixture's three secret texts.

        Scenario: snapshot/redact/e2e/positive
        """
        source_bytes = self.source.read_bytes()
        for secret in SECRET_VALUES:
            self.assertIn(secret.encode(), source_bytes)
        output = self.root / "snapshot.db"
        result = self.run_cli(*self.snapshot_argv(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        output_bytes = output.read_bytes()
        for secret in SECRET_VALUES:
            with self.subTest(secret=secret):
                self.assertEqual(output_bytes.count(secret.encode()), 0)

    def test_cli_output_file_is_private(self) -> None:
        """The output's mode is 0600, checked with `stat -f %Lp`.

        Scenario: snapshot/redact/e2e/negative
        """
        output = self.root / "snapshot.db"
        result = self.run_cli(*self.snapshot_argv(output))
        self.assertEqual(result.returncode, 0, result.stderr)
        mode = subprocess.run(
            ["/usr/bin/stat", "-f", "%Lp", str(output)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        self.assertEqual(mode.stdout.strip(), "600")

    def test_cli_two_runs_with_one_now_agree(self) -> None:
        """Two runs of one window give equal counts and window bounds.

        Quality document "Data integrity cases", Duplicate run.
        """
        first = self.root / "first.db"
        second = self.root / "second.db"
        self.assertEqual(self.run_cli(*self.snapshot_argv(first)).returncode, 0)
        self.assertEqual(self.run_cli(*self.snapshot_argv(second)).returncode, 0)
        first_meta = self.meta(first)
        second_meta = self.meta(second)
        rows = sorted(key for key in first_meta if key.startswith("rows_"))
        self.assertTrue(rows)
        for key in rows:
            with self.subTest(key=key):
                self.assertEqual(first_meta[key], second_meta[key])
        for key in ("window_start_ms", "window_end_ms"):
            with self.subTest(key=key):
                self.assertEqual(first_meta[key], second_meta[key])

    def test_cli_reads_extended_fixture_rows(self) -> None:
        """Extended rows reach the reader's remaining value and format branches."""
        # Covers broken message JSON, error object and string, non-list content,
        # text and tool truncation, grep and unknown tools, non-dict state and
        # input, non-number cost, non-integer tokens, a broken instruction, a
        # missing instruction blob and an old-format artifact path.
        source = self.extend_source()
        output = self.root / "extended-output.db"
        result = self.run_cli(
            "--source", str(source), "--out", str(output), "--now", NOW, "--days", "1"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout.strip(), SUMMARY)
        self.assertTrue(output.exists())

    def test_cli_default_source_uses_data_home(self) -> None:
        """Without `--source` the XDG data home names the source."""
        # Covers the truthy `XDG_DATA_HOME` operand of `_default_source`.
        data = self.root / "data"
        (data / "opencode").mkdir(parents=True)
        make_source.build(data / "opencode/opencode.db")
        output = self.root / "data-home.db"
        environment = dict(self.environment, XDG_DATA_HOME=str(data))
        result = self.run_cli("--out", str(output), environment=environment)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_cli_default_source_uses_home(self) -> None:
        """Without `--source` or `XDG_DATA_HOME` the home directory does."""
        # Covers the falsy `XDG_DATA_HOME` operand and the home fallback.
        home = self.root / "home"
        (home / ".local/share/opencode").mkdir(parents=True)
        make_source.build(home / ".local/share/opencode/opencode.db")
        output = self.root / "home-source.db"
        environment = dict(self.environment, HOME=str(home))
        environment.pop("XDG_DATA_HOME", None)
        result = self.run_cli(
            "--out", str(output), "--now", NOW, environment=environment
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_cli_runs_without_home(self) -> None:
        """An environment without `HOME` still snapshots and skips redaction."""
        # Covers the falsy home branch of `redact` and the `~` fallback.
        output = self.root / "no-home.db"
        environment = {
            key: value for key, value in self.environment.items() if key != "HOME"
        }
        result = self.run_cli(
            "--source",
            str(self.source),
            "--out",
            str(output),
            "--now",
            NOW,
            environment=environment,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_cli_accepts_zulu_and_naive_now(self) -> None:
        """`--now` accepts a trailing `Z` and a date-time without a zone."""
        # Covers both `_parse_now` zone branches.
        for index, moment in enumerate(("2025-12-18T00:00:00Z", "2025-12-18T00:00:00")):
            with self.subTest(moment=moment):
                output = self.root / f"now-{index}.db"
                result = self.run_cli(
                    "--source", str(self.source), "--out", str(output), "--now", moment
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_cli_refuses_bad_arguments(self) -> None:
        """Each malformed argument list exits 2 with one reason line."""
        # Covers the unknown-flag, missing-value, non-integer, non-positive,
        # over-maximum and bad-date refusals of `parse_args`.
        output = self.root / "never.db"
        cases = {
            "unknown": ["--bogus"],
            "missing-value": ["--out"],
            "not-integer": ["--out", str(output), "--days", "x"],
            "zero-days": ["--out", str(output), "--days", "0"],
            "too-many-days": ["--out", str(output), "--days", "8"],
            "bad-now": ["--out", str(output), "--now", "not-a-date"],
        }
        for name, argv in cases.items():
            with self.subTest(case=name):
                result = self.run_cli(*argv)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.startswith("snapshot: "), result.stderr)
                self.assertFalse(output.exists())

    def test_cli_refuses_existing_output_missing_source_and_table(self) -> None:
        """Existing output, absent source and missing table each exit 2."""
        # Covers the existing-output, absent-source and missing-table refusals.
        existing = self.root / "existing.db"
        existing.write_bytes(b"keep these bytes")
        cases = {
            "existing-output": ["--source", str(self.source), "--out", str(existing)],
            "missing-source": [
                "--source",
                str(self.root / "absent.db"),
                "--out",
                str(self.root / "new.db"),
            ],
            "missing-table": [
                "--source",
                str(make_source.build(self.root / "partial.db", omit="session_part")),
                "--out",
                str(self.root / "partial-output.db"),
            ],
        }
        for name, argv in cases.items():
            with self.subTest(case=name):
                result = self.run_cli(*argv)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr.startswith("snapshot: "), result.stderr)
        self.assertEqual(existing.read_bytes(), b"keep these bytes")
        self.assertFalse((self.root / "new.db").exists())
        self.assertFalse((self.root / "partial-output.db").exists())

    def test_cli_refuses_unwritable_output_directory(self) -> None:
        """An output that cannot be created exits 2 through the `OSError` path."""
        # Covers the `OSError` refusal of `main`.
        blocked = self.root / "blocked"
        blocked.mkdir()
        output = blocked / "snapshot.db"
        blocked.chmod(0o500)
        try:
            result = self.run_cli(*self.snapshot_argv(output))
        finally:
            blocked.chmod(0o700)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("snapshot: "), result.stderr)
        self.assertFalse(output.exists())

    def test_cli_duplicate_part_fails_without_output(self) -> None:
        """A duplicate part identity makes the write fail and remove its file."""
        # Covers the write failure cleanup and the `sqlite3.Error` refusal.
        source = make_source.build(self.root / "duplicate.db")
        part = (
            "msg_new",
            "ses_fixture",
            9,
            "text",
            None,
            make_source.CREATED,
            make_source.CREATED,
            encoded({"type": "text", "text": "twice"}),
        )
        connection = sqlite3.connect(str(source))
        try:
            connection.execute(
                "insert into session_part values (?,?,?,?,?,?,?,?)", part
            )
            connection.execute(
                "insert into session_part values (?,?,?,?,?,?,?,?)", part
            )
            connection.commit()
        finally:
            connection.close()
        output = self.root / "duplicate-output.db"
        result = self.run_cli(
            "--source", str(source), "--out", str(output), "--now", NOW
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("snapshot: "), result.stderr)
        self.assertFalse(output.exists())

    def test_cli_orders_latest_messages_first_and_filters_session(self) -> None:
        """The snapshot lists the newest message first and `--session` narrows it.

        Scenario: snapshot/create/e2e/positive
        """
        full = self.root / "reverse.db"
        result = self.run_cli(*self.snapshot_argv(full))
        self.assertEqual(result.returncode, 0, result.stderr)
        narrow = self.root / "session.db"
        narrowed = self.run_cli(*self.snapshot_argv(narrow, "--session", "ses_fixture"))
        self.assertEqual(narrowed.returncode, 0, narrowed.stderr)
        for path in (full, narrow):
            connection = sqlite3.connect(str(path))
            try:
                message_rows = cast(
                    "list[tuple[object, ...]]",
                    connection.execute(
                        "select id from message order by rowid"
                    ).fetchall(),
                )
                session_rows = cast(
                    "list[tuple[object, ...]]",
                    connection.execute("select id from session").fetchall(),
                )
            finally:
                connection.close()
            message_ids = [row[0] for row in message_rows]
            session_ids = [row[0] for row in session_rows]
            expected_messages = ["msg_old", "msg_new"]
            expected_sessions = ["ses_fixture"]
            self.assertEqual(message_ids, expected_messages)
            self.assertEqual(session_ids, expected_sessions)
        self.assertEqual(self.meta(narrow)["order"], "latest-first")

    def test_cli_refuses_blank_session_id(self) -> None:
        """A blank `--session` value exits 2 and creates no output.

        Scenario: snapshot/refuse/e2e/negative
        """
        output = self.root / "blank-session.db"
        result = self.run_cli(*self.snapshot_argv(output, "--session", "  "))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("non-empty session id", result.stderr)
        self.assertFalse(output.exists())

    def test_cli_script_imports_without_running(self) -> None:
        """Importing the script runs no snapshot and exposes one entry point."""
        # Covers the false arc of the module's `__main__` guard.
        self.assertNotEqual(snapshot.__name__, "__main__")
        self.assertTrue(callable(snapshot.main))


if __name__ == "__main__":
    unittest.main()
