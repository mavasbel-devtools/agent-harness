#!/usr/bin/env python3
"""Apply and restore the harness-owned OpenCode JSONC configuration values."""

import argparse
import hashlib
import json
import os
import stat
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


MANAGED_DEFAULT = "workflow-planner"
STATE_VERSION = 1


class ConfigError(Exception):
    """The configuration cannot be changed safely."""


@dataclass
class Token:
    kind: str
    start: int
    end: int


@dataclass
class Value:
    kind: str
    start: int
    end: int
    object_value: Optional["ObjectValue"] = None


@dataclass
class Member:
    key: str
    value: Value
    comma: Optional[Token]


@dataclass
class ObjectValue:
    start: int
    close: Token
    members: list[Member]


class JsoncParser:
    def __init__(self, text: str):
        self.text = text
        self.index = 0
        self.lookahead: Optional[Token] = None

    def parse(self) -> Value:
        value = self.value()
        if self.token().kind != "end":
            raise ConfigError("unexpected content after the top-level value")
        return value

    def token(self) -> Token:
        if self.lookahead is None:
            self.lookahead = self.next_token()
        return self.lookahead

    def take(self, expected: Optional[str] = None) -> Token:
        token = self.token()
        if expected and token.kind != expected:
            raise ConfigError(f"expected {expected}, found {token.kind}")
        self.lookahead = None
        return token

    def value(self) -> Value:
        token = self.token()
        if token.kind == "{":
            return self.object_value()
        if token.kind == "[":
            return self.array_value()
        if token.kind in {"string", "literal"}:
            self.take()
            try:
                json.loads(self.text[token.start : token.end])
            except json.JSONDecodeError as error:
                raise ConfigError(f"invalid JSON value: {error.msg}") from error
            return Value(token.kind, token.start, token.end)
        raise ConfigError(f"expected JSON value, found {token.kind}")

    def object_value(self) -> Value:
        opening = self.take("{")
        members: list[Member] = []
        names: set[str] = set()
        if self.token().kind != "}":
            while True:
                key_token = self.take("string")
                key = json.loads(self.text[key_token.start : key_token.end])
                if key in names:
                    raise ConfigError(f"duplicate object key {key!r}")
                names.add(key)
                self.take(":")
                value = self.value()
                comma = None
                if self.token().kind == ",":
                    comma = self.take(",")
                    if self.token().kind == "}":
                        members.append(Member(key, value, comma))
                        break
                members.append(Member(key, value, comma))
                if comma is None:
                    break
        close = self.take("}")
        obj = ObjectValue(opening.start, close, members)
        return Value("object", opening.start, close.end, obj)

    def array_value(self) -> Value:
        opening = self.take("[")
        if self.token().kind != "]":
            while True:
                self.value()
                if self.token().kind != ",":
                    break
                self.take(",")
                if self.token().kind == "]":
                    break
        close = self.take("]")
        return Value("array", opening.start, close.end)

    def next_token(self) -> Token:
        text = self.text
        while self.index < len(text):
            char = text[self.index]
            if char.isspace():
                self.index += 1
                continue
            if text.startswith("//", self.index):
                newline = text.find("\n", self.index + 2)
                self.index = len(text) if newline == -1 else newline + 1
                continue
            if text.startswith("/*", self.index):
                closing = text.find("*/", self.index + 2)
                if closing == -1:
                    raise ConfigError("unterminated block comment")
                self.index = closing + 2
                continue
            start = self.index
            if char in "{}[]:,":
                self.index += 1
                return Token(char, start, self.index)
            if char == '"':
                self.index += 1
                escaped = False
                while self.index < len(text):
                    current = text[self.index]
                    self.index += 1
                    if escaped:
                        escaped = False
                    elif current == "\\":
                        escaped = True
                    elif current == '"':
                        return Token("string", start, self.index)
                raise ConfigError("unterminated string")
            while self.index < len(text) and text[self.index] not in "{}[],:/\" \t\r\n":
                self.index += 1
            if start != self.index:
                return Token("literal", start, self.index)
            raise ConfigError(f"unexpected character {char!r}")
        return Token("end", self.index, self.index)


def member(obj: ObjectValue, name: str) -> Optional[Member]:
    return next((item for item in obj.members if item.key == name), None)


def indent_at(text: str, position: int) -> str:
    line_start = text.rfind("\n", 0, position) + 1
    line = text[line_start:position]
    return line[: len(line) - len(line.lstrip())]


def object_entry(name: str, rendered_value: str) -> str:
    return f"{json.dumps(name)}: {rendered_value}"


def object_insert(text: str, obj: ObjectValue, entries: list[str]) -> tuple[int, str]:
    parent_indent = indent_at(text, obj.close.start)
    child_indent = parent_indent + "  "
    rendered_entries = (",\n" + child_indent).join(entries)
    if not obj.members:
        return obj.close.start, f"\n{child_indent}{rendered_entries}\n{parent_indent}"
    separator = "\n" if obj.members[-1].comma else ",\n"
    return obj.close.start, f"{separator}{child_indent}{rendered_entries}\n{parent_indent}"


def apply_edits(text: str, edits: list[tuple[int, int, str]]) -> str:
    for start, end, replacement in sorted(edits, reverse=True):
        text = text[:start] + replacement + text[end:]
    return text


def managed_document(original: str) -> str:
    root = JsoncParser(original).parse()
    if root.kind != "object" or root.object_value is None:
        raise ConfigError("the top-level JSONC value must be an object")
    root_object = root.object_value
    edits: list[tuple[int, int, str]] = []
    default = member(root_object, "default_agent")
    if default:
        edits.append((default.value.start, default.value.end, json.dumps(MANAGED_DEFAULT)))

    agents = member(root_object, "agents")
    root_entries: list[str] = []
    if default is None:
        root_entries.append(object_entry("default_agent", json.dumps(MANAGED_DEFAULT)))
    if agents is None:
        root_entries.append(
            object_entry(
                "agents",
                '{\n    "plan": { "disabled": true },\n    "build": { "disabled": true }\n  }',
            )
        )
    else:
        if agents.value.kind != "object" or agents.value.object_value is None:
            raise ConfigError("agents must be an object")
        agent_object = agents.value.object_value
        missing_agents: list[str] = []
        for agent_name in ("plan", "build"):
            agent = member(agent_object, agent_name)
            if agent is None:
                missing_agents.append(object_entry(agent_name, '{ "disabled": true }'))
                continue
            if agent.value.kind != "object" or agent.value.object_value is None:
                raise ConfigError(f"agents.{agent_name} must be an object")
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
    if root_entries:
        position, insertion = object_insert(original, root_object, root_entries)
        edits.append((position, position, insertion))
    result = apply_edits(original, edits)
    JsoncParser(result).parse()
    return result


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def read_state(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise ConfigError(f"cannot read configuration state: {error}") from error


def atomic_write(path: Path, text: str, mode: int) -> None:
    temporary = path.with_name(f".{path.name}.harness-tmp")
    try:
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    except FileExistsError as error:
        raise ConfigError(f"temporary file exists: {temporary}") from error
    try:
        with os.fdopen(descriptor, "w") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    except Exception:
        if temporary.exists():
            temporary.unlink()
        raise


def with_lock(directory: Path):
    lock = directory / ".agent-harness-workflow-lock"
    try:
        lock.mkdir(mode=0o700)
    except FileExistsError as error:
        raise ConfigError(f"configuration lock exists: {lock}") from error
    return lock


def apply(config: Path, state_path: Path) -> str:
    if not config.parent.is_dir():
        raise ConfigError(f"configuration directory does not exist: {config.parent}")
    lock = with_lock(config.parent)
    try:
        current = config.read_text() if config.exists() else "{}\n"
        if state_path.exists():
            state = read_state(state_path)
            if state.get("version") != STATE_VERSION:
                raise ConfigError("unsupported configuration state version")
            if digest(current) == state.get("installed_sha256"):
                return "already applied"
            raise ConfigError("configuration changed after installation; restore or remove the state first")
        candidate = managed_document(current)
        mode = stat.S_IMODE(config.stat().st_mode) if config.exists() else 0o600
        state = {
            "version": STATE_VERSION,
            "original_exists": config.exists(),
            "original": current,
            "original_sha256": digest(current),
            "installed_sha256": digest(candidate),
        }
        atomic_write(config, candidate, mode)
        try:
            atomic_write(state_path, json.dumps(state, indent=2, sort_keys=True) + "\n", 0o600)
        except Exception:
            atomic_write(config, current, mode)
            raise
        return "applied"
    finally:
        lock.rmdir()


def restore(config: Path, state_path: Path) -> str:
    if not state_path.exists():
        return "nothing to restore"
    if not config.parent.is_dir():
        raise ConfigError(f"configuration directory does not exist: {config.parent}")
    lock = with_lock(config.parent)
    try:
        state = read_state(state_path)
        if state.get("version") != STATE_VERSION:
            raise ConfigError("unsupported configuration state version")
        if not config.exists():
            raise ConfigError("configuration file is missing after installation")
        current = config.read_text()
        if digest(current) != state.get("installed_sha256"):
            raise ConfigError("configuration changed after installation; refusing to overwrite it")
        original = state.get("original")
        if not isinstance(original, str) or digest(original) != state.get("original_sha256"):
            raise ConfigError("configuration state is invalid")
        if state.get("original_exists"):
            atomic_write(config, original, stat.S_IMODE(config.stat().st_mode))
        else:
            config.unlink()
        state_path.unlink()
        return "restored"
    finally:
        lock.rmdir()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("apply", "restore"))
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--state", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = apply(args.config, args.state) if args.action == "apply" else restore(args.config, args.state)
    except ConfigError as error:
        print(f"workflow-config: {error}", file=sys.stderr)
        return 1
    print(f"workflow-config: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
