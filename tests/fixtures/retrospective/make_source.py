# ruff: noqa: CPY001
# No copyright-header policy exists (pyproject.toml, CPY001 note); this fixture
# carries no header, like every other test module of this repository.
"""Deterministic source database for the retrospective snapshot tests.

`build` creates one file with the five allowed source tables and a fixed set
of rows: both part formats, one tool part holding the home prefix and one named
secret, one oversized tool payload, seven attributed tool paths (rule, skill,
template, script, reference, managed, profile), one unrelated tool path, one
malformed part, one instruction row and one `instruction_blob` row. `omit`
leaves one named table out, so a refusal can be tested without touching the
real OpenCode database.
"""

from __future__ import annotations

import json
import sqlite3
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

TABLES: tuple[str, ...] = (
    "session_v2",
    "session_message",
    "session_part",
    "instruction_state",
    "instruction_blob",
)
HOME = "/Users/mavasbel"
NOW_MS = 1_766_000_000_000
HOUR_MS = 3_600_000
OVERSIZED = 2 * 1024 * 1024
AWS_KEY = "AKIAIOSFODNN7EXAMPLE"
INSTRUCTION_HASH = "f" * 64
# The designed artifact rows of the fixture, in the order the reader emits them.
ARTIFACTS: tuple[tuple[str, str], ...] = (
    ("rule", "AGENTS.md"),
    ("skill", "coding-diagrams"),
    ("template", "designs/diagrams/context.drawio"),
    ("script", "coding-knowledge/scripts/snapshot.py"),
    ("reference", "coding-knowledge/references/snapshot.md"),
    ("managed", "managed/dependencies.md"),
    ("profile", "coding-planner"),
)
UNRELATED_PATH = "/scratch/notes.md"
MALFORMED_MESSAGE = "msg_new"
MALFORMED_ORDINAL = 11

STATEMENTS: tuple[tuple[str, str], ...] = (
    (
        "session_v2",
        """create table session_v2 (
  id text primary key, parent_id text, slug text, title text, directory text,
  agent text, model text, cost real, tokens_input integer, tokens_output integer,
  tokens_reasoning integer, tokens_cache_read integer, tokens_cache_write integer,
  time_created integer, time_updated integer
)""",
    ),
    (
        "session_message",
        """create table session_message (
  id text primary key, session_id text, type text, seq integer,
  time_created integer, time_updated integer, data text
)""",
    ),
    (
        "session_part",
        """create table session_part (
  message_id text, session_id text, ordinal integer, type text, call_id text,
  time_created integer, time_updated integer, data text
)""",
    ),
    (
        "instruction_state",
        """create table instruction_state (
  session_id text, initial_values text, current_values text
)""",
    ),
    (
        "instruction_blob",
        """create table instruction_blob (hash text primary key, value text)""",
    ),
)
SESSION_INSERT = "insert into session_v2 values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
MESSAGE_INSERT = "insert into session_message values (?,?,?,?,?,?,?)"
PART_INSERT = "insert into session_part values (?,?,?,?,?,?,?,?)"
STATE_INSERT = "insert into instruction_state values (?,?,?)"
BLOB_INSERT = "insert into instruction_blob values (?,?)"
CREATED = NOW_MS - HOUR_MS

SESSION: tuple[object, ...] = (
    "ses_fixture",
    None,
    "fixture",
    "Fixture session",
    f"{HOME}/Dev",
    "build",
    "model",
    0.5,
    1,
    2,
    3,
    4,
    5,
    CREATED,
    CREATED,
)
NEW_MESSAGE: dict[str, object] = {"text": f"working in {HOME}/Dev"}
OLD_MESSAGE: dict[str, object] = {
    "content": [
        {"type": "text", "text": "old text", "time": CREATED},
        {
            "type": "tool",
            "name": "read",
            "state": {
                "status": "completed",
                "input": {"path": ("/repo/opencode/skills/coding-knowledge/SKILL.md")},
            },
            "time": CREATED,
        },
    ]
}
TEXT_PART: dict[str, object] = {"type": "text", "text": "hello from the fixture"}
SECRET_PART: dict[str, object] = {
    "type": "tool",
    "tool": "shell",
    "state": {
        "status": "completed",
        "input": {"command": f"echo {HOME}/notes {AWS_KEY}"},
    },
}
OVERSIZED_PART: dict[str, object] = {
    "type": "tool",
    "tool": "shell",
    "state": {
        "status": "completed",
        "input": {"command": "x" * OVERSIZED},
    },
}
SKILL_PART: dict[str, object] = {
    "type": "tool",
    "tool": "read",
    "state": {
        "status": "completed",
        "input": {"path": "/repo/opencode/skills/coding-diagrams/SKILL.md"},
    },
}
TEMPLATE_PART: dict[str, object] = {
    "type": "tool",
    "tool": "read",
    "state": {
        "status": "completed",
        "input": {
            "path": (
                "/repo/opencode/skills/coding-diagrams"
                "/assets/templates/designs/diagrams/context.drawio"
            )
        },
    },
}
PROFILE_PART: dict[str, object] = {
    "type": "tool",
    "tool": "read",
    "state": {
        "status": "completed",
        "input": {"path": "/repo/opencode/agents/coding-planner.md"},
    },
}
RULE_PART: dict[str, object] = {
    "type": "tool",
    "tool": "read",
    "state": {
        "status": "completed",
        "input": {"path": "/repo/opencode/AGENTS.md"},
    },
}
SCRIPT_PART: dict[str, object] = {
    "type": "tool",
    "tool": "read",
    "state": {
        "status": "completed",
        "input": {"path": "/repo/opencode/skills/coding-knowledge/scripts/snapshot.py"},
    },
}
REFERENCE_PART: dict[str, object] = {
    "type": "tool",
    "tool": "read",
    "state": {
        "status": "completed",
        "input": {
            "path": "/repo/opencode/skills/coding-knowledge/references/snapshot.md"
        },
    },
}
MANAGED_PART: dict[str, object] = {
    "type": "tool",
    "tool": "read",
    "state": {
        "status": "completed",
        "input": {"path": "/repo/opencode/managed/dependencies.md"},
    },
}
UNRELATED_PART: dict[str, object] = {
    "type": "tool",
    "tool": "read",
    "state": {
        "status": "completed",
        "input": {"path": UNRELATED_PATH},
    },
}
STATE_VALUES: dict[str, object] = {"core/instructions": INSTRUCTION_HASH}

MESSAGES: tuple[tuple[object, ...], ...] = (
    (
        "msg_new",
        "ses_fixture",
        "assistant",
        0,
        CREATED,
        CREATED,
        json.dumps(NEW_MESSAGE),
    ),
    (
        "msg_old",
        "ses_fixture",
        "assistant",
        1,
        CREATED,
        CREATED,
        json.dumps(OLD_MESSAGE),
    ),
)
PARTS: tuple[tuple[object, ...], ...] = (
    (
        "msg_new",
        "ses_fixture",
        0,
        "text",
        None,
        CREATED,
        CREATED,
        json.dumps(TEXT_PART),
    ),
    (
        "msg_new",
        "ses_fixture",
        1,
        "tool",
        None,
        CREATED,
        CREATED,
        json.dumps(SECRET_PART),
    ),
    (
        "msg_new",
        "ses_fixture",
        2,
        "tool",
        None,
        CREATED,
        CREATED,
        json.dumps(OVERSIZED_PART),
    ),
    (
        "msg_new",
        "ses_fixture",
        3,
        "tool",
        None,
        CREATED,
        CREATED,
        json.dumps(SKILL_PART),
    ),
    (
        "msg_new",
        "ses_fixture",
        4,
        "tool",
        None,
        CREATED,
        CREATED,
        json.dumps(TEMPLATE_PART),
    ),
    (
        "msg_new",
        "ses_fixture",
        5,
        "tool",
        None,
        CREATED,
        CREATED,
        json.dumps(PROFILE_PART),
    ),
    (
        "msg_new",
        "ses_fixture",
        6,
        "tool",
        None,
        CREATED,
        CREATED,
        json.dumps(RULE_PART),
    ),
    (
        "msg_new",
        "ses_fixture",
        7,
        "tool",
        None,
        CREATED,
        CREATED,
        json.dumps(SCRIPT_PART),
    ),
    (
        "msg_new",
        "ses_fixture",
        8,
        "tool",
        None,
        CREATED,
        CREATED,
        json.dumps(REFERENCE_PART),
    ),
    (
        "msg_new",
        "ses_fixture",
        9,
        "tool",
        None,
        CREATED,
        CREATED,
        json.dumps(MANAGED_PART),
    ),
    (
        "msg_new",
        "ses_fixture",
        10,
        "tool",
        None,
        CREATED,
        CREATED,
        json.dumps(UNRELATED_PART),
    ),
    (
        "msg_new",
        "ses_fixture",
        MALFORMED_ORDINAL,
        "text",
        None,
        CREATED,
        CREATED,
        "{not json",
    ),
)
STATE: tuple[object, ...] = (
    "ses_fixture",
    "{}",
    json.dumps(STATE_VALUES),
)
BLOB: tuple[object, ...] = (INSTRUCTION_HASH, f"Always run from {HOME}/Dev.")


def build(path: Path, omit: str | None = None) -> Path:
    """Create the source database at `path`; leave out the table `omit`."""
    database = sqlite3.connect(str(path))
    try:
        _create(database, omit)
        _insert(database, omit)
        database.commit()
    finally:
        database.close()
    return path


def _create(database: sqlite3.Connection, omit: str | None) -> None:
    """Create every table except the omitted one."""
    for table, statement in STATEMENTS:
        if table != omit:
            database.execute(statement)


def _insert(database: sqlite3.Connection, omit: str | None) -> None:
    """Insert the fixed rows of every table except the omitted one."""
    if omit != "session_v2":
        database.execute(SESSION_INSERT, SESSION)
    if omit != "session_message":
        database.executemany(MESSAGE_INSERT, MESSAGES)
    if omit != "session_part":
        database.executemany(PART_INSERT, PARTS)
    if omit != "instruction_state":
        database.execute(STATE_INSERT, STATE)
    if omit != "instruction_blob":
        database.execute(BLOB_INSERT, BLOB)
