# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Typed JSON helpers for the dependency tests (json itself returns Any)."""

from __future__ import annotations

import json
from typing import cast


def dumps(value: object, *, indent: int | None = None, sort_keys: bool = False) -> str:
    """Return the JSON text json.dumps writes for the value."""
    return json.dumps(value, indent=indent, sort_keys=sort_keys)


def loads(data: str | bytes) -> object:
    """Return the parsed JSON value, unchecked."""
    return cast("object", json.loads(data))


def field(value: object, *keys: str | int) -> object:
    """Index nested JSON objects (str keys) and arrays (int keys)."""
    for key in keys:
        if isinstance(key, int):
            value = cast("list[object]", value)[key]
        else:
            value = cast("dict[str, object]", value)[key]
    return value
