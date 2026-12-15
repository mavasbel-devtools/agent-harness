# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Reserve missing skill directories and publish one file through a temporary."""

import stat
from pathlib import Path

from tools.common.ports import FileSystem
from tools.framework_assets.inventory import (
    RESERVED_ROOTS,
    Admitted,
    Entries,
    digest,
    identity,
    kind,
    parents,
)

TEMPORARY_MODE = 0o644


def _directory_order(path: Path) -> tuple[int, str]:
    """Order parent directories before descendants with stable sibling order."""
    return len(path.parts), str(path)


def reserve(fs: FileSystem, source: Path, target: Path, admitted: Admitted) -> None:
    """Exclusively reserve missing framework directories after full preflight.

    Interruption before marker publication leaves an unowned reservation; the
    next invocation stops for investigation instead of adopting it.
    """
    required: set[Path] = set()
    for root in sorted(RESERVED_ROOTS):
        package = source / root
        if fs.is_dir(package):
            required.add(target / "skills")
            required.add(target / root)
            for path in fs.rglob(package, "*"):
                if fs.is_dir(path):
                    required.add(target / path.relative_to(source))
    for path in sorted(required, key=_directory_order):
        if path in admitted:
            mode = kind(fs, path)
            if (
                mode is None
                or not stat.S_ISDIR(mode)
                or identity(fs, path) != admitted[path]
            ):
                raise ValueError(
                    "reserved directory changed before publication: " + str(path)
                )
        else:
            fs.mkdir(path)


def publish(
    fs: FileSystem, source: Path, target: Path, filename: str, entries: Entries
) -> None:
    """Publish one reserved file, rejecting unexpected files and temporaries."""
    if Path(filename).is_absolute() or any(
        part in ("", ".", "..") for part in filename.split("/")
    ):
        message = "unsafe relative filename"
        raise ValueError(message)
    path = target / filename
    parents(fs, path, target)
    fs.mkdir(path.parent, parents=True, exist_ok=True)
    parents(fs, path, target)
    owned = entries.get(filename, set())
    existed = kind(fs, path) is not None
    if existed and digest(fs, path) not in owned:
        raise ValueError("changed reserved skill file before publication: " + str(path))
    temporary = Path(str(path) + ".harness-tmp")
    data = fs.read_bytes(source / filename)
    fs.create_exclusive(temporary, data, TEMPORARY_MODE, sync=False)
    try:
        if existed:
            if digest(fs, path) not in owned:
                raise ValueError(
                    "reserved skill changed during publication: " + str(path)
                )
            fs.replace(temporary, path)
        else:
            fs.link(temporary, path)
            fs.unlink(temporary)
    finally:
        if fs.exists(temporary):
            fs.unlink(temporary)
