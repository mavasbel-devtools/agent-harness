# ruff: noqa: CPY001
"""Scenario tags of the test suites compared with the scenario register."""

from __future__ import annotations

import ast
import csv
import io
import re

TIERS = ("unit", "component", "e2e")
POLARITIES = ("positive", "negative")
_USE_CASE_ID = re.compile(
    r"([a-z0-9-]+)/([a-z0-9-]+)/(unit|component|e2e)/(positive|negative)"
)
_LIVE_ID = re.compile(r"live/([a-z0-9-]+)/(positive|negative)")
_PYTHON_TAG = re.compile(r"\s*Scenario:\s+(\S+)\s*")
_SHELL_TAG = re.compile(r"\s*#\s*Scenario:\s+(\S+)\s*")


def parse_register(text: str) -> list[dict[str, str]]:
    """Read the `id<TAB>test` register; raise ValueError when malformed."""
    rows = list(csv.reader(io.StringIO(text), delimiter="\t", quoting=csv.QUOTE_NONE))
    if not rows or rows[0] != ["id", "test"]:
        msg = "scenario register: the header must be 'id<TAB>test'"
        raise ValueError(msg)
    for number, row in enumerate(rows[1:], 2):
        if len(row) != 2 or not all(row):  # noqa: PLR2004 - two columns
            msg = f"scenario register: line {number}: expected two non-empty fields"
            raise ValueError(msg)
    return [{"id": row[0], "test": row[1]} for row in rows[1:]]


def scenario_tags(sources: dict[str, str]) -> dict[str, list[str]]:
    """Return each scenario id and the tests that carry its tag.

    `sources` maps a test file path to its text. A Python test carries a
    `Scenario: {id}` line in its docstring; a shell test a `# Scenario: {id}`
    comment line.
    """
    tags: dict[str, list[str]] = {}
    for path in sorted(sources):
        text = sources[path]
        found: list[tuple[str, str]] = []
        if path.endswith(".py"):
            try:
                tree = ast.parse(text, filename=path)
            except SyntaxError as error:
                msg = f"{path}: {error.msg}"
                raise ValueError(msg) from error
            for node in ast.walk(tree):
                if isinstance(
                    node, (ast.FunctionDef, ast.AsyncFunctionDef)
                ) and node.name.startswith("test"):
                    docstring = ast.get_docstring(node) or ""
                    found.extend(
                        (match[1], f"{path}::{node.name}")
                        for match in map(_PYTHON_TAG.fullmatch, docstring.splitlines())
                        if match
                    )
        else:
            found.extend(
                (match[1], f"{path}:{number}")
                for number, match in enumerate(
                    map(_SHELL_TAG.fullmatch, text.splitlines()), 1
                )
                if match
            )
        for scenario, test in found:
            tags.setdefault(scenario, []).append(test)
    return tags


def _required(ids: list[str]) -> list[str]:
    """Return every id the register must hold, given the ids it holds."""
    required: list[str] = []
    for scenario in ids:
        use_case = _USE_CASE_ID.fullmatch(scenario)
        live = _LIVE_ID.fullmatch(scenario)
        if use_case:
            required.extend(
                f"{use_case[1]}/{use_case[2]}/{tier}/{polarity}"
                for tier in TIERS
                for polarity in POLARITIES
            )
        elif live:
            required.extend(f"live/{live[1]}/{polarity}" for polarity in POLARITIES)
    return sorted(set(required))


def missing(register: list[dict[str, str]], tags: dict[str, list[str]]) -> list[str]:
    """Return one line per granularity defect; empty when complete."""
    ids = [row["id"] for row in register]
    defects = [
        f"register id {scenario} is malformed"
        for scenario in ids
        if not (_USE_CASE_ID.fullmatch(scenario) or _LIVE_ID.fullmatch(scenario))
    ]
    # One scenario may map to several tests; only an identical row repeats.
    rows = [(row["id"], row["test"]) for row in register]
    defects.extend(
        f"register row {scenario} {test} is listed twice"
        for scenario, test in sorted(
            {row for index, row in enumerate(rows) if row in rows[:index]}
        )
    )
    defects.extend(
        f"register id {scenario} has no Scenario tag"
        for scenario in sorted(set(ids))
        if scenario not in tags
    )
    defects.extend(
        f"tag {scenario} at {tags[scenario][0]} has no register row"
        for scenario in sorted(set(tags) - set(ids))
    )
    defects.extend(
        f"register lacks {scenario}"
        for scenario in _required(ids)
        if scenario not in ids
    )
    return defects


def summary(register: list[dict[str, str]]) -> str:
    """Return the scenario, use-case and live-dependency counts."""
    ids = [row["id"] for row in register]
    use_cases = {
        scenario.rsplit("/", 2)[0]
        for scenario in ids
        if _USE_CASE_ID.fullmatch(scenario)
    }
    live = {scenario.split("/")[1] for scenario in ids if _LIVE_ID.fullmatch(scenario)}
    counts = f"{len(ids)} scenarios, {len(use_cases)} use cases"
    return f"{counts}, {len(live)} live dependencies"
