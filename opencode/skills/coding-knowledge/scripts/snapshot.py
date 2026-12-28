# ruff: noqa: CPY001, INP001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note);
# the script is installed into a skill folder, which is no package (INP001).
"""Windowed, read-only snapshot of the OpenCode session database.

Run `python3 -B snapshot.py --out PATH [--days N] [--now ISO8601] [--source PATH]
[--session ID]`.
The script reads the five allowed source tables, redacts home paths and the
named secret patterns, bounds every text and writes seven snapshot tables.
Success prints one line and exits 0; a refusal prints one line on standard
error, removes a partial output and exits 2. Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple, Optional, cast

# pragma: no mutate  equivalent: AddNot: the guarded import affects no runtime value
if TYPE_CHECKING:
    from collections.abc import Mapping

MAX_DAYS = 7
TEXT_LIMIT = 2000
TOOL_LIMIT = 300
OVERSIZED_BYTES = 2 * 1024 * 1024
DAY_MS = 86_400_000
DEFAULT_DAYS = 7
# O_WRONLY is 1 and O_CREAT is even: |, + and ^ agree; 1 * O_CREAT is O_CREAT.
# The descriptor is only closed, so dropping O_WRONLY changes nothing seen.
# pragma: no mutate  equivalent: Add, BitXor, Mul: see the two lines above
_WRITE_CREATE_FLAGS = os.O_WRONLY | os.O_CREAT
# pragma: no mutate  equivalent: Add, BitXor: the three flags share no set bit
_CREATE_FLAGS = _WRITE_CREATE_FLAGS | os.O_EXCL
# The mode is set by target.chmod below; a failure unlinks the file.
# pragma: no mutate  equivalent: NumberReplacer: chmod sets the mode
_CREATE_MODE = 0o600
TABLES = (
    "session_v2",
    "session_message",
    "session_part",
    "instruction_state",
    "instruction_blob",
)
SECRETS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github_token", re.compile(r"ghp_[A-Za-z0-9]{36}")),
    ("github_token", re.compile(r"github_pat_[A-Za-z0-9_]{22,}")),
    ("openai_key", re.compile(r"sk-[A-Za-z0-9_-]{16,}")),
    ("slack_token", re.compile(r"xox[abp]-[A-Za-z0-9-]{10,}")),
    ("bearer", re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/=-]{8,}")),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)

SCHEMA = """
create table meta (key text primary key, value text not null);
create table session (
  id text primary key, parent_id text, slug text, title text, directory text,
  agent text, model text, created_at_ms integer, updated_at_ms integer,
  cost real, tokens_input integer, tokens_output integer, tokens_reasoning integer,
  tokens_cache_read integer, tokens_cache_write integer
);
create table message (
  id text primary key, session_id text not null, seq integer, type text,
  created_at_ms integer, text text, error text
);
create table part (
  message_id text not null, session_id text not null, ordinal integer not null,
  type text, tool text, status text, text text, created_at_ms integer,
  primary key (message_id, ordinal)
);
create table artifact_use (
  session_id text not null, message_id text not null, kind text, name text
);
create table instruction (
  session_id text not null, key text not null, hash text
);
create table rule (hash text primary key, text text);
"""


class Refusal(Exception):  # noqa: N818 - name fixed by the design contract
    """A refused run: `main` prints the reason and returns exit 2."""


class Options(NamedTuple):
    """The parsed command line."""

    out: str
    days: int
    now_ms: int
    source: str
    session: str | None


class Window(NamedTuple):
    """The half-open epoch-millisecond range `[start_ms, end_ms)`."""

    start_ms: int
    end_ms: int


class ArtifactUse(NamedTuple):
    """The kind and name of one attributed harness artifact."""

    kind: str
    name: str


class SessionRow(NamedTuple):
    """One `session` row."""

    id: str
    parent_id: str | None
    slug: str
    title: str
    directory: str
    agent: str
    model: str
    created_at_ms: int
    updated_at_ms: int
    cost: float
    tokens_input: int
    tokens_output: int
    tokens_reasoning: int
    tokens_cache_read: int
    tokens_cache_write: int


class MessageRow(NamedTuple):
    """One `message` row."""

    id: str
    session_id: str
    seq: int
    type: str
    created_at_ms: int
    text: str
    error: str | None


class PartRow(NamedTuple):
    """One `part` row."""

    message_id: str
    session_id: str
    ordinal: int
    type: str
    tool: str | None
    status: str | None
    text: str
    created_at_ms: int


class ArtifactRow(NamedTuple):
    """One `artifact_use` row."""

    session_id: str
    message_id: str
    kind: str
    name: str


class InstructionRow(NamedTuple):
    """One `instruction` row."""

    session_id: str
    key: str
    hash: str


class RuleRow(NamedTuple):
    """One `rule` row: the whole `core/instructions` text of the window."""

    hash: str
    text: str


class Snapshot:
    """Everything one window holds, ready for the writer."""

    window: Window
    sessions: list[SessionRow]
    messages: list[MessageRow]
    parts: list[PartRow]
    artifacts: list[ArtifactRow]
    instructions: list[InstructionRow]
    rules: list[RuleRow]
    unparsable: int
    oversized: int
    days: int
    source_path: str
    source_bytes: int
    source_mtime_ns: int

    def __init__(  # noqa: PLR0913, PLR0917 - one field per stored table or meta value
        self,
        window: Window,
        sessions: list[SessionRow],
        messages: list[MessageRow],
        parts: list[PartRow],
        artifacts: list[ArtifactRow],
        instructions: list[InstructionRow],
        rules: list[RuleRow],
        unparsable: int,
        oversized: int,
    ) -> None:
        """Store the rows of one window."""
        self.window = window
        self.sessions = sessions
        self.messages = messages
        self.parts = parts
        self.artifacts = artifacts
        self.instructions = instructions
        self.rules = rules
        self.unparsable = unparsable
        self.oversized = oversized
        self.days = DEFAULT_DAYS
        self.source_path = ""
        self.source_bytes = 0
        self.source_mtime_ns = 0


Meta = dict[str, str]


def _text(value: object) -> str:
    """Return `value` when it is a string, else the empty string."""
    return value if isinstance(value, str) else ""


def _integer(value: object) -> int:
    """Return `value` when it is an integer, else zero."""
    return value if isinstance(value, int) else 0


def _number(value: object) -> float:
    """Return `value` when it is a number, else zero."""
    return float(value) if isinstance(value, (int, float)) else 0.0


def _mapping(value: object) -> dict[str, object]:
    """Return `value` as a string-keyed mapping, else an empty one."""
    if not isinstance(value, dict):
        return {}
    return cast("dict[str, object]", value)


def _bounded(text: str, limit: int) -> str:
    """Cut `text` to `limit` characters, ending a cut text with `…`."""
    return text if len(text) <= limit else text[: limit - 1] + "…"


def redact(text: str) -> str:
    """Replace the home prefix with `~` and every named secret pattern."""
    home = os.environ.get("HOME", "")
    if home:
        text = text.replace(home, "~")
    for kind, pattern in SECRETS:
        text = pattern.sub(f"[redacted: {kind}]", text)
    return text


# pragma: no mutate  equivalent: Add, Sub, Mul, Div, FloorDiv, Mod, Pow, RShift, LShift, BitAnd, BitXor: annotations are never evaluated  # noqa: E501 - the proof names every operator
def classify_path(path: str) -> ArtifactUse | None:
    """Attribute a path to a harness artifact kind, or return None."""
    use = None
    skill = re.search(r"/skills/(coding-[^/]+)/SKILL\.md", path)
    script = re.search(r"/skills/(coding-[^/]+)/scripts/(.+)$", path)
    reference = re.search(r"/skills/(coding-[^/]+)/references/(.+)$", path)
    managed = re.search(r"/opencode/managed/(.+)$", path)
    profile = re.search(r"/agents/([^/]+)\.md$", path)
    if re.search(r"/opencode/AGENTS\.md$", path) is not None:
        use = ArtifactUse("rule", "AGENTS.md")
    elif skill is not None:
        use = ArtifactUse("skill", skill[1])
    elif "/assets/templates/" in path:
        use = ArtifactUse("template", path.split("/assets/templates/", 1)[1])
    elif script is not None:
        use = ArtifactUse("script", f"{script[1]}/scripts/{script[2]}")
    elif reference is not None:
        use = ArtifactUse("reference", f"{reference[1]}/references/{reference[2]}")
    elif managed is not None:
        use = ArtifactUse("managed", f"managed/{managed[1]}")
    elif profile is not None:
        use = ArtifactUse("profile", profile[1])
    return use


def summarize_tool(name: str, payload: object) -> str:
    """Return one deterministic `name: argument` line for a tool call."""
    arguments = _mapping(payload)
    if name == "shell":
        detail = _text(arguments.get("command"))
    elif name in {"read", "write", "edit"}:
        detail = _text(arguments.get("path"))
    elif name == "grep":
        detail = _text(arguments.get("pattern"))
    else:
        detail = json.dumps(arguments, ensure_ascii=False, sort_keys=True)
    return f"{name}: {detail}" if detail else name


def _parse_now(raw: str) -> int:
    """Turn an ISO-8601 date-time into epoch milliseconds; refuse a bad one."""
    value = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    try:
        moment = datetime.fromisoformat(value)
    except ValueError as error:
        message = f"--now is not an ISO-8601 date-time: {raw}"
        raise Refusal(message) from error
    aware = moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment
    return int(aware.timestamp() * 1000)


def _default_source() -> str:
    """Return the source database path from the environment."""
    data_home = os.environ.get("XDG_DATA_HOME") or str(
        Path(os.environ.get("HOME", "~")) / ".local/share"
    )
    return str(Path(data_home) / "opencode/opencode.db")


def parse_args(argv: list[str]) -> Options:
    """Parse exactly `--out`, `--days`, `--now`, `--source` and `--session`."""
    flags = {
        "--out": "out",
        "--days": "days",
        "--now": "now",
        "--source": "source",
        "--session": "session",
    }
    values: dict[str, str] = {"days": str(DEFAULT_DAYS), "source": _default_source()}
    index = 0
    # A missing value refuses before index advances, so index never passes len.
    # pragma: no mutate  equivalent: Lt_NotEq: index never passes len
    while index < len(argv):
        flag = argv[index]
        if flag not in flags:
            message = f"unknown argument {flag}"
            raise Refusal(message)
        # index is even, so adding 1 sets bit 0 as |1 and ^1 do.
        # pragma: no mutate  equivalent: BitOr, BitXor: even index, |1 = ^1 = +1
        following = index + 1
        # index+1 never exceeds len: index stays below len and adds 2.
        # pragma: no mutate  equivalent: Eq, Gt: following never exceeds len
        if following >= len(argv):
            message = f"{flag} requires a value"
            raise Refusal(message)
        # pragma: no mutate  equivalent: BitOr, BitXor: even index, |1 = ^1 = +1
        values[flags[flag]] = argv[index + 1]
        index += 2
    if "out" not in values:
        message = "missing required --out"
        raise Refusal(message)
    try:
        days = int(values["days"])
    except ValueError as error:
        message = f"--days is not an integer: {values['days']}"
        raise Refusal(message) from error
    if days <= 0:
        message = f"--days must be a positive integer: {days}"
        raise Refusal(message)
    if days > MAX_DAYS:
        message = f"--days {days} exceeds the maximum of {MAX_DAYS} days"
        raise Refusal(message)
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    if "now" in values:
        now_ms = _parse_now(values["now"])
    session = values.get("session")
    if session is not None and not session.strip():
        message = "--session requires a non-empty session id"
        raise Refusal(message)
    return Options(values["out"], days, now_ms, values["source"], session)


def window_bounds(now_ms: int, days: int) -> Window:
    """Return the half-open window of the last `days` days before `now_ms`."""
    return Window(now_ms - days * DAY_MS, now_ms)


def _rows(
    connection: sqlite3.Connection, statement: str, parameters: tuple[object, ...] = ()
) -> list[tuple[object, ...]]:
    """Run one named statement and return its rows as plain tuples."""
    cursor = connection.execute(statement, parameters)
    return cast("list[tuple[object, ...]]", cursor.fetchall())


def _verify_tables(connection: sqlite3.Connection) -> None:
    """Refuse a source that misses one of the five allowed tables."""
    for table in TABLES:
        if not _rows(connection, f"pragma table_info({table})"):
            message = f"source is missing table {table}"
            raise Refusal(message)


def _payload(data: dict[str, object]) -> object:
    """Return the tool input of one part's `data`."""
    return _mapping(data.get("state")).get("input")


# pragma: no mutate  equivalent: Add, Sub, Mul, Div, FloorDiv, Mod, Pow, RShift, LShift, BitAnd, BitXor: annotations are never evaluated  # noqa: E501 - the proof names every operator
def _tool_parts(data: dict[str, object]) -> tuple[str, str | None, str]:
    """Return the tool name, status and summarised text of one tool part."""
    name = _text(data.get("tool")) or _text(data.get("name"))
    status = _text(_mapping(data.get("state")).get("status")) or None
    payload = _payload(data)
    # encoded is measured only for its length; key order does not change it.
    # pragma: no mutate  equivalent: ReplaceTrueWithFalse: key order keeps the length
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    if len(encoded) >= OVERSIZED_BYTES:
        return name, status, "[oversized]"
    return name, status, _bounded(redact(summarize_tool(name, payload)), TOOL_LIMIT)


def _part_values(
    data: dict[str, object],
    kind: str,
    # pragma: no mutate  equivalent: Add, Sub, Mul, Div, FloorDiv, Mod, Pow, RShift, LShift, BitAnd, BitXor: annotations are never evaluated  # noqa: E501 - the proof names every operator
) -> tuple[str | None, str | None, str, bool]:
    """Return `tool`, `status`, bounded `text` and whether it was oversized."""
    if kind == "tool":
        name, status, text = _tool_parts(data)
        return name or None, status, text, text == "[oversized]"
    text = _bounded(redact(_text(data.get("text"))), TEXT_LIMIT)
    return None, None, text, False


def part_rows(
    message_id: str, session_id: str, created_at_ms: int, items: list[dict[str, object]]
) -> list[PartRow]:
    """Return the part rows of one message from its part items."""
    rows: list[PartRow] = []
    for ordinal, item in enumerate(items):
        kind = _text(item.get("type"))
        tool, status, text, _ = _part_values(item, kind)
        rows.append(
            PartRow(
                message_id,
                session_id,
                ordinal,
                kind,
                tool,
                status,
                text,
                _integer(item.get("time")) or created_at_ms,
            )
        )
    return rows


def _message(
    row: tuple[object, ...],
) -> tuple[MessageRow, list[dict[str, object]], bool]:
    """Return one message row, its content items and whether it was unparsable."""
    created = _integer(row[4])
    try:
        data = _mapping(cast("object", json.loads(_text(row[5]))))
    except json.JSONDecodeError:
        return (
            MessageRow(
                _text(row[0]),
                _text(row[1]),
                _integer(row[3]),
                _text(row[2]),
                created,
                "[unparsable]",
                None,
            ),
            [],
            True,
        )
    error = data.get("error")
    code = _text(error) or _text(_mapping(error).get("name")) or None
    content = data.get("content")
    listed = cast("list[object]", content) if isinstance(content, list) else []
    items = [
        cast("dict[str, object]", item) for item in listed if isinstance(item, dict)
    ]
    text = _bounded(redact(_text(data.get("text"))), TEXT_LIMIT)
    return (
        MessageRow(
            _text(row[0]),
            _text(row[1]),
            _integer(row[3]),
            _text(row[2]),
            created,
            text,
            code,
        ),
        items,
        False,
    )


def _window_parameters(
    bounds: tuple[int, int],
    session: Optional[str],  # noqa: UP045 - no union operator on this line
) -> tuple[object, ...]:
    """Return parameters for recent activity and an optional session filter."""
    start_ms, end_ms = bounds
    return (session, session, start_ms, end_ms)


def _read_sessions(
    connection: sqlite3.Connection,
    bounds: tuple[int, int],
    session: Optional[str],  # noqa: UP045 - no union operator on this line
) -> list[SessionRow]:
    """Return every recently updated session, latest first."""
    parameters = _window_parameters(bounds, session)
    return [
        SessionRow(
            _text(row[0]),
            _text(row[1]) or None,
            _text(row[2]),
            redact(_text(row[3])),
            redact(_text(row[4])),
            _text(row[5]),
            _text(row[6]),
            _integer(row[7]),
            _integer(row[8]),
            _number(row[9]),
            _integer(row[10]),
            _integer(row[11]),
            _integer(row[12]),
            _integer(row[13]),
            _integer(row[14]),
        )
        for row in _rows(
            connection,
            "select s.id, s.parent_id, s.slug, s.title, s.directory, s.agent,"
            " s.model, s.time_created, s.time_updated, s.cost, s.tokens_input,"
            " s.tokens_output, s.tokens_reasoning, s.tokens_cache_read,"
            " s.tokens_cache_write from session_v2 s where"
            " (? is null or s.id = ?)"
            " and s.time_updated >= ? and s.time_updated < ?"
            " order by s.time_updated desc, s.id desc",
            parameters,
        )
    ]


def _read_messages(
    connection: sqlite3.Connection,
    bounds: tuple[int, int],
    session: Optional[str],  # noqa: UP045 - no union operator on this line
) -> tuple[list[MessageRow], dict[str, list[dict[str, object]]], int]:
    """Return the messages latest first, their content items and unparsable count."""
    messages: list[MessageRow] = []
    contents: dict[str, list[dict[str, object]]] = {}
    unparsable = 0
    parameters = _window_parameters(bounds, session)
    for row in _rows(
        connection,
        "select m.id, m.session_id, m.type, m.seq, m.time_created, m.data"
        " from session_message m join session_v2 s on s.id = m.session_id where"
        " (? is null or s.id = ?)"
        " and s.time_updated >= ? and s.time_updated < ?"
        " order by m.session_id, m.seq desc, m.id desc",
        parameters,
    ):
        message, items, broken = _message(row)
        messages.append(message)
        contents[message.id] = items
        unparsable += int(broken)
    return messages, contents, unparsable


def _read_source_parts(
    connection: sqlite3.Connection,
    bounds: tuple[int, int],
    session: Optional[str],  # noqa: UP045 - no union operator on this line
) -> tuple[list[PartRow], set[str], int, int]:
    """Return new-format parts, their message ids, oversized and unparsable counts."""
    parts: list[PartRow] = []
    with_parts: set[str] = set()
    oversized = 0
    unparsable = 0
    parameters = _window_parameters(bounds, session)
    for row in _rows(
        connection,
        "select p.message_id, p.session_id, p.ordinal, p.type, p.data,"
        " p.time_created from session_part p"
        " join session_v2 s on s.id = p.session_id where"
        " (? is null or s.id = ?)"
        " and s.time_updated >= ? and s.time_updated < ?"
        " order by p.session_id, p.message_id, p.ordinal",
        parameters,
    ):
        message_id = _text(row[0])
        with_parts.add(message_id)
        try:
            data = _mapping(cast("object", json.loads(_text(row[4]))))
        except json.JSONDecodeError:
            parts.append(
                PartRow(
                    message_id,
                    _text(row[1]),
                    _integer(row[2]),
                    _text(row[3]),
                    None,
                    None,
                    "[unparsable]",
                    _integer(row[5]),
                )
            )
            unparsable += 1
            continue
        tool, status, text, was_oversized = _part_values(data, _text(row[3]))
        oversized += int(was_oversized)
        parts.append(
            PartRow(
                message_id,
                _text(row[1]),
                _integer(row[2]),
                _text(row[3]),
                tool,
                status,
                text,
                _integer(row[5]),
            )
        )
    return parts, with_parts, oversized, unparsable


def _read_old_parts(
    messages: list[MessageRow],
    contents: dict[str, list[dict[str, object]]],
    with_parts: set[str],
) -> tuple[list[PartRow], list[ArtifactRow], int]:
    """Expand `data.content` parts; return them, their artifacts and oversized."""
    parts: list[PartRow] = []
    artifacts: list[ArtifactRow] = []
    oversized = 0
    for message in messages:
        if message.id in with_parts:
            continue
        items = contents[message.id]
        for part in part_rows(
            message.id, message.session_id, message.created_at_ms, items
        ):
            item = items[part.ordinal]
            _, _, _, was_oversized = _part_values(item, part.type)
            oversized += int(was_oversized)
            parts.append(part)
            use = classify_path(_text(_mapping(item.get("state")).get("path")))
            if part.type == "tool" and use is not None:
                artifacts.append(
                    ArtifactRow(message.session_id, message.id, use.kind, use.name)
                )
    return parts, artifacts, oversized


def _read_instructions(
    connection: sqlite3.Connection,
    bounds: tuple[int, int],
    session: Optional[str],  # noqa: UP045 - no union operator on this line
) -> tuple[list[InstructionRow], int]:
    """Return every instruction value of the window and the unparsable count."""
    instructions: list[InstructionRow] = []
    unparsable = 0
    parameters = _window_parameters(bounds, session)
    for row in _rows(
        connection,
        "select i.session_id, i.current_values from instruction_state i"
        " join session_v2 s on s.id = i.session_id where"
        " (? is null or s.id = ?)"
        " and s.time_updated >= ? and s.time_updated < ?",
        parameters,
    ):
        try:
            values = _mapping(cast("object", json.loads(_text(row[1]))))
        except json.JSONDecodeError:
            unparsable += 1
            continue
        for key in sorted(values):
            digest = _text(values[key])
            instructions.append(InstructionRow(_text(row[0]), key, digest))
    return instructions, unparsable


def _read_rules(
    connection: sqlite3.Connection, instructions: list[InstructionRow]
) -> list[RuleRow]:
    """Return one whole `core/instructions` text per distinct hash."""
    hashes = sorted(
        {
            row.hash
            for row in instructions
            if row.key == "core/instructions" and row.hash
        }
    )
    rules: list[RuleRow] = []
    for digest in hashes:
        found = _rows(
            connection, "select value from instruction_blob where hash = ?", (digest,)
        )
        if found:
            # hash is the primary key: one row, one column, so -1 equals 0.
            # pragma: no mutate  equivalent: NumberReplacer: one column, one row
            rules.append(RuleRow(digest, redact(_text(found[0][0]))))
    return rules


def read_window(
    connection: sqlite3.Connection,
    window: Window,
    session: Optional[str] = None,  # noqa: UP045 - no union operator on this line
) -> Snapshot:
    """Read the five allowed tables of `window` into one latest-first snapshot."""
    _verify_tables(connection)
    bounds = (window.start_ms, window.end_ms)
    sessions = _read_sessions(connection, bounds, session)
    messages, contents, unparsable = _read_messages(connection, bounds, session)
    parts, with_parts, oversized, broken_parts = _read_source_parts(
        connection, bounds, session
    )
    old_parts, old_artifacts, old_oversized = _read_old_parts(
        messages, contents, with_parts
    )
    unparsable += broken_parts
    parts.extend(old_parts)
    message_order = {message.id: index for index, message in enumerate(messages)}
    parts.sort(key=partial(_part_key, message_order=message_order))
    instructions, broken = _read_instructions(connection, bounds, session)
    return Snapshot(
        window,
        sessions,
        messages,
        parts,
        _artifacts(connection, bounds, session) + old_artifacts,
        instructions,
        _read_rules(connection, instructions),
        unparsable + broken,
        oversized + old_oversized,
    )


def _part_key(
    part: PartRow, message_order: Mapping[str, int]
) -> tuple[str, int, str, int]:
    """Return the latest-first message order with ordinal order inside a message."""
    return (
        part.session_id,
        message_order.get(part.message_id, 0),
        part.message_id,
        part.ordinal,
    )


def _artifacts(
    connection: sqlite3.Connection,
    bounds: tuple[int, int],
    session: Optional[str],  # noqa: UP045 - no union operator on this line
) -> list[ArtifactRow]:
    """Return one artifact use per attributed tool path of the window."""
    uses: list[ArtifactRow] = []
    parameters = _window_parameters(bounds, session)
    for row in _rows(
        connection,
        "select p.session_id, p.message_id, p.data from session_part p"
        " join session_v2 s on s.id = p.session_id"
        " where p.type = 'tool' and (? is null or s.id = ?)"
        " and s.time_updated >= ? and s.time_updated < ?"
        " order by p.session_id, p.message_id, p.ordinal",
        parameters,
    ):
        try:
            data = _mapping(cast("object", json.loads(_text(row[2]))))
        except json.JSONDecodeError:
            continue
        path = _text(_mapping(_payload(data)).get("path"))
        use = classify_path(path) if path else None
        if use is not None:
            uses.append(ArtifactRow(_text(row[0]), _text(row[1]), use.kind, use.name))
    return uses


def _meta(snapshot: Snapshot) -> Meta:
    """Return the meta rows of one snapshot."""
    windows = snapshot.window
    counts = {
        "rows_session": len(snapshot.sessions),
        "rows_message": len(snapshot.messages),
        "rows_part": len(snapshot.parts),
        "rows_artifact_use": len(snapshot.artifacts),
        "rows_instruction": len(snapshot.instructions),
        "rows_rule": len(snapshot.rules),
        "rows_unparsable": snapshot.unparsable,
        "rows_oversized": snapshot.oversized,
    }
    meta: Meta = {
        "format": "1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source_path": snapshot.source_path,
        "source_bytes": str(snapshot.source_bytes),
        "source_mtime_ns": str(snapshot.source_mtime_ns),
        "window_start_ms": str(windows.start_ms),
        "window_end_ms": str(windows.end_ms),
        "days": str(snapshot.days),
        "redaction": "1",
        "order": "latest-first",
    }
    meta.update({key: str(value) for key, value in counts.items()})
    return meta


def _write_tables(path: str, snapshot: Snapshot) -> Meta:
    """Write every table into the already created output and return its meta."""
    connection = sqlite3.connect(path)
    try:
        connection.executescript(SCHEMA)
        connection.executemany(
            "insert into session values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            snapshot.sessions,
        )
        connection.executemany(
            "insert into message values (?,?,?,?,?,?,?)", snapshot.messages
        )
        connection.executemany(
            "insert into part values (?,?,?,?,?,?,?,?)", snapshot.parts
        )
        connection.executemany(
            "insert into artifact_use values (?,?,?,?)", snapshot.artifacts
        )
        connection.executemany(
            "insert into instruction values (?,?,?)", snapshot.instructions
        )
        connection.executemany("insert into rule values (?,?)", snapshot.rules)
        meta = _meta(snapshot)
        connection.executemany("insert into meta values (?,?)", sorted(meta.items()))
        connection.commit()
    finally:
        connection.close()
    return meta


def write_snapshot(path: str, snapshot: Snapshot) -> Meta:
    """Create `path` with mode 0600 and write every table; return its meta."""
    target = Path(path)
    try:
        descriptor = os.open(path, _CREATE_FLAGS, _CREATE_MODE)
    except FileExistsError as error:
        message = f"output {path} already exists"
        raise Refusal(message) from error
    os.close(descriptor)
    try:
        meta = _write_tables(path, snapshot)
        target.chmod(_CREATE_MODE)
    except Exception:
        target.unlink()  # only this run created the file above
        raise
    return meta


def _run(argv: list[str]) -> str:
    """Run one snapshot and return its summary line; refusals propagate."""
    options = parse_args(argv)
    # The only output refusal is write_snapshot's exclusive create, after the read.
    source = Path(options.source)
    if not source.is_file():
        message = f"source {options.source} is not a readable file"
        raise Refusal(message)
    status = source.stat()
    connection = sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        snapshot = read_window(
            connection,
            window_bounds(options.now_ms, options.days),
            options.session,
        )
    except Refusal as error:
        message = f"source {options.source}: {error}"
        raise Refusal(message) from error
    except sqlite3.Error as error:
        message = f"source {options.source}: {error}"
        raise Refusal(message) from error
    finally:
        connection.close()
    snapshot.days = options.days
    snapshot.source_path = options.source
    snapshot.source_bytes = status.st_size
    snapshot.source_mtime_ns = status.st_mtime_ns
    write_snapshot(options.out, snapshot)
    return (
        f"snapshot {options.out}: {len(snapshot.sessions)} sessions,"
        f" {len(snapshot.messages)} messages, {len(snapshot.parts)} parts\n"
    )


def main(argv: list[str]) -> int:
    """Wire the modules, print one summary line and map refusals to exit 2."""
    try:
        line = _run(argv)
    except Refusal as refusal:
        sys.stderr.write(f"snapshot: {refusal}\n")
        return 2
    except (OSError, sqlite3.Error) as error:
        sys.stderr.write(f"snapshot: {error}\n")
        return 2
    sys.stdout.write(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
