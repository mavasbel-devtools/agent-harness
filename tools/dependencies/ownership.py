# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The operation lock, the ownership manifest and matching of the skill."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import cast

from tools.common.ports import FileSystem, Host, ProcessRunner
from tools.dependencies.bytecode import skill_snapshot
from tools.dependencies.inventory import snapshot
from tools.dependencies.model import (
    ROOT_NAME,
    STATE_NAME,
    DependencyError,
    Document,
    Snapshot,
)
from tools.dependencies.publication import load, publication

STATE_VERSION = 1
LOCK_MODE = 0o700


@contextmanager
def locked(fs: FileSystem, config: Path) -> Iterator[None]:
    """Hold the exclusive operation lock directory for the block."""
    path = config / (ROOT_NAME + ".lock")
    try:
        fs.mkdir(path, LOCK_MODE)
    except FileExistsError as error:
        message = (
            "dependency operation is locked; inspect the interrupted operation first"
        )
        raise DependencyError(message) from error
    try:
        yield
    finally:
        fs.rmdir(path)


def read_state(fs: FileSystem, root: Path, skill: Path) -> Document:
    """Return the manifest after proving every owned file is unchanged."""
    pending = publication(fs, root)
    manifest = root / STATE_NAME
    if pending and not fs.exists(manifest):
        manifest = Path(cast("str", pending["candidate"])) / STATE_NAME
    if fs.is_symlink(manifest) or not fs.is_file(manifest):
        message = (
            "dependency directory has no valid ownership manifest; refusing to adopt it"
        )
        raise DependencyError(message)
    state = load(fs, manifest)
    if (
        state.get("version") != STATE_VERSION
        or state.get("skill_dir") != str(skill)
        or not isinstance(state.get("skill_created"), bool)
        or not isinstance(state.get("files"), dict)
        or not isinstance(state.get("skill_files"), dict)
    ):
        message = "dependency ownership manifest is invalid or targets another skill"
        raise DependencyError(message)
    actual = (
        dict(cast("Snapshot", pending["expected"])) if pending else snapshot(fs, root)
    )
    actual.pop(STATE_NAME)
    if actual != state["files"]:
        message = "owned dependency files changed; preserving the entire installation"
        raise DependencyError(message)
    return state


def matching_skill(
    fs: FileSystem, runner: ProcessRunner, host: Host, skill: Path, expected: Snapshot
) -> bool:
    """Return whether the skill exists; raise unless it equals the expected tree."""
    if fs.exists(skill) or fs.is_symlink(skill):
        pending = publication(fs, skill)
        actual = (
            pending["expected"]
            if pending
            else skill_snapshot(fs, runner, host, skill, expected)
        )
        if actual != expected:
            message = "existing skill differs or is incomplete; preserving it unchanged"
            raise DependencyError(message)
        return True
    return False


def ownership_check(
    fs: FileSystem, runner: ProcessRunner, host: Host, root: Path, skill: Path
) -> "Document | None":
    """Return the verified manifest, or None when nothing is provisioned."""
    if not fs.exists(root):
        return None
    state = read_state(fs, root, skill)
    # Adopted files are never removed, so subsequent edits do not block removal.
    if state["skill_created"]:
        matching_skill(fs, runner, host, skill, cast("Snapshot", state["skill_files"]))
    return state
