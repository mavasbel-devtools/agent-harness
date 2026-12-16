# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Template inventory and the TSV contract rows that describe it."""

import csv
import io
import re

# Runtime import: an `if TYPE_CHECKING:` block would only add an equivalent
# mutant (`if not TYPE_CHECKING:`) to the mutation tier.
from collections.abc import Iterator  # noqa: TC003
from pathlib import Path
from typing import Optional, Union, cast

from tools.common.ports import FileSystem

DIAGRAM_README = "designs/diagrams/README.md"
OWNER = "skills/workflow-diagrams/assets/templates"


def _check_patterns(path: Path, number: int, row: "dict[str, str]") -> None:
    """Require every contract cell to hold compilable, non-empty expressions."""
    # A `-` cell ("no requirement") is skipped by its users; as an expression
    # it compiles, so it needs no exception here.
    for key, value in row.items():
        if key == "path":
            continue
        for pattern in value.split(";"):
            if not pattern:
                msg = f"{path}:{number}: empty {key} expression"
                raise ValueError(msg)
            re.compile(pattern)


def read_manifest(
    fs: FileSystem, path: Path, fields: "list[str]"
) -> "dict[str, dict[str, str]]":
    """Read the exact TSV columns and reject malformed contract rows."""
    text = fs.read_text(path, encoding="utf-8", newline="")
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter="\t")
    if reader.fieldnames != fields:
        msg = f"{path}: expected TSV columns {fields}, got {reader.fieldnames}"
        raise ValueError(msg)
    rows: dict[str, dict[str, str]] = {}
    # DictReader has no custom field names or row factories here. Header keys
    # are strings; surplus cells use the key None and missing cells are None.
    raw_rows = cast(
        "Iterator[dict[Optional[str], Union[str, list[str], None]]]", reader
    )
    for number, row in enumerate(raw_rows, 2):
        # Only the surplus-cells key (None), never "path", can hold a list.
        name = cast("Optional[str]", row["path"])
        if not name or name.startswith("/") or ".." in Path(name).parts:
            msg = f"{path}:{number}: unsafe or empty template path {name!r}"
            raise ValueError(msg)
        if name in rows:
            msg = f"{path}:{number}: duplicate contract for {name}"
            raise ValueError(msg)
        # DictReader stores surplus cells under None and missing cells as None.
        if None in row or not all(row.values()):
            msg = f"{path}:{number}: every contract column must be populated"
            raise ValueError(msg)
        # The preceding check rejects surplus and missing cells, so the
        # remaining keys and cell values are exactly strings.
        populated = cast("dict[str, str]", row)
        _check_patterns(path, number, populated)
        rows[name] = populated
    if not rows:
        msg = f"{path}: empty contract inventory"
        raise ValueError(msg)
    return rows


def _textual(path: Path) -> bool:
    """Return whether a file is a template, not a diagram pair or Finder data."""
    return not (
        path.suffix == ".drawio"
        or path.name.endswith(".drawio.svg")
        or path.name == ".DS_Store"
    )


def directory_resources(fs: FileSystem, templates: Path) -> "dict[str, Path]":
    """Map every textual template below one directory to its file."""
    return {
        path.relative_to(templates).as_posix(): path
        for path in fs.rglob(templates, "*")
        if fs.is_file(path) and _textual(path)
    }


def package_resources(
    fs: FileSystem, framework: Path
) -> "tuple[dict[str, Path], Path]":
    """Map each template's path below its skill's templates folder to the file.

    The key is the path relative to `skills/workflow-*/assets/templates/`. A key
    owned by two skills, or a symbolic link, is rejected.
    """
    skills = framework / "skills"
    resources: dict[str, Path] = {}
    for path in sorted(fs.rglob(skills, "*")):
        parts = path.relative_to(skills).parts
        if not parts[0].startswith("workflow-") or parts[1:3] != (
            "assets",
            "templates",
        ):
            continue
        if fs.is_symlink(path):
            msg = f"symlink resource location: {path}"
            raise ValueError(msg)
        if not fs.is_file(path) or not _textual(path):
            continue
        key = "/".join(parts[3:])
        if key in resources:
            msg = f"template owned by two skills: {key}"
            raise ValueError(msg)
        resources[key] = path
    diagram_readme = resources.get(DIAGRAM_README)
    if diagram_readme != framework / OWNER / DIAGRAM_README:
        msg = "diagram library must be owned by workflow-diagrams"
        raise ValueError(msg)
    return resources, diagram_readme.parent
