# ruff: noqa: CPY001, EM101, EM102, TRY003, TRY301, T201, S603, PLR0913, PLR0917, C901, PLR0915, PLR0912, N818, PERF401, E501, D401, B007, RUF100, INP001, PLR0911, S101
# mypy: disable-error-code="misc,var-annotated,arg-type,index"
"""Build a contract-probe benchmark pack from a probe configuration."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CASE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
CHECK_KINDS = (
    "observation_equals",
    "observation_contains_all",
    "observation_forbidden",
)


class Refusal(Exception):
    """The probe configuration cannot be turned into a safe frozen pack."""


def safe_relative(value: object) -> str:
    """Return a path relative to the workspace or refuse it."""
    if not isinstance(value, str) or value.startswith("/"):
        raise Refusal(f"unsafe relative path: {value!r}")
    parts = value.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise Refusal(f"unsafe relative path: {value!r}")
    return value


def validate_check(check: object) -> dict[str, object]:
    """Validate one oracle check and return it unchanged."""
    if not isinstance(check, dict):
        raise Refusal("oracle check must be an object")
    kind = check.get("kind")
    if kind not in CHECK_KINDS:
        raise Refusal(f"unknown oracle check kind: {kind!r}")
    path = check.get("path")
    if not isinstance(path, str) or not path:
        raise Refusal("oracle check lacks path")
    if kind == "observation_equals":
        if "equals" not in check:
            raise Refusal("observation_equals check lacks equals")
    else:
        values = check.get("values")
        if (
            not isinstance(values, list)
            or not values
            or not all(isinstance(item, str) for item in values)
        ):
            raise Refusal("oracle check requires non-empty string values")
    return check


def validate_input(value: object) -> dict[str, object]:
    """Validate the visible adapter input."""
    if not isinstance(value, dict):
        raise Refusal("case input must be an object")
    files = value.get("files_b64")
    if not isinstance(files, dict):
        raise Refusal("case input lacks files_b64")
    for name, payload in files.items():
        safe_relative(name)
        if not isinstance(payload, str):
            raise Refusal("fixture payload must be base64 text")
    command = value.get("command")
    if (
        not isinstance(command, list)
        or not command
        or not all(isinstance(item, str) and item for item in command)
    ):
        raise Refusal("case input requires a non-empty string command list")
    queries = value.get("sqlite_queries", {})
    if not isinstance(queries, dict):
        raise Refusal("sqlite_queries must be an object")
    for name, query in queries.items():
        if not isinstance(query, dict):
            raise Refusal("sqlite query must be an object")
        safe_relative(query.get("file"))
        if not isinstance(query.get("sql"), str) or not query.get("sql"):
            raise Refusal("sqlite query requires sql text")
    return value


def load_config(path: Path) -> dict[str, object]:
    """Read and validate one probe configuration file."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise Refusal(f"cannot read probe configuration: {error}") from error
    if not isinstance(value, dict):
        raise Refusal("probe configuration must be an object")
    if value.get("schema") != "benchmark-probe-config/v1":
        raise Refusal("unsupported probe configuration schema")
    benchmark_id = value.get("benchmark_id")
    if not isinstance(benchmark_id, str) or not benchmark_id:
        raise Refusal("probe configuration lacks benchmark_id")
    proposal = value.get("proposal_sessions", [])
    if not isinstance(proposal, list) or not all(
        isinstance(item, str) for item in proposal
    ):
        raise Refusal("proposal_sessions must be a string list")
    cases = value.get("cases")
    if not isinstance(cases, list) or not cases:
        raise Refusal("probe configuration requires at least one case")
    seen: set[str] = set()
    cleaned: list[dict[str, object]] = []
    for raw in cases:
        if not isinstance(raw, dict):
            raise Refusal("probe case must be an object")
        identifier = raw.get("id")
        if not isinstance(identifier, str) or not CASE_ID.fullmatch(identifier):
            raise Refusal(f"unsafe case id: {identifier!r}")
        if identifier in seen:
            raise Refusal(f"duplicate case id: {identifier}")
        seen.add(identifier)
        source = raw.get("source_session", "")
        if not isinstance(source, str):
            raise Refusal("source_session must be text")
        if source and source in proposal:
            raise Refusal("case source overlaps proposal sessions")
        probe_input = validate_input(raw.get("input"))
        oracle = raw.get("oracle")
        if not isinstance(oracle, dict):
            raise Refusal("probe case lacks oracle")
        checks = oracle.get("checks")
        if not isinstance(checks, list) or not checks:
            raise Refusal("probe oracle requires checks")
        cleaned.append(
            {
                "id": identifier,
                "title": str(raw.get("title", "")),
                "source_session": source,
                "input": probe_input,
                "checks": [validate_check(check) for check in checks],
            }
        )
    return {
        "benchmark_id": benchmark_id,
        "proposal_sessions": proposal,
        "cases": cleaned,
    }


def write_output(output: Path, config: dict[str, object]) -> None:
    """Write visible cases, hidden oracles and manifest exclusively."""
    cases = config["cases"]
    assert isinstance(cases, list)
    if output.exists():
        raise Refusal(f"output already exists: {output}")
    manifest = {
        "schema": "benchmark-probe-pack/v1",
        "benchmark_id": config["benchmark_id"],
        "case_count": len(cases),
        "case_ids": [case["id"] for case in cases],
        "proposal_sessions": config["proposal_sessions"],
        "held_out": True,
    }
    try:
        output.mkdir(parents=True, exist_ok=False)
        with (output / "cases.jsonl").open("x", encoding="utf-8") as stream:
            for case in cases:
                visible = {
                    "schema": "benchmark-case/v2",
                    "id": case["id"],
                    "lane": "contract-probe",
                    "input": case["input"],
                }
                stream.write(json.dumps(visible, sort_keys=True) + "\n")
        oracles = {case["id"]: case["checks"] for case in cases}
        with (output / "oracles.json").open("x", encoding="utf-8") as stream:
            json.dump(oracles, stream, indent=2, sort_keys=True)
            stream.write("\n")
        with (output / "manifest.json").open("x", encoding="utf-8") as stream:
            json.dump(manifest, stream, indent=2, sort_keys=True)
            stream.write("\n")
    except OSError as error:
        for name in ("cases.jsonl", "oracles.json", "manifest.json"):
            path = output / name
            if path.exists():
                path.unlink()
        if output.exists():
            output.rmdir()
        raise Refusal(f"cannot write probe pack: {error}") from error


def run(argv: list[str]) -> int:
    """Build one probe pack and print the case count."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        write_output(args.output, config)
    except Refusal as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"probe cases: {len(config['cases'])}")
    return 0


def main() -> int:
    """Run from process arguments."""
    return run(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
