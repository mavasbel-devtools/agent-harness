# ruff: noqa: CPY001, EM101, EM102, TRY003, TRY301, T201, S603, PLR0913, PLR0917, C901, PLR0915, PLR0912, N818, PERF401, E501, D401, B007, RUF100, INP001, PLR0911, S101
# mypy: disable-error-code="misc,var-annotated,arg-type,index"
"""Contract-probe adapter: run one declared argv command in a fresh workspace."""

from __future__ import annotations

import argparse
import base64
import binascii
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

TEXT_LIMIT = 2000


class Refusal(Exception):
    """The adapter input is unsafe or malformed."""


def safe_relative(value: object) -> str:
    """Return a workspace-relative path or refuse traversal."""
    if not isinstance(value, str) or value.startswith("/"):
        raise Refusal(f"unsafe relative path: {value!r}")
    parts = value.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise Refusal(f"unsafe relative path: {value!r}")
    return value


def write_result(path: Path, payload: dict[str, object]) -> None:
    """Write one adapter result exclusively."""
    with path.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True)
        stream.write("\n")


def materialize(files: object, workspace: Path) -> None:
    """Decode fixture files into the fresh workspace."""
    if not isinstance(files, dict):
        raise Refusal("case input lacks files_b64")
    for name, encoded in files.items():
        relative = safe_relative(name)
        if not isinstance(encoded, str):
            raise Refusal("fixture payload must be base64 text")
        try:
            data = base64.b64decode(encoded, validate=True)
        except binascii.Error as error:
            raise Refusal(f"invalid base64 fixture: {name}") from error
        target = workspace / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def run_command(
    command: object, workspace: Path, arm_dir: str, timeout: float
) -> dict[str, object]:
    """Run the declared argv list without a shell and capture observations."""
    if (
        not isinstance(command, list)
        or not command
        or not all(isinstance(item, str) and item for item in command)
    ):
        raise Refusal("case input requires a non-empty string command list")
    argv = [item.replace("{arm}", arm_dir) for item in command]
    environment = dict(
        os.environ,
        BENCHMARK_WORKSPACE=str(workspace),
        BENCHMARK_ARM_DIR=arm_dir,
    )
    try:
        completed = subprocess.run(
            argv,
            cwd=workspace,
            env=environment,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"exit_code": None, "stdout": "", "stderr": "", "timeout": True}
    return {
        "exit_code": completed.returncode,
        "stdout": completed.stdout[:TEXT_LIMIT],
        "stderr": completed.stderr[:TEXT_LIMIT],
        "timeout": False,
    }


def run_queries(queries: object, workspace: Path) -> dict[str, object]:
    """Run declared read-only SQLite queries over workspace files."""
    if not isinstance(queries, dict):
        raise Refusal("sqlite_queries must be an object")
    results: dict[str, object] = {}
    for name, query in queries.items():
        if not isinstance(query, dict):
            raise Refusal("sqlite query must be an object")
        relative = safe_relative(query.get("file"))
        sql = query.get("sql")
        if not isinstance(sql, str) or not sql:
            raise Refusal("sqlite query requires sql text")
        target = workspace / relative
        try:
            connection = sqlite3.connect(
                f"{target.resolve().as_uri()}?mode=ro", uri=True
            )
            try:
                rows = connection.execute(sql).fetchall()
            finally:
                connection.close()
        except sqlite3.Error as error:
            results[str(name)] = {"error": f"sqlite query {name} failed: {error}"}
            continue
        results[str(name)] = [list(row) for row in rows]
    return results


def execute(case_path: Path, workspace: Path) -> dict[str, object]:
    """Run one visible probe case and return its evidence."""
    try:
        case = json.loads(case_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise Refusal(f"cannot read visible case: {error}") from error
    if not isinstance(case, dict) or case.get("lane") != "contract-probe":
        raise Refusal("adapter accepts only contract-probe cases")
    probe_input = case.get("input")
    if not isinstance(probe_input, dict):
        raise Refusal("case input must be an object")
    workspace.mkdir(parents=True, exist_ok=True)
    materialize(probe_input.get("files_b64"), workspace)
    timeout = case.get("timeout_seconds", 30.0)
    if (
        not isinstance(timeout, (int, float))
        or isinstance(timeout, bool)
        or timeout <= 0
    ):
        raise Refusal("timeout_seconds must be positive")
    arm_dir = os.environ.get("BENCHMARK_ARM_DIR", "")
    if not arm_dir:
        raise Refusal("BENCHMARK_ARM_DIR is missing")
    observations = run_command(probe_input.get("command"), workspace, arm_dir, timeout)
    observations["sqlite"] = run_queries(
        probe_input.get("sqlite_queries", {}), workspace
    )
    return {
        "schema": "benchmark-result/v1",
        "case_id": case.get("id", ""),
        "status": "timeout" if observations.get("timeout") else "ok",
        "observations": observations,
    }


# pragma: no mutate equivalent: BitOr_Add, BitOr_Sub, BitOr_Mul, BitOr_Div, BitOr_FloorDiv, BitOr_Mod, BitOr_Pow, BitOr_RShift, BitOr_LShift, BitOr_BitAnd, BitOr_BitXor: from __future__ import annotations postpones the annotation, so the union operator never executes
def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--workspace", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.result.exists():
        print("error: result already exists", file=sys.stderr)
        return 2
    try:
        payload = execute(args.case, args.workspace)
    except Refusal as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    write_result(args.result, payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
