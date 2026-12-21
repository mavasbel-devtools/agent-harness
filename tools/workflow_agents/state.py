# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Ownership state: creation, validation, migration, release, transactions."""

import hashlib
import json
from typing import cast

from tools.workflow_agents.errors import ConfigError, PendingTransaction
from tools.workflow_agents.fields import (
    OWNED_PATHS,
    RELEASABLE_PATHS,
    managed_document,
    raw_field,
    semantic,
    set_field,
)
from tools.workflow_agents.jsonc import JsoncParser, decode

STATE_VERSION = 2
LEGACY_VERSION = 1
MAX_MODE = 0o7777
DRAWIO_PATH = ("mcp", "servers", "drawio")
PENDING = "pending configuration transaction; run recover after the lock owner exits"
LEGACY_KEYS = {
    "version",
    "original",
    "original_exists",
    "original_sha256",
    "installed_sha256",
}
STATE_KEYS = {
    "version",
    "fields",
    "created_parents",
    "state_sha256",
    "legacy_evidence",
    "restoration_source",
    "released_paths",
    "pre_release_state",
}
SOURCE_KEYS = {"original", "original_exists", "installed_sha256"}
FIELD_KEYS = {"path", "original", "installed"}
TRANSACTION_KEYS = {
    "phase",
    "operation",
    "before_config",
    "after_config",
    "before_state",
    "after_state",
}
IMAGE_KEYS = {"text", "sha256", "mode"}
Record = dict[str, object]


def digest(text: str) -> str:
    """Return the SHA-256 hex digest of text encoded as UTF-8."""
    return hashlib.sha256(text.encode()).hexdigest()


def record(value: object) -> Record:
    """Return a JSON object already checked to be a dict, typed for access."""
    return cast("Record", value)


def items(value: object) -> list[object]:
    """Return a JSON array already checked to be a list, typed for access."""
    return cast("list[object]", value)


def _sealed(state: Record) -> str:
    payload = {key: value for key, value in state.items() if key != "state_sha256"}
    return digest(json.dumps(payload, sort_keys=True))


def is_int(value: object) -> bool:
    """Return whether a decoded JSON value is an integer (booleans are not)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_path(value: object) -> bool:
    return isinstance(value, list) and all(
        isinstance(part, str) for part in items(value)
    )


def _path(value: object) -> tuple[str, ...]:
    return tuple(cast("list[str]", value))


def ownership(original: str, paths: list[tuple[str, ...]], installed: str) -> Record:
    """Record each path's original and installed values and the parents created."""
    fields: list[object] = []
    parents: list[object] = []
    for path in paths:
        for depth in range(1, len(path)):
            prefix = list(path[:depth])
            if raw_field(original, tuple(prefix)) is None and prefix not in parents:
                parents.append(prefix)
        fields.append(
            {
                "path": list(path),
                "original": raw_field(original, path),
                "installed": raw_field(installed, path),
            }
        )
    return {"version": STATE_VERSION, "fields": fields, "created_parents": parents}


def validate_legacy_evidence(state: object) -> None:
    """Check a version-1 state: exact keys and both recorded digests."""
    if (
        not isinstance(state, dict)
        or set(record(state)) != LEGACY_KEYS
        or not is_int(record(state)["version"])
        # pragma: no mutate  equivalent: NotEq_IsNot: is_int above; small ints cached
        or record(state)["version"] != LEGACY_VERSION
    ):
        message = "legacy configuration state has invalid fields"
        raise ConfigError(message)
    legacy = record(state)
    original = legacy["original"]
    if (
        not isinstance(original, str)
        or digest(original) != legacy["original_sha256"]
        or not isinstance(legacy["original_exists"], bool)
        or digest(managed_document(original)) != legacy["installed_sha256"]
    ):
        message = "legacy configuration state is invalid"
        raise ConfigError(message)


def _check_envelope(state: Record) -> None:
    """Check the version type, a pending journal, and version-2 keys and seal."""
    if not is_int(state.get("version")):
        message = "configuration state version is invalid"
        raise ConfigError(message)
    if "pending_transaction" in state:
        validate_transaction(state)
        raise PendingTransaction(PENDING)
    # pragma: no mutate  equivalent: Eq_Is: an int here; CPython caches small ints
    if state["version"] == STATE_VERSION:
        if set(state) - STATE_KEYS:
            message = "configuration state has unknown fields"
            raise ConfigError(message)
        if state.get("state_sha256") != _sealed(state):
            message = "configuration state checksum is invalid"
            raise ConfigError(message)


def _migrate(state: Record) -> Record:
    """Return a version-1 state as version-2 ownership with its evidence."""
    validate_legacy_evidence(state)
    original = cast("str", state.get("original"))
    migrated = ownership(original, list(OWNED_PATHS), managed_document(original))
    migrated["legacy_evidence"] = state
    migrated["restoration_source"] = {
        "original": original,
        "original_exists": state["original_exists"],
        "installed_sha256": state["installed_sha256"],
    }
    return migrated


def _check_history(previous_text: object) -> None:
    """Check the state recorded before the builtin fields were released."""
    if not isinstance(previous_text, str):
        message = "configuration release evidence is missing"
        raise ConfigError(message)
    invalid = "configuration release evidence is invalid"
    try:
        previous = decode(previous_text)
    except json.JSONDecodeError as error:
        raise ConfigError(invalid) from error
    if (
        not isinstance(previous, dict)
        or record(previous).get("version") not in (LEGACY_VERSION, STATE_VERSION)
        or "released_paths" in record(previous)
        or "pre_release_state" in record(previous)
    ):
        raise ConfigError(invalid)
    # The version is 1, 2, 1.0, 2.0 or True here: `<=` gives the same result.
    # pragma: no mutate  equivalent: Eq_LtE: see above
    if record(previous)["version"] == LEGACY_VERSION:
        validate_legacy_evidence(previous)
        return
    # Check historical state against its own recorded installed values,
    # not against the now user-owned builtin settings.
    historical_document = "{}"
    historical_fields = record(previous).get("fields")
    if not isinstance(historical_fields, list):
        raise ConfigError(invalid)
    for field in items(historical_fields):
        if (
            not isinstance(field, dict)
            or not _is_path(record(field).get("path"))
            or not record(field)["path"]
            or not isinstance(record(field).get("installed"), str)
        ):
            raise ConfigError(invalid)
        historical_document = set_field(
            historical_document,
            _path(record(field)["path"]),
            cast("str", record(field)["installed"]),
        )
    validate_state(previous, historical_document)


def _check_release(state: Record) -> list[object]:
    """Return the released paths after checking them and their history."""
    released = state.get("released_paths", [])
    if released != [] and released != [list(path) for path in RELEASABLE_PATHS]:
        message = "configuration released paths are invalid"
        raise ConfigError(message)
    historical = state.get("pre_release_state")
    if released:
        _check_history(historical)
    elif historical is not None or "released_paths" in state:
        message = "configuration release evidence has no released paths"
        raise ConfigError(message)
    return items(released)


def _check_source(source: object) -> None:
    """Check the optional exact restoration source."""
    if (
        not isinstance(source, dict)
        or set(record(source)) != SOURCE_KEYS
        or not isinstance(record(source)["original"], str)
        or not isinstance(record(source)["original_exists"], bool)
        or not isinstance(record(source)["installed_sha256"], str)
    ):
        message = "configuration restoration source is invalid"
        raise ConfigError(message)
    JsoncParser(cast("str", record(source)["original"])).parse()


def _check_field(value: object, seen: set[tuple[str, ...]]) -> tuple[str, ...]:
    """Check one field record's shape and values; return its new, allowed path."""
    invalid = "configuration state is invalid"
    if (
        not isinstance(value, dict)
        or set(record(value)) != FIELD_KEYS
        or not isinstance(record(value)["path"], list)
    ):
        raise ConfigError(invalid)
    field = record(value)
    path = _path(field["path"])
    if (
        not _is_path(field["path"])
        or path not in {*OWNED_PATHS, *RELEASABLE_PATHS, DRAWIO_PATH}
        or path in seen
    ):
        message = "configuration ownership path is invalid"
        raise ConfigError(message)
    seen.add(path)
    original, installed = field["original"], field["installed"]
    if (original is not None and not isinstance(original, str)) or not isinstance(
        installed, str
    ):
        raise ConfigError(invalid)
    if original is not None:
        semantic(original)
    semantic(installed)
    return path


def _check_fields(
    state: Record, current: str, released: list[object], *, allow_release: bool
) -> None:
    """Check every owned field and created parent against the current document."""
    fields = state.get("fields")
    parents = state.get("created_parents")
    if not isinstance(fields, list) or not isinstance(parents, list):
        message = "configuration state is invalid"
        raise ConfigError(message)
    seen: set[tuple[str, ...]] = set()
    for value in items(fields):
        path = _check_field(value, seen)
        if list(path) in released or (allow_release and path in RELEASABLE_PATHS):
            continue
        actual = raw_field(current, path)
        installed = cast("str", record(value)["installed"])
        if actual is None or semantic(actual) != semantic(installed):
            message = "harness-owned configuration field changed: " + ".".join(path)
            raise ConfigError(message)
    if not set(OWNED_PATHS).issubset(seen):
        message = "configuration ownership fields are missing"
        raise ConfigError(message)
    valid_parents = {path[:depth] for path in seen for depth in range(1, len(path))}
    for parent in items(parents):
        if not _is_path(parent) or _path(parent) not in valid_parents:
            message = "configuration ownership parent is invalid"
            raise ConfigError(message)


def validate_state(
    state: object, current: str, *, allow_release: bool = False
) -> Record:
    """Return the checked (and, for version 1, migrated) ownership state."""
    if not isinstance(state, dict):
        message = "configuration state is invalid"
        raise ConfigError(message)
    checked = record(state)
    _check_envelope(checked)
    # pragma: no mutate  equivalent: Eq_Is: an int here; CPython caches small ints
    if checked["version"] == LEGACY_VERSION:
        checked = _migrate(checked)
    # pragma: no mutate  equivalent: NotEq_IsNot: an int here; CPython caches small ints
    if checked["version"] != STATE_VERSION:
        message = "unsupported configuration state version"
        raise ConfigError(message)
    if "legacy_evidence" in checked:
        validate_legacy_evidence(checked["legacy_evidence"])
    released = _check_release(checked)
    if allow_release:
        for path in RELEASABLE_PATHS:
            if raw_field(current, path) is not None:
                message = "both builtin disabled fields must be absent before release"
                raise ConfigError(message)
    source = checked.get("restoration_source")
    if source is not None:
        _check_source(source)
    _check_fields(checked, current, released, allow_release=allow_release)
    return checked


def _is_command(command: object) -> bool:
    return (
        isinstance(command, list)
        and bool(command)
        and all(isinstance(arg, str) and arg for arg in items(command))
    )


def prepare(
    current: str,
    state: object,
    drawio_command: object = None,
    *,
    drawio_enabled: bool = False,
) -> tuple[str, Record]:
    """Return the managed document and its ownership state.

    A None state means no ownership exists yet; otherwise the state is checked.
    """
    if drawio_enabled and drawio_command is None:
        message = "--drawio-enabled requires --drawio-command"
        raise ConfigError(message)
    if drawio_command is not None and not _is_command(drawio_command):
        message = "--drawio-command must be a nonempty JSON array of strings"
        raise ConfigError(message)
    if state is None:
        candidate = managed_document(current)
        checked = ownership(current, list(OWNED_PATHS), candidate)
    else:
        checked = validate_state(state, current)
        candidate = current
    if drawio_command is not None and raw_field(candidate, DRAWIO_PATH) is None:
        before = candidate
        server = {
            "type": "local",
            "command": drawio_command,
            "disabled": not drawio_enabled,
        }
        candidate = set_field(candidate, DRAWIO_PATH, json.dumps(server))
        added = ownership(before, [DRAWIO_PATH], candidate)
        items(checked["fields"]).extend(items(added["fields"]))
        # Existing drawio ownership requires its field to exist, so this new
        # MCP ancestry cannot overlap the validated agent-field ancestry.
        items(checked["created_parents"]).extend(items(added["created_parents"]))
    return candidate, checked


def render_state(state: Record) -> str:
    """Return the sealed state document: sorted keys, two-space indent, newline."""
    payload = {key: value for key, value in state.items() if key != "state_sha256"}
    payload["state_sha256"] = digest(json.dumps(payload, sort_keys=True))
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def config_image(text: "str | None", mode: int) -> Record:
    """Return a configuration image: text (None when absent), digest and mode."""
    return {
        "text": text,
        "sha256": digest(text) if text is not None else None,
        "mode": mode,
    }


def _check_image(image: object) -> None:
    invalid = "configuration transaction image is invalid"
    if (
        not isinstance(image, dict)
        or set(record(image)) != IMAGE_KEYS
        or not is_int(record(image)["mode"])
        or not 0 <= cast("int", record(image)["mode"]) <= MAX_MODE
    ):
        raise ConfigError(invalid)
    text = record(image)["text"]
    if text is None:
        if record(image)["sha256"] is not None:
            raise ConfigError(invalid)
    elif not isinstance(text, str) or digest(text) != record(image)["sha256"]:
        raise ConfigError(invalid)
    else:
        JsoncParser(text).parse()


def _check_evidence(raw: object, config_text: object) -> None:
    invalid = "configuration transaction evidence is invalid"
    if not isinstance(raw, str) or config_text is None:
        raise ConfigError(invalid)
    try:
        evidence = decode(raw)
    except json.JSONDecodeError as error:
        raise ConfigError(invalid) from error
    if not isinstance(evidence, dict) or "pending_transaction" in record(evidence):
        raise ConfigError(invalid)
    validate_state(evidence, cast("str", config_text))


def validate_transaction(state: Record) -> Record:
    """Return the pending transaction of a checked journal envelope."""
    if (
        set(state) != {"version", "pending_transaction", "state_sha256"}
        or not is_int(state["version"])
        # pragma: no mutate  equivalent: NotEq_IsNot: is_int above; small ints cached
        or state["version"] != STATE_VERSION
    ):
        message = "configuration transaction state is invalid"
        raise ConfigError(message)
    if state["state_sha256"] != _sealed(state):
        message = "configuration transaction checksum is invalid"
        raise ConfigError(message)
    value = state["pending_transaction"]
    if (
        not isinstance(value, dict)
        or set(record(value)) != TRANSACTION_KEYS
        or record(value)["phase"] != "pending"
        or record(value)["operation"] not in ("apply", "restore")
    ):
        message = "configuration transaction is invalid"
        raise ConfigError(message)
    transaction = record(value)
    for name in ("before_config", "after_config"):
        _check_image(transaction[name])
    for phase in ("before", "after"):
        raw = transaction[phase + "_state"]
        if raw is not None:
            _check_evidence(raw, record(transaction[phase + "_config"])["text"])
    complete = {
        "apply": transaction["after_state"] is not None,
        "restore": transaction["before_state"] is not None
        and transaction["after_state"] is None,
    }
    if not complete[str(transaction["operation"])]:
        message = "configuration transaction operation is invalid"
        raise ConfigError(message)
    return transaction


def _depth(path: object) -> int:
    return len(items(path))


def restored_document(current: str, state: Record) -> "str | None":
    """Return the document with owned fields restored; None removes the file."""
    source = state.get("restoration_source")
    released = items(state.get("released_paths", []))
    if (
        source
        and not released
        and digest(current) == record(source)["installed_sha256"]
    ):
        exact = record(source)
        return cast("str", exact["original"]) if exact["original_exists"] else None
    candidate = current
    for value in items(state["fields"]):
        field = record(value)
        if field["path"] in released:
            continue
        candidate = set_field(
            candidate, _path(field["path"]), cast("str | None", field["original"])
        )
    # Parents above a released (now user-owned) field are never removed.
    kept = {
        tuple(released_path[:depth])
        for released_path in cast("list[list[str]]", released)
        for depth in range(len(released_path))
    }
    for value in sorted(items(state["created_parents"]), key=_depth, reverse=True):
        path = cast("list[str]", value)
        if tuple(path) in kept:
            continue
        raw = raw_field(candidate, tuple(path))
        if (
            raw is not None
            and semantic(raw) == {}
            and "//" not in raw
            and "/*" not in raw
        ):
            candidate = set_field(candidate, tuple(path), None)
    JsoncParser(candidate).parse()
    return candidate
