"""Preflight and publish the owned `workflow-*` skill folders.

Callers freeze installation inputs; checks detect observable races but do not
promise whole-install atomicity.
"""

from __future__ import annotations

import hashlib
import os
import stat
import sys
from pathlib import Path
from typing import NoReturn

Entries = dict[str, set[str]]
Identity = tuple[int, int]
Admitted = dict[Path, Identity]
DIGEST_LENGTH = 64
INVENTORY_FIELD_COUNT = 2
CLI_ARGUMENT_COUNT = 4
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
        "evolution",
        "decisions",
        "knowledge",
        "diagrams",
    )
}
RESERVED_ROOTS = {"skills/" + name for name in RESERVED}


def kind(path: Path) -> int | None:
    """Return lstat mode without following the final component, or absence."""
    try:
        return path.lstat().st_mode
    except FileNotFoundError:
        return None


def regular(path: Path) -> None:
    """Reject missing, symbolic-link and special-file ownership evidence."""
    mode = kind(path)
    if mode is None or not stat.S_ISREG(mode):
        raise ValueError("expected owned regular file: " + str(path))


def digest(path: Path) -> str:
    """Hash an existing regular file without interpreting its content."""
    regular(path)
    with path.open("rb") as stream:
        return hashlib.sha256(stream.read()).hexdigest()


def identity(path: Path) -> Identity:
    """Identify an admitted directory for the later reservation recheck."""
    result = path.stat()
    return result.st_dev, result.st_ino


def parents(path: Path, target: Path) -> None:
    """Require a confined descendant, then check ancestors up to the root."""
    if target not in path.parents or ".." in path.parts:
        raise ValueError("destination is outside target: " + str(path))
    parent = path.parent
    while parent != target:
        mode = kind(parent)
        if mode is not None and not stat.S_ISDIR(mode):
            raise ValueError("unsafe destination parent: " + str(parent))
        parent = parent.parent


def parse_inventory(text: str) -> Entries:
    """Read valid ownership rows, retaining old/new digests after interruption.

    Invalid unrelated legacy rows remain the shell installer's responsibility.
    They cannot grant ownership to a reserved package through this reader.
    """
    entries: Entries = {}
    for line in text.splitlines():
        fields = line.split("  ", 1)
        if len(fields) != INVENTORY_FIELD_COUNT:
            continue
        checksum, name = fields
        if len(checksum) != DIGEST_LENGTH or any(
            c not in "0123456789abcdef" for c in checksum
        ):
            continue
        if not name or name.startswith("/") or ".." in Path(name).parts:
            continue
        entries.setdefault(name, set()).add(checksum)
    return entries


def inventory(target: Path) -> Entries:
    """Load the installed marker, rejecting a non-regular marker."""
    marker = target / ".agent-harness-installed"
    if kind(marker) is None:
        return {}
    regular(marker)
    return parse_inventory(marker.read_text())


def walk_error(error: OSError) -> NoReturn:
    """Reject unreadable trees instead of treating them as empty directories."""
    raise error


def _admit_package(
    root: str, target: Path, entries: Entries, admitted: Admitted
) -> None:
    """Record one reserved root only after checking all existing descendants."""
    package = target / root
    parents(package, target)
    prefix = root + "/"
    owned = {key for key in entries if key.startswith(prefix)}
    mode = kind(package)
    if mode is None:
        return
    if not stat.S_ISDIR(mode) or not owned:
        raise ValueError("reserved framework destination is not owned: " + str(package))
    admitted[package] = identity(package)
    directories = {str(Path(key).parent) for key in owned}
    directories.update(str(parent) for key in owned for parent in Path(key).parents)
    for directory, children, files in os.walk(
        package, followlinks=False, onerror=walk_error
    ):
        for child in children + files:
            path = Path(directory) / child
            relative = path.relative_to(target).as_posix()
            mode = kind(path)
            if stat.S_ISDIR(mode or 0):
                if relative not in directories:
                    raise ValueError(
                        "unknown reserved framework directory: " + str(path)
                    )
                admitted[path] = identity(path)
            elif stat.S_ISREG(mode or 0):
                if relative not in owned or digest(path) not in entries[relative]:
                    raise ValueError(
                        "changed or unknown reserved framework file: " + str(path)
                    )
            else:
                raise ValueError("unsafe reserved framework path: " + str(path))


def _check_retired_files(source: Path, target: Path, entries: Entries) -> None:
    """Verify recorded retired bytes before inspecting the remaining tree."""
    for name, sums in entries.items():
        if not name.startswith("templates/") or (source / name).is_file():
            continue
        path = target / name
        parents(path, target)
        if kind(path) is not None and digest(path) not in sums:
            raise ValueError("changed retired template: " + str(path))


def _check_retired_tree(source: Path, target: Path, entries: Entries) -> None:
    """Reject unknown and redirecting paths in a retired template tree."""
    retired = target / "templates"
    if not (source / "templates").exists() and kind(retired) is not None:
        if not stat.S_ISDIR(kind(retired) or 0):
            raise ValueError("unsafe retired template root: " + str(retired))
        owned = {name for name in entries if name.startswith("templates/")}
        directories = {str(parent) for name in owned for parent in Path(name).parents}
        for directory, children, files in os.walk(
            retired, followlinks=False, onerror=walk_error
        ):
            for child in children + files:
                path = Path(directory) / child
                relative = path.relative_to(target).as_posix()
                mode = kind(path)
                if stat.S_ISDIR(mode or 0):
                    if relative not in directories:
                        raise ValueError(
                            "unknown retired template directory: " + str(path)
                        )
                elif not stat.S_ISREG(mode or 0) or relative not in owned:
                    raise ValueError(
                        "unknown or unsafe retired template path: " + str(path)
                    )


def preflight(source: Path, target: Path, entries: Entries) -> Admitted:
    """Check skill-folder ownership and retired templates without writes."""
    admitted: Admitted = {}
    skills = target / "skills"
    mode = kind(skills)
    if mode is not None:
        if not stat.S_ISDIR(mode):
            raise ValueError("unsafe skill parent: " + str(skills))
        admitted[skills] = identity(skills)
    for root in sorted(RESERVED_ROOTS):
        _admit_package(root, target, entries, admitted)
    _check_retired_files(source, target, entries)
    _check_retired_tree(source, target, entries)
    return admitted


def _directory_order(path: Path) -> tuple[int, str]:
    """Order parent directories before descendants with stable sibling order."""
    return len(path.parts), str(path)


def reserve(source: Path, target: Path, admitted: Admitted) -> None:
    """Exclusively reserve missing framework directories after full preflight.

    Interruption before marker publication leaves an unowned reservation; the
    next invocation stops for investigation instead of adopting it.
    """
    required: set[Path] = set()
    for root in sorted(RESERVED_ROOTS):
        package = source / root
        if package.is_dir():
            required.add(target / "skills")
            required.add(target / root)
            for path in package.rglob("*"):
                if path.is_dir():
                    required.add(target / path.relative_to(source))
    for path in sorted(required, key=_directory_order):
        if path in admitted:
            if not stat.S_ISDIR(kind(path) or 0) or identity(path) != admitted[path]:
                raise ValueError(
                    "reserved directory changed before publication: " + str(path)
                )
        else:
            path.mkdir()


def publish(source: Path, target: Path, filename: str, entries: Entries) -> None:
    """Publish one reserved file, rejecting unexpected files and temporaries."""
    if Path(filename).is_absolute() or any(
        part in ("", ".", "..") for part in filename.split("/")
    ):
        message = "unsafe relative filename"
        raise ValueError(message)
    path = target / filename
    parents(path, target)
    path.parent.mkdir(parents=True, exist_ok=True)
    parents(path, target)
    existed = kind(path) is not None
    if existed and digest(path) not in entries.get(filename, set()):
        raise ValueError("changed reserved skill file before publication: " + str(path))
    temporary = Path(str(path) + ".harness-tmp")
    data = (source / filename).read_bytes()
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
        if existed:
            if digest(path) not in entries.get(filename, set()):
                raise ValueError(
                    "reserved skill changed during publication: " + str(path)
                )
            temporary.replace(path)
        else:
            os.link(temporary, path)
            temporary.unlink()
    finally:
        if temporary.exists():
            temporary.unlink()


def _dispatch(source: Path, target: Path, action: str, filename: str) -> None:
    """Dispatch one action; let the CLI boundary report operational errors."""
    entries = inventory(target)
    if action in ("check", "reserve"):
        admitted = preflight(source, target, entries)
        if action == "reserve":
            reserve(source, target, admitted)
    elif action == "copy":
        publish(source, target, filename, entries)
    else:
        message = "unknown framework guard action"
        raise ValueError(message)


def main(argv: list[str] | None = None) -> int:
    """Compose CLI arguments, filesystem operations and nonzero failures."""
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) != CLI_ARGUMENT_COUNT:
        sys.stderr.write(
            "usage: manage_framework_assets.py SOURCE TARGET check|reserve|copy FILE\n"
        )
        return 2
    source, target = map(Path, arguments[:2])
    action, filename = arguments[2:]
    try:
        _dispatch(source, target, action, filename)
    except (OSError, ValueError) as error:
        sys.stderr.write(
            "install: framework ownership preflight/publication failed: "
            + str(error)
            + "\n"
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
