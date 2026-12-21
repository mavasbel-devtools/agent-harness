# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Read the ownership marker and check single paths of the skill folders."""

import hashlib
import re
import stat
from pathlib import Path

from tools.common.ports import FileSystem

Entries = dict[str, set[str]]
Identity = tuple[int, int]
Admitted = dict[Path, Identity]
SHA256_HEX = re.compile("[0-9a-f]{64}")
RESERVED = {
    "workflow-" + name
    for name in (
        "planning",
        "foundation",
        "interfaces",
        "data",
        "security",
        "privacy",
        "experience",
        "quality",
        "reliability",
        "operations",
        "upgrades",
        "decisions",
        "retrospective",
        "knowledge",
        "diagrams",
    )
}
RESERVED_ROOTS = {"skills/" + name for name in RESERVED}


def kind(fs: FileSystem, path: Path) -> "int | None":
    """Return lstat mode without following the final component, or absence."""
    status = fs.lstat(path)
    return None if status is None else status.mode


def regular(fs: FileSystem, path: Path) -> None:
    """Reject missing, symbolic-link and special-file ownership evidence."""
    mode = kind(fs, path)
    if mode is None or not stat.S_ISREG(mode):
        raise ValueError("expected owned regular file: " + str(path))


def digest(fs: FileSystem, path: Path) -> str:
    """Hash an existing regular file without interpreting its content."""
    regular(fs, path)
    return hashlib.sha256(fs.read_bytes(path)).hexdigest()


def identity(fs: FileSystem, path: Path) -> Identity:
    """Identify an admitted directory for the later reservation recheck."""
    result = fs.stat(path)
    return result.device, result.inode


def parents(fs: FileSystem, path: Path, target: Path) -> None:
    """Require a confined descendant, then check ancestors up to the root."""
    if target not in path.parents or ".." in path.parts:
        raise ValueError("destination is outside target: " + str(path))
    ancestors = list(path.parents)
    for parent in ancestors[: ancestors.index(target)]:
        mode = kind(fs, parent)
        if mode is not None and not stat.S_ISDIR(mode):
            raise ValueError("unsafe destination parent: " + str(parent))


def parse_inventory(text: str) -> Entries:
    """Read valid ownership rows, retaining old/new digests after interruption.

    Invalid unrelated legacy rows remain the shell installer's responsibility.
    They cannot grant ownership to a reserved package through this reader.
    """
    entries: Entries = {}
    for line in text.splitlines():
        checksum, separator, name = line.partition("  ")
        if not separator or not SHA256_HEX.fullmatch(checksum):
            continue
        if not name or name.startswith("/") or ".." in Path(name).parts:
            continue
        entries.setdefault(name, set()).add(checksum)
    return entries


def inventory(fs: FileSystem, target: Path) -> Entries:
    """Load the installed marker, rejecting a non-regular marker."""
    marker = target / ".agent-harness-installed"
    if kind(fs, marker) is None:
        return {}
    regular(fs, marker)
    return parse_inventory(fs.read_text(marker, encoding=None, newline=None))
