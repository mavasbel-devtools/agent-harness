# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The six use cases: check, check-restore, apply, restore, release, recover."""

import stat
from pathlib import Path
from typing import cast

from tools.common.ports import FileSystem
from tools.workflow_agents.errors import ConfigError, RecoveryError
from tools.workflow_agents.fields import RELEASABLE_PATHS
from tools.workflow_agents.locking import recovery_lock, release_lock, with_lock
from tools.workflow_agents.ports import LockOwnerProbe
from tools.workflow_agents.state import (
    Record,
    config_image,
    digest,
    prepare,
    record,
    render_state,
    restored_document,
    validate_state,
    validate_transaction,
)
from tools.workflow_agents.storage import (
    STATE_MODE,
    atomic_write,
    commit_transaction,
    read_document,
    read_state,
    transaction_matches,
    validate_paths,
    write_config_image,
    write_state_image,
)

EMPTY_DOCUMENT = "{}\n"
NEW_MODE = 0o600
MISSING_CONFIG = "configuration file is missing after installation"
NOTHING_TO_RESTORE = "nothing to restore"
NO_TRANSACTION = "no pending configuration transaction"


def check(
    fs: FileSystem,
    config: Path,
    state_path: Path,
    drawio_command: object = None,
    *,
    drawio_enabled: bool = False,
) -> str:
    """Preflight apply without writing anything."""
    validate_paths(fs, config, state_path, preflight=True)
    current = read_document(fs, config) if fs.exists(config) else EMPTY_DOCUMENT
    if fs.exists(state_path) and not fs.exists(config):
        raise ConfigError(MISSING_CONFIG)
    state = read_state(fs, state_path) if fs.exists(state_path) else None
    prepare(current, state, drawio_command, drawio_enabled=drawio_enabled)
    return "preflight passed"


def check_restore(fs: FileSystem, config: Path, state_path: Path) -> str:
    """Preflight restore without writing anything."""
    validate_paths(fs, config, state_path, preflight=True)
    if not fs.exists(state_path):
        return NOTHING_TO_RESTORE
    if not fs.exists(config):
        raise ConfigError(MISSING_CONFIG)
    current = read_document(fs, config)
    restored_document(current, validate_state(read_state(fs, state_path), current))
    return "restore preflight passed"


def release_absent_builtins(
    fs: FileSystem, probe: LockOwnerProbe, config: Path, state_path: Path
) -> str:
    """Explicitly relinquish only the two missing builtin disabled fields."""
    validate_paths(fs, config, state_path)
    lock = with_lock(fs, probe, config.parent)
    try:
        if not fs.exists(config) or not fs.exists(state_path):
            message = "release requires an existing configuration and ownership state"
            raise ConfigError(message)
        current = read_document(fs, config)
        previous = read_document(fs, state_path)
        state = validate_state(read_state(fs, state_path), current, allow_release=True)
        if state.get("released_paths"):
            return "builtin disabled fields already released"
        state["released_paths"] = [list(path) for path in RELEASABLE_PATHS]
        state["pre_release_state"] = previous
        try:
            atomic_write(fs, state_path, render_state(state), STATE_MODE)
        except Exception:
            if read_document(fs, state_path) != previous:
                atomic_write(fs, state_path, previous, STATE_MODE)
            raise
        return "builtin disabled fields released; configuration unchanged"
    finally:
        release_lock(fs, lock)


def _apply_locked(
    fs: FileSystem,
    config: Path,
    state_path: Path,
    drawio_command: object,
    *,
    drawio_enabled: bool,
) -> str:
    existed = fs.exists(config)
    current = read_document(fs, config) if existed else EMPTY_DOCUMENT
    previous_state = read_document(fs, state_path) if fs.exists(state_path) else None
    if previous_state is not None and not existed:
        raise ConfigError(MISSING_CONFIG)
    state = read_state(fs, state_path) if previous_state is not None else None
    candidate, owned = prepare(
        current, state, drawio_command, drawio_enabled=drawio_enabled
    )
    if previous_state is None:
        owned["restoration_source"] = {
            "original": current,
            "original_exists": existed,
            "installed_sha256": digest(candidate),
        }
    elif digest(current) == cast("Record", owned.get("restoration_source", {})).get(
        "installed_sha256"
    ):
        record(owned["restoration_source"])["installed_sha256"] = digest(candidate)
    rendered = render_state(owned)
    # An unchanged state proves an unchanged document: the document changes only
    # when a drawio field is added, which also changes the state.
    if rendered == previous_state:
        return "already applied"
    mode = stat.S_IMODE(fs.stat(config).mode) if existed else NEW_MODE
    commit_transaction(
        fs,
        config,
        state_path,
        {
            "operation": "apply",
            "before_config": config_image(current if existed else None, mode),
            "after_config": config_image(candidate, mode),
            "before_state": previous_state,
            "after_state": rendered,
        },
    )
    return "applied"


def apply(  # noqa: PLR0913 - today's arguments plus the two ports
    fs: FileSystem,
    probe: LockOwnerProbe,
    config: Path,
    state_path: Path,
    drawio_command: object = None,
    *,
    drawio_enabled: bool = False,
) -> str:
    """Install the owned fields under the lock through a journaled transaction."""
    validate_paths(fs, config, state_path)
    lock = with_lock(fs, probe, config.parent)
    try:
        return _apply_locked(
            fs, config, state_path, drawio_command, drawio_enabled=drawio_enabled
        )
    finally:
        release_lock(fs, lock)


def restore(
    fs: FileSystem, probe: LockOwnerProbe, config: Path, state_path: Path
) -> str:
    """Restore the owned fields under the lock and remove the state."""
    validate_paths(fs, config, state_path)
    if not fs.exists(state_path):
        return NOTHING_TO_RESTORE
    lock = with_lock(fs, probe, config.parent)
    try:
        if not fs.exists(state_path):
            return NOTHING_TO_RESTORE
        if not fs.exists(config):
            raise ConfigError(MISSING_CONFIG)
        current = read_document(fs, config)
        previous_state = read_document(fs, state_path)
        state = validate_state(read_state(fs, state_path), current)
        candidate = restored_document(current, state)
        mode = stat.S_IMODE(fs.stat(config).mode)
        commit_transaction(
            fs,
            config,
            state_path,
            {
                "operation": "restore",
                "before_config": config_image(current, mode),
                "after_config": config_image(candidate, mode),
                "before_state": previous_state,
                "after_state": None,
            },
        )
        return "restored"
    finally:
        release_lock(fs, lock)


def recover(
    fs: FileSystem, probe: LockOwnerProbe, config: Path, state_path: Path
) -> str:
    """Complete a pending transaction, replacing a lock whose owner exited."""
    validate_paths(fs, config, state_path, recovery=True)
    previous = read_document(fs, state_path) if fs.exists(state_path) else None
    state = read_state(fs, state_path) if previous is not None else None
    transaction = None
    if isinstance(state, dict) and "pending_transaction" in record(state):
        transaction = validate_transaction(record(state))
        transaction_matches(fs, config, transaction)
    elif state is not None:
        if not fs.exists(config):
            raise ConfigError(MISSING_CONFIG)
        validate_state(state, read_document(fs, config))
    if not fs.exists(config.parent):
        return NO_TRANSACTION
    lock = recovery_lock(fs, probe, config.parent)
    try:
        current_state = read_document(fs, state_path) if fs.exists(state_path) else None
        if current_state != previous:
            message = "configuration state changed during recovery; recovery refused"
            raise RecoveryError(message)
        if transaction is None:
            return NO_TRANSACTION
        transaction_matches(fs, config, transaction)
        # Complete the already-authorized operation, never invent a new target.
        write_config_image(fs, config, record(transaction["after_config"]))
        write_state_image(fs, state_path, transaction["after_state"])
        return "recovered pending " + str(transaction["operation"]) + " transaction"
    finally:
        release_lock(fs, lock)
