# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Edit named JSONC fields in place, keeping every other source byte."""

import json

from tools.workflow_agents.errors import ConfigError
from tools.workflow_agents.jsonc import (
    JsoncParser,
    Member,
    ObjectValue,
    Value,
    decode,
)

MANAGED_DEFAULT = "workflow-planner"
OWNED_PATHS = (
    ("default_agent",),
    ("agents", "plan", "disabled"),
    ("agents", "build", "disabled"),
)
RELEASABLE_PATHS = (("agents", "plan", "disabled"), ("agents", "build", "disabled"))
CLOSERS = {"}", "]"}
AGENTS_BLOCK = (
    '{\n    "plan": { "disabled": true },\n    "build": { "disabled": true }\n  }'
)
Edit = tuple[int, int, str]


def member(obj: ObjectValue, name: str) -> "Member | None":
    """Return the member called name, or None."""
    return next((item for item in obj.members if item.key == name), None)


def indent_at(text: str, position: int) -> str:
    """Return the leading blanks of the line holding position."""
    line_start = text.rfind("\n", 0, position) + 1
    line = text[line_start:position]
    return line[: len(line) - len(line.lstrip())]


def object_entry(name: str, rendered_value: str) -> str:
    """Render one `"name": value` entry."""
    return f"{json.dumps(name)}: {rendered_value}"


def object_insert(text: str, obj: ObjectValue, entries: list[str]) -> tuple[int, str]:
    """Return the offset and text that append entries before obj's closing brace."""
    parent_indent = indent_at(text, obj.close.start)
    child_indent = parent_indent + "  "
    rendered_entries = (",\n" + child_indent).join(entries)
    if not obj.members:
        return obj.close.start, f"\n{child_indent}{rendered_entries}\n{parent_indent}"
    separator = "\n" if obj.members[-1].comma else ",\n"
    return (
        obj.close.start,
        f"{separator}{child_indent}{rendered_entries}\n{parent_indent}",
    )


def apply_edits(text: str, edits: list[Edit]) -> str:
    """Apply (start, end, replacement) edits from the last offset backwards."""
    for start, end, replacement in sorted(edits, reverse=True):
        text = text[:start] + replacement + text[end:]
    return text


def _agent_edits(original: str, agent_object: ObjectValue) -> list[Edit]:
    """Return the edits that disable the plan and build agents."""
    edits: list[Edit] = []
    missing_agents: list[str] = []
    for agent_name in ("plan", "build"):
        agent = member(agent_object, agent_name)
        if agent is None:
            missing_agents.append(object_entry(agent_name, '{ "disabled": true }'))
            continue
        if agent.value.object_value is None:
            message = f"agents.{agent_name} must be an object"
            raise ConfigError(message)
        disabled = member(agent.value.object_value, "disabled")
        if disabled is None:
            position, insertion = object_insert(
                original, agent.value.object_value, [object_entry("disabled", "true")]
            )
            edits.append((position, position, insertion))
        else:
            edits.append((disabled.value.start, disabled.value.end, "true"))
    if missing_agents:
        position, insertion = object_insert(original, agent_object, missing_agents)
        edits.append((position, position, insertion))
    return edits


def managed_document(original: str) -> str:
    """Return original with the harness default agent and disabled builtins."""
    root = JsoncParser(original).parse()
    if root.object_value is None:
        message = "the top-level JSONC value must be an object"
        raise ConfigError(message)
    root_object = root.object_value
    edits: list[Edit] = []
    default = member(root_object, "default_agent")
    if default:
        edits.append(
            (default.value.start, default.value.end, json.dumps(MANAGED_DEFAULT))
        )
    agents = member(root_object, "agents")
    root_entries: list[str] = []
    if default is None:
        root_entries.append(object_entry("default_agent", json.dumps(MANAGED_DEFAULT)))
    if agents is None:
        root_entries.append(object_entry("agents", AGENTS_BLOCK))
    else:
        if agents.value.object_value is None:
            message = "agents must be an object"
            raise ConfigError(message)
        edits.extend(_agent_edits(original, agents.value.object_value))
    if root_entries:
        position, insertion = object_insert(original, root_object, root_entries)
        edits.append((position, position, insertion))
    result = apply_edits(original, edits)
    JsoncParser(result).parse()
    return result


def semantic(raw: str) -> object:
    """Decode JSONC without changing its source representation."""
    JsoncParser(raw).parse()
    tokens = list(JsoncParser(raw).tokens())
    following = [token.kind for token in tokens[1:]] + ["end"]
    return decode(
        " ".join(
            raw[token.start : token.end]
            for token, after in zip(tokens, following)
            # Every other token kind sorts after "," and one-character strings
            # are cached objects, so `>` and `is not` give the same result.
            # pragma: no mutate  equivalent: NotEq_Gt, NotEq_IsNot: see above
            if token.kind != "," or after not in CLOSERS
        )
    )


def _object(value: Value) -> ObjectValue:
    """Return the value's object, which every path parent must be."""
    if value.object_value is None:
        message = "configuration parent must be an object"
        raise ConfigError(message)
    return value.object_value


def locate(text: str, path: tuple[str, ...]) -> "tuple[ObjectValue, Member | None]":
    """Return the object that holds path's last name and that member, if any.

    When a parent is missing, return the object that lacks it and None.
    """
    value = JsoncParser(text).parse()
    if not path:
        message = "empty ownership path"
        raise ConfigError(message)
    *parents, name = path
    for parent in parents:
        obj = _object(value)
        item = member(obj, parent)
        if item is None:
            return obj, None
        value = item.value
    obj = _object(value)
    return obj, member(obj, name)


def raw_field(text: str, path: tuple[str, ...]) -> "str | None":
    """Return the source text of the value at path, or None when absent."""
    _, item = locate(text, path)
    return text[item.value.start : item.value.end] if item else None


def set_field(text: str, path: tuple[str, ...], raw: "str | None") -> str:
    """Set the value at path to raw, or remove the member when raw is None."""
    # Create ancestors individually so their ownership can be recorded separately.
    for depth in range(1, len(path)):
        prefix = path[:depth]
        if raw_field(text, prefix) is None:
            if raw is None:
                return text
            text = set_field(text, prefix, "{}")
    obj, item = locate(text, path)
    if item:
        if raw is not None:
            return apply_edits(text, [(item.value.start, item.value.end, raw)])
        edits = [(item.start, item.value.end, "")]
        if item.comma:
            edits.append((item.comma.start, item.comma.end, ""))
        else:
            index = obj.members.index(item)
            comma = obj.members[index - 1].comma if index else None
            if comma:
                edits.append((comma.start, comma.end, ""))
        return apply_edits(text, edits)
    if raw is None:
        return text
    position, insertion = object_insert(text, obj, [object_entry(path[-1], raw)])
    return apply_edits(text, [(position, position, insertion)])
