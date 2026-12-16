# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The configuration lock: an exclusive directory holding the owner's pid."""

import json
from contextlib import ExitStack
from pathlib import Path
from typing import cast

from tools.common.ports import FileSystem
from tools.workflow_agents.errors import ConfigError, RecoveryError
from tools.workflow_agents.jsonc import decode, same
from tools.workflow_agents.ports import LockOwnerProbe
from tools.workflow_agents.state import is_int, record
from tools.workflow_agents.storage import LOCK_NAME, read_document

LOCK_MODE = 0o700
OWNER_MODE = 0o600
OWNER_NAME = "owner.json"
UNVERIFIED = "lock owner cannot be verified; inspect the lock manually before recovery"


def with_lock(fs: FileSystem, probe: LockOwnerProbe, directory: Path) -> Path:
    """Create the lock directory and its owner file; an existing lock refuses."""
    lock = directory / LOCK_NAME
    try:
        fs.mkdir(lock, LOCK_MODE)
    except FileExistsError as error:
        message = f"configuration lock exists: {lock}"
        raise ConfigError(message) from error
    owner = lock / OWNER_NAME
    try:
        content: dict[str, int] = {"pid": probe.own_pid()}
        data = json.dumps(content).encode("utf-8")
        fs.create_exclusive(owner, data, OWNER_MODE, sync=True)
    except Exception:
        if fs.exists(owner):
            fs.unlink(owner)
        fs.rmdir(lock)
        raise
    return lock


def release_lock(fs: FileSystem, lock: Path) -> None:
    """Remove the owner file, then the lock directory."""
    fs.unlink(lock / OWNER_NAME)
    fs.rmdir(lock)


def _owner_pid(recorded: str) -> int:
    """Return the pid of an owner file holding exactly one positive pid."""
    owner = decode(recorded)
    message = "invalid lock owner"
    if not isinstance(owner, dict) or set(record(owner)) != {"pid"}:
        raise ValueError(message)
    pid = record(owner)["pid"]
    if not is_int(pid) or cast("int", pid) <= 0:
        raise ValueError(message)
    return cast("int", pid)


def _refuse_links(fs: FileSystem, lock: Path, owner_path: Path) -> None:
    """Raise ValueError when the lock or its owner file is a symbolic link."""
    if fs.is_symlink(lock) or fs.is_symlink(owner_path):
        message = "symbolic lock"
        raise ValueError(message)


def recovery_lock(fs: FileSystem, probe: LockOwnerProbe, directory: Path) -> Path:
    """Take the lock, first replacing a lock whose owner provably exited."""
    lock = directory / LOCK_NAME
    if not fs.exists(lock):
        return with_lock(fs, probe, directory)
    owner_path = lock / OWNER_NAME
    # Serialize recovery attempts on the old owner inode. A second recovery
    # cannot remove the replacement lock created by the first recovery.
    with ExitStack() as stack:
        try:
            _refuse_links(fs, lock, owner_path)
            identity = fs.stat(lock).inode
            held = stack.enter_context(probe.hold(owner_path))
            recorded = held.read()
            pid = _owner_pid(recorded)
        except (OSError, ValueError) as error:
            raise RecoveryError(UNVERIFIED) from error
        try:
            running = probe.process_exists(pid)
        except OSError as error:
            message = "lock owner exit cannot be proved; recovery refused"
            raise RecoveryError(message) from error
        if running:
            message = "configuration lock owner is still running; recovery refused"
            raise RecoveryError(message)
        if (
            not same(fs.stat(lock).inode, identity)
            or not same(fs.stat(owner_path).inode, held.inode())
            or read_document(fs, owner_path) != recorded
        ):
            message = "configuration lock changed during verification; recovery refused"
            raise RecoveryError(message)
        fs.unlink(owner_path)
        fs.rmdir(lock)
        return with_lock(fs, probe, directory)
