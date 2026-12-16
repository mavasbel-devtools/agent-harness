# ruff: noqa: CPY001, INP001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note);
# the script is installed into a skill folder, which is no package (INP001).
"""Box check of one draw.io diagram: `python3 box_check.py {file}.drawio`.

Exit 0 and `ok` when the single page holds 1 to 15 boxes and no box inside
another box (activation bars on a lifeline and rows of a stacked list are
allowed). Exit 1 with one line per failed rule. Exit 2 with one line on
standard error when the file cannot be read or parsed. Standard library only:
the script is installed with its skill and imports nothing from the harness.
"""

import sys
import xml.etree.ElementTree as ET

# Runtime import: an `if TYPE_CHECKING:` block would only add an equivalent
# mutant (`if not TYPE_CHECKING:`) to the mutation tier.
from collections.abc import Sequence  # noqa: TC003
from typing import NamedTuple, Optional
from xml.parsers import expat

MAX_BOXES = 15
WRAPPERS = ("object", "UserObject")
# Flags are tested by membership, not ==: expat returns one-character strings
# as cached objects, so an `is` mutant of == would be equivalent.
VERTEX_FLAG = frozenset({"1"})
LAYER_PARENT = frozenset({"0"})


class Cell(NamedTuple):
    """What the box rule reads from one graph cell."""

    parent: Optional[str]  # noqa: FA100 - Python 3.9 evaluates this annotation
    style: str
    vertex: bool


def _reject_entity(*_: object) -> None:
    message = "XML entity declarations are not allowed"
    raise ValueError(message)


def parse_xml(data: bytes) -> ET.Element:
    """Parse XML after rejecting every entity declaration (XML bomb vector)."""
    checker = expat.ParserCreate()
    checker.EntityDeclHandler = _reject_entity
    checker.Parse(data, True)  # noqa: FBT003 - expat's positional isfinal flag
    return ET.fromstring(data)  # noqa: S314 - entity declarations rejected above


def page_root(document: ET.Element) -> "ET.Element | None":
    """Return the `root` of the only uncompressed page, else None."""
    pages = document.findall("./diagram")
    if document.tag != "mxfile" or len(pages) != 1:
        return None
    (page,) = pages
    return page.find("./mxGraphModel/root")


def read_cells(root: ET.Element) -> tuple[dict[str, Cell], list[str]]:
    """Read every cell of a page root; return the cells and structural errors."""
    cells: dict[str, Cell] = {}
    errors: list[str] = []
    for element in root:
        cell = element if element.tag == "mxCell" else None
        if element.tag in WRAPPERS:
            cell = element.find("mxCell")
        identity = element.get("id", "" if cell is None else cell.get("id", ""))
        if cell is None:
            errors.append(f"element {element.tag} id={identity} has no mxCell")
            continue
        if not identity or identity in cells:
            errors.append(f"missing or duplicate cell id {identity}")
            continue
        cells[identity] = Cell(
            cell.get("parent"), cell.get("style", ""), cell.get("vertex") in VERTEX_FLAG
        )
    errors.extend(
        f"cell {identity}: parent {cell.parent} does not exist"
        for identity, cell in cells.items()
        if cell.parent is not None and cell.parent not in cells
    )
    return cells, errors


def _container(cell: Cell) -> bool:
    """Return whether a box may hold other boxes (lifeline or stacked list)."""
    stacked = cell.style.startswith("swimlane;") and "childLayout=stackLayout" in (
        cell.style
    )
    return stacked or "shape=umlLifeline" in cell.style


def count_boxes(root: ET.Element) -> tuple[int, list[str]]:
    """Return the number of boxes and the ids of boxes nested in another box."""
    cells = read_cells(root)[0]
    layers = {
        identity for identity, cell in cells.items() if cell.parent in LAYER_PARENT
    }
    boxes = [
        identity
        for identity, cell in cells.items()
        if cell.vertex and cell.parent in layers and not cell.style.startswith("text;")
    ]
    nested = [
        identity
        for identity, cell in cells.items()
        if cell.vertex
        and cell.parent in cells
        and cells[cell.parent].vertex
        and not _container(cells[cell.parent])
    ]
    return len(boxes), nested


def box_errors(root: ET.Element) -> list[str]:
    """Return every rule failure of one page root, empty when the page passes."""
    errors = read_cells(root)[1]
    boxes, nested = count_boxes(root)
    if not 1 <= boxes <= MAX_BOXES:
        errors.append(f"boxes={boxes} (require 1..{MAX_BOXES})")
    if nested:
        errors.append(f"nested={nested}")
    return errors


def main(argv: "Sequence[str] | None" = None) -> int:
    """Check the one file named in `argv` (default: the process arguments)."""
    arguments = sys.argv[1:] if argv is None else list(argv)
    if len(arguments) != 1:
        sys.stderr.write("usage: python3 box_check.py {file}.drawio\n")
        return 2
    (name,) = arguments
    try:
        with open(name, "rb") as stream:  # noqa: PTH123 - a plain file name
            document = parse_xml(stream.read())
    except (OSError, ValueError, ET.ParseError, expat.ExpatError) as error:
        sys.stderr.write(f"{name}: cannot read: {error}\n")
        return 2
    root = page_root(document)
    errors = (
        ["must have exactly one uncompressed page"]
        if root is None
        else box_errors(root)
    )
    sys.stdout.write("".join(f"{name}: {error}\n" for error in errors) or "ok\n")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
