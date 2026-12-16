# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Durable reads and writes of the configuration and state, and the journal."""

import json
from pathlib import Path
from typing import cast

from tools.common.ports import FileSystem
from tools.workflow_agents.errors import ConfigError, PendingTransaction, RecoveryError
from tools.workflow_agents.jsonc import decode
from tools.workflow_agents.state import (
    PENDING,
    STATE_VERSION,
    Record,
    digest,
    record,
    render_state,
    validate_transaction,
)

LOCK_NAME = ".agent-harness-workflow-lock"
STATE_MODE = 0o600


def temporary_path(path: Path) -> Path:
    """Return the sibling temporary file an atomic write of path uses."""
    return path.with_name(f".{path.name}.harness-tmp")


def read_document(fs: FileSystem, path: Path) -> str:
    """Return the file's exact UTF-8 text, line endings unchanged."""
    return fs.read_text(path, encoding="utf-8", newline="")


def read_state(fs: FileSystem, path: Path) -> object:
    """Return the decoded state file; null is not absent ownership."""
    try:
        state = decode(fs.read_text(path, encoding=None, newline=None))
    except (OSError, json.JSONDecodeError) as error:
        message = f"cannot read configuration state: {error}"
        raise ConfigError(message) from error
    # None is reserved by callers for a state file that does not exist.
    if state is None:
        message = "configuration state is invalid: null is not absent ownership"
        raise ConfigError(message)
    return state


def atomic_write(fs: FileSystem, path: Path, text: str, mode: int) -> None:
    """Write text through an exclusive temporary file, rename it, sync the folder."""
    temporary = temporary_path(path)
    data = text.encode("utf-8")
    try:
        fs.create_exclusive(temporary, data, mode, sync=True)
    except FileExistsError as error:
        message = f"temporary file exists: {temporary}"
        raise ConfigError(message) from error
    try:
        fs.replace(temporary, path)
        fs.fsync_directory(path.parent)
    except Exception:
        if fs.exists(temporary):
            fs.unlink(temporary)
        raise


def unlink_durable(fs: FileSystem, path: Path) -> None:
    """Remove the file and sync its folder."""
    fs.unlink(path)
    fs.fsync_directory(path.parent)


def write_config_image(fs: FileSystem, config: Path, image: Record) -> None:
    """Make the configuration equal the image; an absent text removes it."""
    actual = read_document(fs, config) if fs.exists(config) else None
    text = image["text"]
    if actual == text:
        return
    if text is None:
        unlink_durable(fs, config)
    else:
        atomic_write(fs, config, cast("str", text), cast("int", image["mode"]))


def write_state_image(fs: FileSystem, state_path: Path, raw: object) -> None:
    """Make the state file equal raw; None removes it."""
    actual = read_document(fs, state_path) if fs.exists(state_path) else None
    if actual == raw:
        return
    if raw is None:
        unlink_durable(fs, state_path)
    else:
        atomic_write(fs, state_path, cast("str", raw), STATE_MODE)


def transaction_matches(fs: FileSystem, config: Path, transaction: Record) -> None:
    """Refuse unless the configuration equals one of the transaction's images."""
    actual = read_document(fs, config) if fs.exists(config) else None
    actual_digest = digest(actual) if actual is not None else None
    images = (record(transaction["before_config"]), record(transaction["after_config"]))
    if not any(
        actual == image["text"] and actual_digest == image["sha256"] for image in images
    ):
        message = "configuration differs from transaction evidence; recovery refused"
        raise RecoveryError(message)


def commit_transaction(
    fs: FileSystem, config: Path, state_path: Path, transaction: Record
) -> None:
    """Journal the transaction, write both after-images, roll back on an error."""
    transaction = dict(transaction, phase="pending")
    journal = render_state(
        {"version": STATE_VERSION, "pending_transaction": transaction}
    )
    # The journal is durable before either configuration or final ownership state.
    # BaseException intentionally leaves this evidence for explicit recovery.
    try:
        atomic_write(fs, state_path, journal, STATE_MODE)
        transaction_matches(fs, config, transaction)
        write_config_image(fs, config, record(transaction["after_config"]))
        write_state_image(fs, state_path, transaction["after_state"])
    except Exception:
        # Unknown edits are never overwritten, even while handling another error.
        transaction_matches(fs, config, transaction)
        write_config_image(fs, config, record(transaction["before_config"]))
        write_state_image(fs, state_path, transaction["before_state"])
        raise


def validate_paths(
    fs: FileSystem,
    config: Path,
    state_path: Path,
    *,
    preflight: bool = False,
    recovery: bool = False,
) -> None:
    """Refuse aliases, links, unfinished writes, journals; in preflight a lock."""
    if fs.resolve(config) == fs.resolve(state_path):
        message = "configuration and state paths must differ"
        raise ConfigError(message)
    for path in (config, state_path):
        if fs.is_symlink(path):
            message = "configuration and state must not be symbolic links"
            raise ConfigError(message)
        if fs.exists(temporary_path(path)):
            message = (
                "unfinished atomic file needs manual verification; recovery refused"
            )
            raise RecoveryError(message)
    if not recovery and fs.exists(state_path):
        state = read_state(fs, state_path)
        if isinstance(state, dict) and "pending_transaction" in record(state):
            validate_transaction(record(state))
            raise PendingTransaction(PENDING)
    if preflight and fs.exists(config.parent / LOCK_NAME):
        message = (
            "configuration lock exists; inspect its owner before explicit recovery"
        )
        raise RecoveryError(message)
