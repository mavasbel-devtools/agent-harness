#!/usr/bin/env python3
"""Manage, release, restore and recover harness-owned OpenCode JSONC fields."""

import argparse
import fcntl
import hashlib
import json
import os
import stat
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


MANAGED_DEFAULT = "workflow-planner"
STATE_VERSION = 2
OWNED_PATHS = (("default_agent",), ("agents", "plan", "disabled"), ("agents", "build", "disabled"))
RELEASABLE_PATHS = OWNED_PATHS[1:]


class ConfigError(Exception):
    """The configuration cannot be changed safely."""


class RecoveryError(ConfigError):
    """A static, credential-free recovery diagnostic suitable for the CLI."""


class PendingTransaction(RecoveryError):
    """A durable transaction requires explicit recovery."""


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
    start: int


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
                        members.append(Member(key, value, comma, key_token.start))
                        break
                members.append(Member(key, value, comma, key_token.start))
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


def read_document(path: Path) -> str:
    with path.open(encoding="utf-8", newline="") as handle:
        return handle.read()


def read_state(path: Path) -> dict:
    try:
        state = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise ConfigError(f"cannot read configuration state: {error}") from error
    # None is reserved by callers for a state file that does not exist.
    if state is None:
        raise ConfigError("configuration state is invalid: null is not absent ownership")
    return state


def atomic_write(path: Path, text: str, mode: int) -> None:
    temporary = path.with_name(f".{path.name}.harness-tmp")
    try:
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    except FileExistsError as error:
        raise ConfigError(f"temporary file exists: {temporary}") from error
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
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
    try:
        descriptor = os.open(lock / "owner.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump({"pid": os.getpid()}, handle)
            handle.flush()
            os.fsync(handle.fileno())
    except Exception:
        owner = lock / "owner.json"
        if owner.exists():
            owner.unlink()
        lock.rmdir()
        raise
    return lock


def release_lock(lock: Path) -> None:
    (lock / "owner.json").unlink()
    lock.rmdir()


def semantic(raw: str):
    """Decode JSONC without changing its source representation."""
    parser = JsoncParser(raw)
    parser.parse()
    lexer = JsoncParser(raw)
    tokens = []
    while lexer.token().kind != "end":
        token = lexer.take()
        tokens.append((token.kind, raw[token.start:token.end]))
    return json.loads(" ".join(text for index, (kind, text) in enumerate(tokens)
                               if not (kind == "," and tokens[index + 1][0] in {"}", "]"})))


def locate(text: str, path: tuple[str, ...]) -> tuple[ObjectValue, Optional[Member]]:
    value = JsoncParser(text).parse()
    for index, name in enumerate(path):
        if value.object_value is None:
            raise ConfigError("configuration parent must be an object")
        obj = value.object_value
        item = member(obj, name)
        if index == len(path) - 1 or item is None:
            return obj, item if index == len(path) - 1 else None
        value = item.value
    raise ConfigError("empty ownership path")


def raw_field(text: str, path: tuple[str, ...]) -> Optional[str]:
    _, item = locate(text, path)
    return text[item.value.start:item.value.end] if item else None


def set_field(text: str, path: tuple[str, ...], raw: Optional[str]) -> str:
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
            if index and obj.members[index - 1].comma:
                comma = obj.members[index - 1].comma
                edits.append((comma.start, comma.end, ""))
        return apply_edits(text, edits)
    if raw is None:
        return text
    position, insertion = object_insert(text, obj, [object_entry(path[-1], raw)])
    return apply_edits(text, [(position, position, insertion)])


def ownership(original: str, paths: list[tuple[str, ...]], installed: str) -> dict:
    fields = []
    parents = []
    for path in paths:
        for depth in range(1, len(path)):
            prefix = list(path[:depth])
            if raw_field(original, tuple(prefix)) is None and prefix not in parents:
                parents.append(prefix)
        fields.append({"path": list(path), "original": raw_field(original, path),
                       "installed": raw_field(installed, path)})
    return {"version": STATE_VERSION, "fields": fields, "created_parents": parents}


def validate_legacy_evidence(state: dict) -> None:
    if (not isinstance(state, dict)
            or set(state) != {"version", "original", "original_exists", "original_sha256", "installed_sha256"}
            or type(state["version"]) is not int or state["version"] != 1):
        raise ConfigError("legacy configuration state has invalid fields")
    original = state["original"]
    if (not isinstance(original, str) or digest(original) != state["original_sha256"]
            or type(state["original_exists"]) is not bool
            or digest(managed_document(original)) != state["installed_sha256"]):
        raise ConfigError("legacy configuration state is invalid")


def validate_state(state: dict, current: str, allow_release=False) -> dict:
    if not isinstance(state, dict):
        raise ConfigError("configuration state is invalid")
    if type(state.get("version")) is not int:
        raise ConfigError("configuration state version is invalid")
    if "pending_transaction" in state:
        validate_transaction(state)
        raise PendingTransaction("pending configuration transaction; run recover after the lock owner exits")
    if state.get("version") == STATE_VERSION:
        allowed_keys = {"version", "fields", "created_parents", "state_sha256", "legacy_evidence",
                        "restoration_source", "released_paths", "pre_release_state"}
        if set(state) - allowed_keys:
            raise ConfigError("configuration state has unknown fields")
        payload = {key: value for key, value in state.items() if key != "state_sha256"}
        if state.get("state_sha256") != digest(json.dumps(payload, sort_keys=True)):
            raise ConfigError("configuration state checksum is invalid")
    if state.get("version") == 1:
        validate_legacy_evidence(state)
        original = state.get("original")
        legacy = state
        state = ownership(original, list(OWNED_PATHS), managed_document(original))
        state["legacy_evidence"] = legacy
        state["restoration_source"] = {"original": original, "original_exists": legacy["original_exists"],
                                       "installed_sha256": legacy["installed_sha256"]}
    if state.get("version") != STATE_VERSION:
        raise ConfigError("unsupported configuration state version")
    if "legacy_evidence" in state:
        validate_legacy_evidence(state["legacy_evidence"])
    released = state.get("released_paths", [])
    if released != [] and released != [list(path) for path in RELEASABLE_PATHS]:
        raise ConfigError("configuration released paths are invalid")
    historical = state.get("pre_release_state")
    if released:
        if not isinstance(historical, str):
            raise ConfigError("configuration release evidence is missing")
        try:
            previous = json.loads(historical)
        except json.JSONDecodeError as error:
            raise ConfigError("configuration release evidence is invalid") from error
        if (not isinstance(previous, dict) or previous.get("version") not in (1, STATE_VERSION)
                or "released_paths" in previous or "pre_release_state" in previous):
            raise ConfigError("configuration release evidence is invalid")
        if previous["version"] == 1:
            validate_legacy_evidence(previous)
        else:
            # Check historical state against its own recorded installed values,
            # not against the now user-owned builtin settings.
            historical_document = "{}"
            historical_fields = previous.get("fields")
            if not isinstance(historical_fields, list):
                raise ConfigError("configuration release evidence is invalid")
            for field in historical_fields:
                if (not isinstance(field, dict) or not isinstance(field.get("path"), list)
                        or not field["path"] or not all(isinstance(part, str) for part in field["path"])
                        or not isinstance(field.get("installed"), str)):
                    raise ConfigError("configuration release evidence is invalid")
                historical_document = set_field(historical_document, tuple(field["path"]), field["installed"])
            validate_state(previous, historical_document)
    elif historical is not None or "released_paths" in state:
        raise ConfigError("configuration release evidence has no released paths")
    if allow_release:
        for path in RELEASABLE_PATHS:
            if raw_field(current, path) is not None:
                raise ConfigError("both builtin disabled fields must be absent before release")
    source = state.get("restoration_source")
    if source is not None:
        if (not isinstance(source, dict) or set(source) != {"original", "original_exists", "installed_sha256"}
                or not isinstance(source.get("original"), str)
                or type(source.get("original_exists")) is not bool
                or not isinstance(source.get("installed_sha256"), str)):
            raise ConfigError("configuration restoration source is invalid")
        JsoncParser(source["original"]).parse()
    fields = state.get("fields")
    parents = state.get("created_parents")
    allowed = set(OWNED_PATHS) | {("mcp", "servers", "drawio")}
    if not isinstance(fields, list) or not isinstance(parents, list):
        raise ConfigError("configuration state is invalid")
    seen = set()
    for field in fields:
        if (not isinstance(field, dict) or set(field) != {"path", "original", "installed"}
                or not isinstance(field.get("path"), list)):
            raise ConfigError("configuration state is invalid")
        path = tuple(field["path"])
        if not all(isinstance(part, str) for part in path) or path not in allowed or path in seen:
            raise ConfigError("configuration ownership path is invalid")
        seen.add(path)
        original, installed = field.get("original"), field.get("installed")
        if "original" not in field or (original is not None and not isinstance(original, str)) or not isinstance(installed, str):
            raise ConfigError("configuration state is invalid")
        if original is not None:
            semantic(original)
        semantic(installed)
        if list(path) in released or (allow_release and path in RELEASABLE_PATHS):
            continue
        actual = raw_field(current, path)
        if actual is None or semantic(actual) != semantic(installed):
            raise ConfigError("harness-owned configuration field changed: " + ".".join(path))
    if not set(OWNED_PATHS).issubset(seen):
        raise ConfigError("configuration ownership fields are missing")
    valid_parents = {path[:depth] for path in seen for depth in range(1, len(path))}
    for parent in parents:
        if not isinstance(parent, list) or not all(isinstance(part, str) for part in parent) or tuple(parent) not in valid_parents:
            raise ConfigError("configuration ownership parent is invalid")
    return state


def prepare(current: str, state: Optional[dict], drawio_command=None, drawio_enabled=False):
    if drawio_enabled and drawio_command is None:
        raise ConfigError("--drawio-enabled requires --drawio-command")
    if drawio_command is not None and (not isinstance(drawio_command, list) or not drawio_command
            or not all(isinstance(arg, str) and arg for arg in drawio_command)):
        raise ConfigError("--drawio-command must be a nonempty JSON array of strings")
    if state is None:
        candidate = managed_document(current)
        state = ownership(current, list(OWNED_PATHS), candidate)
    else:
        state = validate_state(state, current)
        candidate = current
    path = ("mcp", "servers", "drawio")
    if drawio_command is not None and raw_field(candidate, path) is None:
        before = candidate
        candidate = set_field(candidate, path, json.dumps({"type": "local", "command": drawio_command,
                                                          "disabled": not drawio_enabled}))
        added = ownership(before, [path], candidate)
        state["fields"].extend(added["fields"])
        # Existing drawio ownership requires its field to exist, so this new
        # MCP ancestry cannot overlap the validated agent-field ancestry.
        state["created_parents"].extend(added["created_parents"])
    return candidate, state


def render_state(state: dict) -> str:
    payload = {key: value for key, value in state.items() if key != "state_sha256"}
    payload["state_sha256"] = digest(json.dumps(payload, sort_keys=True))
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def config_image(text: Optional[str], mode: int) -> dict:
    return {"text": text, "sha256": digest(text) if text is not None else None, "mode": mode}


def validate_transaction(state: dict) -> dict:
    if (set(state) != {"version", "pending_transaction", "state_sha256"}
            or type(state.get("version")) is not int or state["version"] != STATE_VERSION):
        raise ConfigError("configuration transaction state is invalid")
    payload = {key: value for key, value in state.items() if key != "state_sha256"}
    if state["state_sha256"] != digest(json.dumps(payload, sort_keys=True)):
        raise ConfigError("configuration transaction checksum is invalid")
    transaction = state["pending_transaction"]
    if (not isinstance(transaction, dict)
            or set(transaction) != {"phase", "operation", "before_config", "after_config", "before_state", "after_state"}
            or transaction["phase"] != "pending" or transaction["operation"] not in ("apply", "restore")):
        raise ConfigError("configuration transaction is invalid")
    for name in ("before_config", "after_config"):
        image = transaction[name]
        if (not isinstance(image, dict) or set(image) != {"text", "sha256", "mode"}
                or type(image["mode"]) is not int or not 0 <= image["mode"] <= 0o7777):
            raise ConfigError("configuration transaction image is invalid")
        text = image["text"]
        if text is None:
            if image["sha256"] is not None:
                raise ConfigError("configuration transaction image is invalid")
        elif not isinstance(text, str) or digest(text) != image["sha256"]:
            raise ConfigError("configuration transaction image is invalid")
        else:
            JsoncParser(text).parse()
    for phase in ("before", "after"):
        raw = transaction[phase + "_state"]
        if raw is not None:
            if not isinstance(raw, str) or transaction[phase + "_config"]["text"] is None:
                raise ConfigError("configuration transaction evidence is invalid")
            try:
                evidence = json.loads(raw)
            except json.JSONDecodeError as error:
                raise ConfigError("configuration transaction evidence is invalid") from error
            if not isinstance(evidence, dict) or "pending_transaction" in evidence:
                raise ConfigError("configuration transaction evidence is invalid")
            validate_state(evidence, transaction[phase + "_config"]["text"])
    if ((transaction["operation"] == "apply" and transaction["after_state"] is None)
            or (transaction["operation"] == "restore" and
                (transaction["before_state"] is None or transaction["after_state"] is not None))):
        raise ConfigError("configuration transaction operation is invalid")
    return transaction


def unlink_durable(path: Path) -> None:
    path.unlink()
    descriptor = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def write_config_image(config: Path, image: dict) -> None:
    actual = read_document(config) if config.exists() else None
    if actual == image["text"]:
        return
    if image["text"] is None:
        unlink_durable(config)
    else:
        atomic_write(config, image["text"], image["mode"])


def write_state_image(state_path: Path, raw: Optional[str]) -> None:
    actual = read_document(state_path) if state_path.exists() else None
    if actual == raw:
        return
    if raw is None:
        unlink_durable(state_path)
    else:
        atomic_write(state_path, raw, 0o600)


def commit_transaction(config: Path, state_path: Path, transaction: dict) -> None:
    transaction = dict(transaction, phase="pending")
    journal = render_state({"version": STATE_VERSION, "pending_transaction": transaction})
    # The journal is durable before either configuration or final ownership state.
    # BaseException intentionally leaves this evidence for explicit recovery.
    try:
        atomic_write(state_path, journal, 0o600)
        transaction_matches(config, transaction)
        write_config_image(config, transaction["after_config"])
        write_state_image(state_path, transaction["after_state"])
    except Exception:
        # Unknown edits are never overwritten, even while handling another error.
        transaction_matches(config, transaction)
        write_config_image(config, transaction["before_config"])
        write_state_image(state_path, transaction["before_state"])
        raise


def validate_paths(config: Path, state_path: Path, preflight=False, recovery=False) -> None:
    if config.resolve() == state_path.resolve():
        raise ConfigError("configuration and state paths must differ")
    for path in (config, state_path):
        if path.is_symlink():
            raise ConfigError("configuration and state must not be symbolic links")
        if path.with_name(f".{path.name}.harness-tmp").exists():
            raise RecoveryError("unfinished atomic file needs manual verification; recovery refused")
    if not recovery and state_path.exists():
        state = read_state(state_path)
        if isinstance(state, dict) and "pending_transaction" in state:
            validate_transaction(state)
            raise PendingTransaction("pending configuration transaction; run recover after the lock owner exits")
    if preflight and (config.parent / ".agent-harness-workflow-lock").exists():
        raise RecoveryError("configuration lock exists; inspect its owner before explicit recovery")


def check(config: Path, state_path: Path, drawio_command=None, drawio_enabled=False) -> str:
    validate_paths(config, state_path, preflight=True)
    current = read_document(config) if config.exists() else "{}\n"
    if state_path.exists() and not config.exists():
        raise ConfigError("configuration file is missing after installation")
    prepare(current, read_state(state_path) if state_path.exists() else None, drawio_command, drawio_enabled)
    return "preflight passed"


def restored_document(current: str, state: dict) -> Optional[str]:
    source = state.get("restoration_source")
    released = state.get("released_paths", [])
    if source and not released and digest(current) == source["installed_sha256"]:
        return source["original"] if source["original_exists"] else None
    candidate = current
    for field in state["fields"]:
        if field["path"] in released:
            continue
        candidate = set_field(candidate, tuple(field["path"]), field["original"])
    for path in sorted(state["created_parents"], key=len, reverse=True):
        if any(released_path[:len(path)] == path for released_path in released):
            continue
        raw = raw_field(candidate, tuple(path))
        if raw is not None and semantic(raw) == {} and "//" not in raw and "/*" not in raw:
            candidate = set_field(candidate, tuple(path), None)
    JsoncParser(candidate).parse()
    return candidate


def check_restore(config: Path, state_path: Path) -> str:
    validate_paths(config, state_path, preflight=True)
    if not state_path.exists():
        return "nothing to restore"
    if not config.exists():
        raise ConfigError("configuration file is missing after installation")
    current = read_document(config)
    restored_document(current, validate_state(read_state(state_path), current))
    return "restore preflight passed"


def release_absent_builtins(config: Path, state_path: Path) -> str:
    """Explicitly relinquish only the two missing builtin disabled fields."""
    validate_paths(config, state_path)
    lock = with_lock(config.parent)
    try:
        if not config.exists() or not state_path.exists():
            raise ConfigError("release requires an existing configuration and ownership state")
        current = read_document(config)
        previous = read_document(state_path)
        state = validate_state(read_state(state_path), current, allow_release=True)
        if state.get("released_paths"):
            return "builtin disabled fields already released"
        state["released_paths"] = [list(path) for path in RELEASABLE_PATHS]
        state["pre_release_state"] = previous
        state.pop("state_sha256", None)
        state["state_sha256"] = digest(json.dumps(state, sort_keys=True))
        try:
            atomic_write(state_path, json.dumps(state, indent=2, sort_keys=True) + "\n", 0o600)
        except Exception:
            if read_document(state_path) != previous:
                atomic_write(state_path, previous, 0o600)
            raise
        return "builtin disabled fields released; configuration unchanged"
    finally:
        release_lock(lock)


def apply(config: Path, state_path: Path, drawio_command=None, drawio_enabled=False) -> str:
    validate_paths(config, state_path)
    lock = with_lock(config.parent)
    try:
        existed = config.exists()
        current = read_document(config) if existed else "{}\n"
        previous_state = read_document(state_path) if state_path.exists() else None
        if previous_state is not None and not existed:
            raise ConfigError("configuration file is missing after installation")
        candidate, state = prepare(current, read_state(state_path) if previous_state is not None else None,
                                   drawio_command, drawio_enabled)
        if previous_state is None:
            state["restoration_source"] = {"original": current, "original_exists": existed,
                                           "installed_sha256": digest(candidate)}
        elif digest(current) == state.get("restoration_source", {}).get("installed_sha256"):
            state["restoration_source"]["installed_sha256"] = digest(candidate)
        rendered = render_state(state)
        if candidate == current and rendered == previous_state:
            return "already applied"
        mode = stat.S_IMODE(config.stat().st_mode) if existed else 0o600
        commit_transaction(config, state_path, {
            "operation": "apply", "before_config": config_image(current if existed else None, mode),
            "after_config": config_image(candidate, mode), "before_state": previous_state,
            "after_state": rendered,
        })
        return "applied"
    finally:
        release_lock(lock)


def restore(config: Path, state_path: Path) -> str:
    validate_paths(config, state_path)
    if not state_path.exists():
        return "nothing to restore"
    lock = with_lock(config.parent)
    try:
        if not state_path.exists():
            return "nothing to restore"
        if not config.exists():
            raise ConfigError("configuration file is missing after installation")
        current = read_document(config)
        previous_state = read_document(state_path)
        state = validate_state(read_state(state_path), current)
        candidate = restored_document(current, state)
        mode = stat.S_IMODE(config.stat().st_mode)
        commit_transaction(config, state_path, {
            "operation": "restore", "before_config": config_image(current, mode),
            "after_config": config_image(candidate, mode), "before_state": previous_state,
            "after_state": None,
        })
        return "restored"
    finally:
        release_lock(lock)


def recovery_lock(directory: Path) -> Path:
    lock = directory / ".agent-harness-workflow-lock"
    if lock.exists():
        owner_path = lock / "owner.json"
        try:
            if lock.is_symlink() or owner_path.is_symlink():
                raise ValueError("symbolic lock")
            identity = lock.stat().st_ino
            handle = owner_path.open(encoding="utf-8")
        except (OSError, ValueError) as error:
            raise RecoveryError("lock owner cannot be verified; inspect the lock manually before recovery") from error
        # Serialize recovery attempts on the old owner inode. A second recovery
        # cannot remove the replacement lock created by the first recovery.
        with handle:
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                recorded = handle.read()
                owner = json.loads(recorded)
                if (not isinstance(owner, dict) or set(owner) != {"pid"}
                        or type(owner["pid"]) is not int or owner["pid"] <= 0):
                    raise ValueError("invalid lock owner")
            except (OSError, ValueError) as error:
                raise RecoveryError("lock owner cannot be verified; inspect the lock manually before recovery") from error
            try:
                os.kill(owner["pid"], 0)
            except ProcessLookupError:
                pass
            except OSError as error:
                raise RecoveryError("lock owner exit cannot be proved; recovery refused") from error
            else:
                raise RecoveryError("configuration lock owner is still running; recovery refused")
            if (lock.stat().st_ino != identity or owner_path.stat().st_ino != os.fstat(handle.fileno()).st_ino
                    or read_document(owner_path) != recorded):
                raise RecoveryError("configuration lock changed during verification; recovery refused")
            owner_path.unlink()
            lock.rmdir()
            return with_lock(directory)
    return with_lock(directory)


def transaction_matches(config: Path, transaction: dict) -> None:
    actual = read_document(config) if config.exists() else None
    actual_digest = digest(actual) if actual is not None else None
    if not any(actual == image["text"] and actual_digest == image["sha256"]
               for image in (transaction["before_config"], transaction["after_config"])):
        raise RecoveryError("configuration differs from transaction evidence; recovery refused")


def recover(config: Path, state_path: Path) -> str:
    validate_paths(config, state_path, recovery=True)
    previous = read_document(state_path) if state_path.exists() else None
    state = read_state(state_path) if previous is not None else None
    transaction = None
    if isinstance(state, dict) and "pending_transaction" in state:
        transaction = validate_transaction(state)
        transaction_matches(config, transaction)
    elif state is not None:
        if not config.exists():
            raise ConfigError("configuration file is missing after installation")
        validate_state(state, read_document(config))
    if not config.parent.exists():
        return "no pending configuration transaction"
    lock = recovery_lock(config.parent)
    try:
        current_state = read_document(state_path) if state_path.exists() else None
        if current_state != previous:
            raise RecoveryError("configuration state changed during recovery; recovery refused")
        if transaction is None:
            return "no pending configuration transaction"
        transaction_matches(config, transaction)
        # Complete the already-authorized operation, never invent a new target.
        write_config_image(config, transaction["after_config"])
        write_state_image(state_path, transaction["after_state"])
        return "recovered pending " + transaction["operation"] + " transaction"
    finally:
        release_lock(lock)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("check", "check-restore", "apply", "restore", "release-absent-builtins", "recover"))
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--state", required=True, type=Path)
    parser.add_argument("--drawio-command")
    parser.add_argument("--drawio-enabled", action="store_true")
    args = parser.parse_args()
    try:
        drawio_command = json.loads(args.drawio_command) if args.drawio_command is not None else None
        if args.action == "restore":
            result = restore(args.config, args.state)
        elif args.action == "check-restore":
            result = check_restore(args.config, args.state)
        elif args.action == "release-absent-builtins":
            if args.drawio_command is not None or args.drawio_enabled:
                raise ConfigError("release does not accept drawio provisioning options")
            result = release_absent_builtins(args.config, args.state)
        elif args.action == "recover":
            if args.drawio_command is not None or args.drawio_enabled:
                raise ConfigError("recovery does not accept drawio provisioning options")
            result = recover(args.config, args.state)
        else:
            action = apply if args.action == "apply" else check
            result = action(args.config, args.state, drawio_command, args.drawio_enabled)
    except RecoveryError as error:
        print(f"workflow-config: {error}", file=sys.stderr)
        return 1
    except (ConfigError, OSError, ValueError, TypeError) as error:
        print(f"workflow-config: {type(error).__name__}: configuration operation failed safely", file=sys.stderr)
        return 1
    print(f"workflow-config: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
