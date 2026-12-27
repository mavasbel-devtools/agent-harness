# ruff: noqa: CPY001, INP001, EM101, EM102, TRY003, TRY301, T201, S603, S311, PLR0913, PLR0917, C901, PLR0915, PLR0912, N818, PERF401, E501, D401, B007, RUF100
# mypy: disable-error-code="misc"
"""Build a frozen decision-point benchmark case pack from a read-only snapshot."""

from __future__ import annotations

import argparse
import json
import random
import re
import sqlite3
import sys
from pathlib import Path

TEXT_LIMIT = 2000
SECRETS = (
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"ghp_[A-Za-z0-9]{36}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{22,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"xox[abp]-[A-Za-z0-9-]{10,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/=-]{8,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+"),
)
REQUIRED = {
    "session": {"id", "parent_id", "title"},
    "message": {"id", "session_id", "seq", "type", "text"},
    "part": {"message_id", "ordinal"},
}


class Refusal(Exception):
    """The input or output contract cannot be satisfied safely."""


def redact(text: str) -> str:
    """Replace secret-like values and home paths, then bound the text."""
    cleaned = text
    for pattern in SECRETS:
        cleaned = pattern.sub("<redacted>", cleaned)
    return cleaned[:TEXT_LIMIT]


def load_snapshot(path: Path) -> sqlite3.Connection:
    """Open an existing snapshot read-only and verify the required tables."""
    if not path.is_file():
        raise Refusal(f"snapshot does not exist: {path}")
    try:
        connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
        table_names = connection.execute(
            "select name from sqlite_master where type='table'"
        )
        tables = {str(name) for (name,) in table_names}
        for table, columns in REQUIRED.items():
            if table not in tables:
                raise Refusal(f"snapshot lacks table {table}")
            present = {
                str(row[1]) for row in connection.execute(f"pragma table_info({table})")
            }
            missing = columns - present
            if missing:
                raise Refusal(f"snapshot table {table} lacks columns {sorted(missing)}")
    except sqlite3.Error as error:
        raise Refusal(f"invalid snapshot: {error}") from error
    return connection


def collect_cases(
    connection: sqlite3.Connection,
    max_cases: int,
    seed: int,
    excluded: set[str],
) -> list[dict[str, object]]:
    """Extract sanitized decision points from non-excluded top-level sessions."""
    sessions = connection.execute(
        "select id, title from session where parent_id is null order by id"
    ).fetchall()
    cases: list[dict[str, object]] = []
    for session_id, title in sessions:
        if str(session_id) in excluded:
            continue
        last_user = ""
        part_columns = {
            str(row[1]) for row in connection.execute("pragma table_info(part)")
        }
        if {"message_id", "type", "text"}.issubset(part_columns):
            query = (
                "select m.id, m.seq, m.type, "
                "coalesce(nullif(m.text, ''), (select group_concat(p.text, char(10)) "
                "from part p where p.message_id = m.id and p.type = 'text')) "
                "from message m where m.session_id = ? order by m.seq"
            )
        else:
            query = "select id, seq, type, text from message where session_id = ? order by seq"
        rows = connection.execute(query, (session_id,)).fetchall()
        for message_id, _seq, kind, text in rows:
            if not isinstance(text, str) or not text.strip():
                continue
            if kind == "user":
                last_user = text
            elif kind == "assistant" and last_user:
                cases.append(
                    {
                        "source_session": str(session_id),
                        "source_message": str(message_id),
                        "title": str(title or ""),
                        "input": redact(last_user),
                        "expected": redact(text),
                    }
                )
                last_user = ""
    random.Random(seed).shuffle(cases)
    return cases[:max_cases]


def write_output(
    output: Path,
    cases: list[dict[str, object]],
    mode: str,
    seed: int,
    max_cases: int,
    excluded: set[str],
    snapshot: Path,
) -> None:
    """Create a new case directory exclusively; never overwrite existing data."""
    if output.exists():
        raise Refusal(f"output already exists: {output}")
    held_out = bool(excluded)
    records: list[dict[str, object]] = []
    for number, case in enumerate(cases, 1):
        records.append(
            {
                "id": f"case-{number:04d}",
                "mode": mode,
                "target_artifact": "harness",
                "input": case["input"],
                "expected": case["expected"],
                "rubric": "Exact-match expected answer at the frozen decision point.",
                "source_session": case["source_session"],
                "source_message": case["source_message"],
                "provenance": {
                    "snapshot": snapshot.name,
                    "session_id": case["source_session"],
                    "message_id": case["source_message"],
                },
                "held_out": held_out,
            }
        )
    source_sessions = sorted({str(case["source_session"]) for case in cases})
    manifest = {
        "schema": "benchmark-cases/v1",
        "mode": mode,
        "seed": seed,
        "max_cases": max_cases,
        "case_count": len(records),
        "source_sessions": source_sessions,
        "excluded_sessions": sorted(excluded),
        "held_out": held_out,
    }
    by_session = {
        session: sum(1 for case in records if case["source_session"] == session)
        for session in source_sessions
    }
    coverage = {
        "case_count": len(records),
        "source_sessions": len(source_sessions),
        "by_session": by_session,
    }
    try:
        output.mkdir(parents=True, exist_ok=False)
        with (output / "cases.jsonl").open("x", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record, sort_keys=True) + "\n")
        for name, payload in (
            ("manifest.json", manifest),
            ("coverage.json", coverage),
        ):
            with (output / name).open("x", encoding="utf-8") as stream:
                json.dump(payload, stream, indent=2, sort_keys=True)
                stream.write("\n")
    except OSError as error:
        for name in ("cases.jsonl", "manifest.json", "coverage.json"):
            path = output / name
            if path.exists():
                path.unlink()
        if output.exists():
            output.rmdir()
        raise Refusal(f"cannot write output: {error}") from error


def run(argv: list[str]) -> int:
    """Parse arguments, build the pack and print one summary line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--mode",
        default="decision-point",
        choices=("decision-point", "workspace-replay"),
    )
    parser.add_argument("--max-cases", type=int, default=20)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--exclude-session", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        if args.max_cases < 1:
            raise Refusal("max-cases must be at least 1")
        connection = load_snapshot(args.snapshot)
        try:
            excluded = set(args.exclude_session)
            cases = collect_cases(connection, args.max_cases, args.seed, excluded)
        finally:
            connection.close()
        if not cases:
            raise Refusal("no decision-point cases found")
        write_output(
            args.output,
            cases,
            args.mode,
            args.seed,
            args.max_cases,
            excluded,
            args.snapshot,
        )
    except Refusal as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"cases: {len(cases)}")
    return 0


def main() -> int:
    """Run from the process arguments."""
    return run(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
