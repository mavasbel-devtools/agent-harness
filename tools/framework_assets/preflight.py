# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Admit owned reserved packages and check retired templates without writing."""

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


def _admit_package(
    fs: FileSystem, root: str, target: Path, entries: Entries, admitted: Admitted
) -> None:
    """Record one reserved root only after checking all existing descendants."""
    package = target / root
    parents(fs, package, target)
    prefix = root + "/"
    owned = {key for key in entries if key.startswith(prefix)}
    mode = kind(fs, package)
    if mode is None:
        return
    if not stat.S_ISDIR(mode) or not owned:
        raise ValueError("reserved framework destination is not owned: " + str(package))
    admitted[package] = identity(fs, package)
    directories = {str(parent) for key in owned for parent in Path(key).parents}
    for directory, children, files in fs.walk(package, strict=True):
        for child in children + files:
            path = Path(directory) / child
            relative = path.relative_to(target).as_posix()
            mode = kind(fs, path)
            if mode is not None and stat.S_ISDIR(mode):
                if relative not in directories:
                    raise ValueError(
                        "unknown reserved framework directory: " + str(path)
                    )
                admitted[path] = identity(fs, path)
            elif mode is not None and stat.S_ISREG(mode):
                if relative not in owned or digest(fs, path) not in entries[relative]:
                    raise ValueError(
                        "changed or unknown reserved framework file: " + str(path)
                    )
            else:
                raise ValueError("unsafe reserved framework path: " + str(path))


def _check_retired_files(
    fs: FileSystem, source: Path, target: Path, entries: Entries
) -> None:
    """Verify recorded retired bytes before inspecting the remaining tree."""
    for name, sums in entries.items():
        if not name.startswith("templates/") or fs.is_file(source / name):
            continue
        path = target / name
        parents(fs, path, target)
        if kind(fs, path) is not None and digest(fs, path) not in sums:
            raise ValueError("changed retired template: " + str(path))


def _check_retired_tree(
    fs: FileSystem, source: Path, target: Path, entries: Entries
) -> None:
    """Reject unknown and redirecting paths in a retired template tree."""
    retired = target / "templates"
    if fs.exists(source / "templates"):
        return
    mode = kind(fs, retired)
    if mode is None:
        return
    if not stat.S_ISDIR(mode):
        raise ValueError("unsafe retired template root: " + str(retired))
    owned = {name for name in entries if name.startswith("templates/")}
    directories = {str(parent) for name in owned for parent in Path(name).parents}
    for directory, children, files in fs.walk(retired, strict=True):
        for child in children + files:
            path = Path(directory) / child
            relative = path.relative_to(target).as_posix()
            mode = kind(fs, path)
            if mode is not None and stat.S_ISDIR(mode):
                if relative not in directories:
                    raise ValueError("unknown retired template directory: " + str(path))
            elif mode is None or not stat.S_ISREG(mode) or relative not in owned:
                raise ValueError(
                    "unknown or unsafe retired template path: " + str(path)
                )


def preflight(fs: FileSystem, source: Path, target: Path, entries: Entries) -> Admitted:
    """Check skill-folder ownership and retired templates without writes."""
    admitted: Admitted = {}
    skills = target / "skills"
    mode = kind(fs, skills)
    if mode is not None:
        if not stat.S_ISDIR(mode):
            raise ValueError("unsafe skill parent: " + str(skills))
        admitted[skills] = identity(fs, skills)
    for root in sorted(RESERVED_ROOTS):
        _admit_package(fs, root, target, entries, admitted)
    _check_retired_files(fs, source, target, entries)
    _check_retired_tree(fs, source, target, entries)
    return admitted
