# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 asks for pytest idioms, but this
# project uses unittest (pyproject.toml per-file-ignores notes).
"""State and journal builders and a fake configuration folder for the tests."""

from __future__ import annotations

import inspect
import json
import unittest
from pathlib import Path
from typing import TYPE_CHECKING, cast

from tests.fakes.workflow_agents_filesystem import PathlibFakeFileSystem
from tests.fakes.workflow_agents_probe import FakeLockOwnerProbe
from tools.workflow_agents import state as config
from tools.workflow_agents.fields import (
    OWNED_PATHS,
    RELEASABLE_PATHS,
    managed_document,
    set_field,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from tools.workflow_agents.state import Record

ROOT = Path("/virtual/opencode")
CONFIG = ROOT / "opencode.jsonc"
STATE = ROOT / "state.json"
LOCK = ROOT / ".agent-harness-workflow-lock"
OWNER = LOCK / "owner.json"


def loads(text: str) -> Record:
    """Decode a JSON object written by the tool."""
    return cast("Record", json.loads(text))


# Wrong digests below and above every hex digest, so an ordering comparison
# that replaced `!=` cannot accept them.
BAD_DIGESTS = ("", "~")


def keyword_only(function: object) -> list[str]:
    """Return the names of a function's keyword-only parameters."""
    # inspect.signature is typed for callables; every argument is a function.
    parameters = inspect.signature(function).parameters  # type: ignore[arg-type]
    return [
        name for name, item in parameters.items() if item.kind.name == "KEYWORD_ONLY"
    ]


def dumps(value: object) -> str:
    """Encode a JSON value (typed wrapper of json.dumps)."""
    return json.dumps(value)


def amend(base: Record, **changes: object) -> Record:
    """Return a copy of base with the given keys replaced or added."""
    return {**base, **changes}


def image_text(body: Record, name: str) -> object:
    """Return the text of one configuration image of a transaction."""
    return cast("Record", body[name])["text"]


def seal(state: Record) -> Record:
    """Return state with a valid state_sha256."""
    return loads(config.render_state(state))


def legacy(original: str = "{}") -> Record:
    """Return a valid version-1 state for original."""
    return {
        "version": 1,
        "original": original,
        "original_exists": True,
        "original_sha256": config.digest(original),
        "installed_sha256": config.digest(managed_document(original)),
    }


def owned(original: str = "{}") -> tuple[str, Record]:
    """Return the managed document of original and its sealed ownership."""
    installed = managed_document(original)
    return installed, seal(config.ownership(original, list(OWNED_PATHS), installed))


def owned_with_builtins(original: str = "{}") -> tuple[str, Record]:
    """Return the legacy managed document owning both builtin disabled fields."""
    installed = managed_document(original)
    for path in RELEASABLE_PATHS:
        installed = set_field(installed, path, "true")
    return installed, seal(
        config.ownership(original, [*OWNED_PATHS, *RELEASABLE_PATHS], installed)
    )


def transaction(operation: str = "apply") -> Record:
    """Return a sealed pending journal of an apply or restore of '{}'."""
    installed, state = owned()
    raw = config.render_state(state)
    value: Record = {
        "phase": "pending",
        "operation": operation,
        "before_config": config.config_image("{}", 0o600),
        "after_config": config.config_image(installed, 0o600),
        "before_state": None,
        "after_state": raw,
    }
    if operation == "restore":
        value.update(
            before_config=config.config_image(installed, 0o600),
            after_config=config.config_image("{}", 0o600),
            before_state=raw,
            after_state=None,
        )
    return seal({"version": 2, "pending_transaction": value})


def pending(envelope: Record) -> Record:
    """Return the pending transaction of a journal envelope."""
    return cast("Record", envelope["pending_transaction"])


class Folder:
    """A fake configuration folder: filesystem, probe and the two file paths."""

    def __init__(self) -> None:
        """Create the folder /virtual/opencode with nothing in it."""
        self.fs = PathlibFakeFileSystem()
        self.fs.add_dir(ROOT)
        self.probe = FakeLockOwnerProbe(self.fs)

    def put(self, path: Path, text: str, perm: int = 0o600) -> None:
        """Create or replace a file holding text."""
        self.fs.add_file(path, text.encode(), perm)

    def text(self, path: Path) -> str:
        """Return a file's text without recording a call."""
        return self.fs.data(path).decode()

    def has(self, path: Path) -> bool:
        """Return whether the path exists, without recording a call."""
        return path in self.fs.nodes

    def remove(self, path: Path) -> None:
        """Remove an entry without recording a call."""
        del self.fs.nodes[path]

    def writes(self) -> list[tuple[object, ...]]:
        """Return the recorded calls that change the tree, in order."""
        changing = {"mkdir", "create_exclusive", "replace", "unlink", "rmdir"}
        return [call for call in self.fs.calls if call[0] in changing]


def raise_on(error: BaseException, nth: int = 1) -> Callable[[], None]:
    """Return a hook that raises error on its nth call only."""
    count = 0

    def hook() -> None:
        nonlocal count
        count += 1
        if count == nth:
            raise error

    return hook


class Case(unittest.TestCase):
    """TestCase whose equality assertion takes typed values (no Any context)."""

    def assertEqual(  # noqa: N802 - overrides unittest's name
        self, first: object, second: object, msg: object = None
    ) -> None:
        """Assert first == second, as unittest does."""
        super().assertEqual(first, second, msg)
