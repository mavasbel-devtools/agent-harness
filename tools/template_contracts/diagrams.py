# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Diagram library checks: inventory, page, title, boxes, notation and export."""

import html
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Callable, NamedTuple, Optional
from xml.parsers import expat

from tools.common.ports import FileSystem

DIAGRAM_KINDS = {
    "context": "Context",
    "product-tree": "Product tree",
    "architecture": "Architecture",
    "sequence": "Sequence",
    "state": "State",
    "data-model": "Data model",
    "flowchart": "Flowchart",
    "deployment": "Deployment",
    "class": "Class",
    "threat-model": "Threat model",
    "user-flow": "User flow",
    "wireframe": "Wireframe",
    "component-library": "Component library",
    "plan": "Plan",
}
SVG = "{http://www.w3.org/2000/svg}"
VISIBLE = frozenset(
    SVG + tag for tag in ("path", "rect", "text", "image", "foreignObject")
)
BoxCounter = Callable[[ET.Element], tuple[int, list[str]]]
ROLES = ("core", "port", "adapter", "composition root")
OUTWARD = frozenset(
    {
        ("core", "adapter"),
        ("port", "adapter"),
        ("port", "core"),
        ("port", "composition root"),
    }
)
ER_ENDS = frozenset(
    {"ERone", "ERmandOne", "ERmany", "ERoneToMany", "ERzeroToOne", "ERzeroToMany"}
)
BOUNDARIES = frozenset({"SystemScopeBoundary", "ContainerScopeBoundary"})
GUARD = re.compile(r"\[.+\]")
STEP = re.compile(r"\d+\. ")
RUNNER = re.compile(r"\[[^\[\]]+\]$")
LINE_BREAK = re.compile(r"<br\s*/?>")


class Cell(NamedTuple):
    """One draw.io graph cell, reduced to what the diagram checks read."""

    parent: Optional[str]  # noqa: FA100 - Python 3.9 evaluates these annotations
    style: str
    vertex: bool
    edge: bool
    source: Optional[str]  # noqa: FA100
    target: Optional[str]  # noqa: FA100
    label: str
    attrs: dict[str, str]  # cell attributes, overridden by its wrapper's
    geometry: tuple[float, float, float, float]  # x, y, width, height


Graph = dict[str, Cell]
Rule = tuple[bool, str]


def parse_xml(data: bytes) -> ET.Element:
    """Parse repository XML after rejecting every entity declaration.

    Entity declarations are the expansion vector of XML bombs. Draw.io exports
    carry only an inert public DOCTYPE without an internal subset.
    """

    def reject(*_: object) -> None:
        message = "XML entity declarations are not allowed"
        raise ValueError(message)

    checker = expat.ParserCreate()
    checker.EntityDeclHandler = reject
    checker.Parse(data, True)  # noqa: FBT003 - expat's positional isfinal flag
    return ET.fromstring(data)  # noqa: S314 - entity declarations rejected above


def graph_signature(element: ET.Element) -> "tuple[object, ...]":
    """Compare graph structure independently of editor and attribute order."""
    # Exporters reorder attributes and change editor/page metadata. Compare the
    # actual cell tree, including labels, styles, geometry, links and edges.
    return (
        element.tag,
        tuple(
            sorted(
                (key, html.unescape(html.unescape(value)))
                for key, value in element.attrib.items()
            )
        ),
        (element.text or "").strip(),
        tuple(graph_signature(child) for child in element),
    )


def _geometry(cell: ET.Element) -> "tuple[float, float, float, float]":
    shape = cell.find("mxGeometry")
    attributes = {} if shape is None else shape.attrib
    x, y, width, height = (
        float(attributes.get(key, "0")) for key in ("x", "y", "width", "height")
    )
    return x, y, width, height


def read_cells(root: ET.Element) -> "tuple[dict[str, Cell], list[str]]":
    """Read every cell of a page root; return the cells and structural errors."""
    cells: dict[str, Cell] = {}
    errors: list[str] = []
    for element in root:
        cell = element if element.tag == "mxCell" else element.find("mxCell")
        if cell is None:
            errors.append(f"unexpected graph element {element.tag}")
            continue
        identity = element.get("id", cell.get("id"))
        if identity is None or identity in cells:
            errors.append(f"missing or duplicate cell id {identity!r}")
        label = element.get("label", cell.get("value", ""))
        cells[str(identity)] = Cell(
            cell.get("parent"),
            cell.get("style", ""),
            # pragma: no mutate  equivalent: Eq_Is: expat caches one-character strings
            cell.get("vertex") == "1",
            # pragma: no mutate  equivalent: Eq_Is: expat caches one-character strings
            cell.get("edge") == "1",
            cell.get("source"),
            cell.get("target"),
            html.unescape(html.unescape(label)),
            {**cell.attrib, **element.attrib},
            _geometry(cell),
        )
    return cells, errors


def _has(cell: Cell, token: str) -> bool:
    return token in cell.style.split(";")


def _style(cell: Cell) -> "dict[str, str]":
    pairs = (item.partition("=") for item in cell.style.split(";"))
    return {key: value for key, _, value in pairs}


def _labelled(cell: Cell) -> bool:
    return bool(cell.label.strip())


def _edges(graph: Graph) -> "list[Cell]":
    return [cell for cell in graph.values() if cell.edge]


def _boxes(graph: Graph) -> "dict[str, Cell]":
    """Return the vertices on a layer that are no text cells."""
    # pragma: no mutate  equivalent: Eq_Is: expat caches one-character strings
    layers = {identity for identity, cell in graph.items() if cell.parent == "0"}
    return {
        identity: cell
        for identity, cell in graph.items()
        if cell.vertex and cell.parent in layers and not cell.style.startswith("text;")
    }


def _any(graph: Graph, token: str) -> bool:
    return any(_has(cell, token) for cell in _boxes(graph).values())


def _count(graph: Graph, token: str) -> int:
    return sum(_has(cell, token) for cell in _boxes(graph).values())


def _c4(graph: Graph, kind: str) -> "list[Cell]":
    return [cell for cell in graph.values() if cell.attrs.get("c4Type") == kind]


def _relationships(graph: Graph) -> bool:
    return all(
        cell.attrs.get("c4Type") == "Relationship" and _labelled(cell)
        for cell in _edges(graph)
    )


def _outgoing(graph: Graph, identity: str) -> "list[str]":
    return [cell.label for cell in _edges(graph) if cell.source == identity]


def _stacked(graph: Graph) -> "list[str]":
    """Return the stacked-list boxes (entities, classes) that hold a row."""
    return [
        identity
        for identity, cell in _boxes(graph).items()
        if cell.style.startswith("swimlane;")
        and _has(cell, "childLayout=stackLayout")
        and any(row.parent == identity for row in graph.values())
    ]


def _failed(*rules: Rule) -> "list[str]":
    return [message for passed, message in rules if not passed]


def _context(graph: Graph) -> "list[str]":
    systems = _c4(graph, "Software System")
    return _failed(
        (bool(_c4(graph, "Person")), "at least one C4 person"),
        (
            sum(_has(cell, "fillColor=#1061B0") for cell in systems) == 1,
            "exactly one C4 software system",
        ),
        (
            any(_has(cell, "fillColor=#8C8496") for cell in systems),
            "at least one external C4 system",
        ),
        (_relationships(graph), "lines are labelled C4 relationships"),
    )


def _product_tree(graph: Graph) -> "list[str]":
    targets = [cell.target for cell in _edges(graph)]
    parents = sorted(targets.count(identity) for identity in _boxes(graph))
    return _failed(
        (parents == [0] + [1] * (len(parents) - 1), "one root and one parent per node"),
        (
            not any(_labelled(cell) for cell in _edges(graph)),
            "tree lines are unlabelled",
        ),
    )


def _roles(cell: "Cell | None") -> "list[str]":
    label = "" if cell is None else cell.label
    return [role for role in ROLES if f"[{role}]" in label]


def _outward(graph: Graph, edge: Cell) -> bool:
    ends = _roles(graph.get(str(edge.source))), _roles(graph.get(str(edge.target)))
    return any((source, target) in OUTWARD for source in ends[0] for target in ends[1])


def _architecture(graph: Graph) -> "list[str]":
    containers = _c4(graph, "Container") + _c4(graph, "Component")
    return _failed(
        (
            any(cell.attrs.get("c4Type") in BOUNDARIES for cell in graph.values()),
            "one C4 boundary",
        ),
        (bool(containers), "at least one C4 container or component"),
        (
            all(len(_roles(cell)) == 1 for cell in containers),
            "each container names one role",
        ),
        (
            not any(_outward(graph, edge) for edge in _edges(graph)),
            "dependencies point inward",
        ),
        (_relationships(graph), "lines are labelled C4 relationships"),
    )


def _sequence(graph: Graph) -> "list[str]":
    lifelines = {
        identity for identity, cell in graph.items() if _has(cell, "shape=umlLifeline")
    }
    edges = _edges(graph)
    return _failed(
        (len(lifelines) > 1, "at least two lifelines"),
        (
            any(cell.vertex and cell.parent in lifelines for cell in graph.values()),
            "activation bars on lifelines",
        ),
        (
            all(_has(cell, "edgeStyle=sequenceEdgeStyle") for cell in edges),
            "messages use sequenceEdgeStyle",
        ),
        (
            any(
                _has(cell, "dashed=1") and _has(cell, "endArrow=open") for cell in edges
            ),
            "at least one dashed return",
        ),
        (
            any(
                _has(cell, "shape=umlFrame") and cell.label.startswith("alt")
                for cell in graph.values()
            ),
            "an alt frame",
        ),
        (all(_labelled(cell) for cell in edges), "every message is labelled"),
    )


def _state(graph: Graph) -> "list[str]":
    starts = {
        identity
        for identity, cell in _boxes(graph).items()
        if _has(cell, "shape=startState")
    }
    edges = _edges(graph)
    return _failed(
        (len(starts) == 1, "exactly one initial state"),
        (_any(graph, "shape=endState"), "at least one final state"),
        (_any(graph, "rounded=1"), "at least one state"),
        (
            all(_labelled(cell) for cell in edges if cell.source not in starts),
            "transitions are labelled",
        ),
        (
            any(GUARD.search(cell.label) for cell in edges),
            "at least one guarded transition",
        ),
    )


def _data_model(graph: Graph) -> "list[str]":
    edges = _edges(graph)
    return _failed(
        (len(_stacked(graph)) > 1, "at least two entities with fields"),
        (
            all(
                _has(cell, "edgeStyle=entityRelationEdgeStyle")
                and _style(cell).get("startArrow") in ER_ENDS
                and _style(cell).get("endArrow") in ER_ENDS
                for cell in edges
            ),
            "crow's-foot ends on both sides",
        ),
        (all(_labelled(cell) for cell in edges), "relations are labelled"),
    )


def _decisions(graph: Graph) -> "list[str]":
    return [
        identity
        for identity, cell in _boxes(graph).items()
        if _has(cell, "shape=mxgraph.flowchart.decision")
    ]


def _flowchart(graph: Graph) -> "list[str]":
    decisions = _decisions(graph)
    return _failed(
        (
            _count(graph, "shape=mxgraph.flowchart.terminator") > 1,
            "a start and an outcome terminator",
        ),
        (bool(decisions), "at least one decision"),
        (
            all(sorted(_outgoing(graph, each)) == ["no", "yes"] for each in decisions),
            "decision branches read yes and no",
        ),
    )


def _steps(cell: Cell) -> "list[str]":
    lines = (line.strip() for line in LINE_BREAK.sub("\n", cell.label).splitlines())
    return [line for line in lines if STEP.match(line)]


def _acyclic(graph: Graph) -> bool:
    links = [(cell.source, cell.target) for cell in _edges(graph)]
    remaining = {end for link in links for end in link}
    while True:
        blocked = {target for source, target in links if source in remaining}
        free = {node for node in remaining if node not in blocked}
        if not free:
            return not remaining
        remaining -= free


def _plan(graph: Graph) -> "list[str]":
    boxes = _boxes(graph).values()
    return _failed(
        (len(boxes) > 1, "at least two stages"),
        (
            all(
                _steps(cell) and all(RUNNER.search(step) for step in _steps(cell))
                for cell in boxes
            ),
            "each step names its runner",
        ),
        (
            not any(_labelled(cell) for cell in _edges(graph)),
            "stage lines are unlabelled",
        ),
        (_acyclic(graph), "stages form no cycle"),
    )


def _deployment(graph: Graph) -> "list[str]":
    return _failed(
        (_any(graph, "shape=cube"), "at least one deployment node"),
        (bool(_c4(graph, "Container")), "at least one C4 container"),
        (all(_labelled(cell) for cell in _edges(graph)), "connections are labelled"),
    )


def _relation(edge: Cell) -> str:
    """Name the UML relation drawn by an edge's arrow ends, or return ''."""
    style = _style(edge)
    if (style.get("startArrow"), style.get("startFill")) == ("diamondThin", "1"):
        return "composition"
    if (style.get("endArrow"), style.get("endFill")) == ("block", "0"):
        return "generalization"
    if style.get("endArrow") == "open":
        return "association"
    return ""


def _class(graph: Graph) -> "list[str]":
    edges = _edges(graph)
    return _failed(
        (len(_stacked(graph)) > 1, "at least two classes"),
        (all(_relation(cell) for cell in edges), "UML relation ends"),
        (
            all(
                _labelled(cell)
                for cell in edges
                if _relation(cell) in {"association", "composition"}
            ),
            "associations and compositions are labelled",
        ),
    )


def _inside(cell: Cell, area: Cell) -> bool:
    """Return whether the centre of `cell` lies inside `area`."""
    x, y, width, height = cell.geometry
    left, top, area_width, area_height = area.geometry
    centre_x, centre_y = x + width / 2, y + height / 2
    return (
        left <= centre_x <= left + area_width and top <= centre_y <= top + area_height
    )


def _crosses(graph: Graph, edge: Cell, area: Cell) -> bool:
    source, target = graph.get(str(edge.source)), graph.get(str(edge.target))
    if source is None or target is None:
        return False
    sides = (_inside(source, area), _inside(target, area))
    return True in sides and False in sides


def _threat_model(graph: Graph) -> "list[str]":
    boundaries = [
        cell
        for cell in _boxes(graph).values()
        if _has(cell, "dashed=1")
        and _has(cell, "strokeColor=#FF3333")
        and _has(cell, "fillColor=none")
    ]
    edges = _edges(graph)
    return _failed(
        (bool(boundaries), "at least one trust boundary"),
        (_any(graph, "shape=umlActor"), "at least one actor"),
        (_any(graph, "shape=cylinder3"), "at least one asset"),
        (_any(graph, "shape=note"), "at least one mitigation note"),
        (all(_labelled(cell) for cell in edges), "data flows are labelled"),
        (
            any(_crosses(graph, cell, area) for cell in edges for area in boundaries),
            "a data flow crosses the trust boundary",
        ),
    )


def _distinct_labels(labels: "list[str]") -> bool:
    names = [label.strip() for label in labels]
    return all(names) and all(names.count(name) < 2 for name in names)  # noqa: PLR2004


def _user_flow(graph: Graph) -> "list[str]":
    decisions = _decisions(graph)
    return _failed(
        (
            _count(graph, "shape=mxgraph.flowchart.terminator") > 1,
            "an entry and an outcome terminator",
        ),
        (bool(decisions), "at least one decision"),
        (
            all(_distinct_labels(_outgoing(graph, each)) for each in decisions),
            "user choices are labelled",
        ),
    )


def _within(cell: Cell, area: Cell) -> bool:
    """Return whether `cell` lies wholly inside `area`."""
    x, y, width, height = cell.geometry
    left, top, area_width, area_height = area.geometry
    return (
        left <= x
        and top <= y
        and x + width <= left + area_width
        and y + height <= top + area_height
    )


def _wireframe(graph: Graph) -> "list[str]":
    boxes = _boxes(graph).values()
    windows = [
        cell for cell in boxes if _has(cell, "shape=mxgraph.mockup.containers.window")
    ]
    buttons = [
        cell for cell in boxes if _has(cell, "shape=mxgraph.mockup.buttons.button")
    ]
    parts = buttons + [
        cell for cell in boxes if _has(cell, "rounded=0") and _has(cell, "dashed=1")
    ]
    return _failed(
        (len(windows) == 1, "exactly one screen"),
        (
            all(_within(cell, area) for cell in parts for area in windows),
            "regions lie inside the screen",
        ),
        (bool(buttons), "a primary action button"),
        (_any(graph, "shape=note"), "at least one annotation"),
    )


def _component_library(graph: Graph) -> "list[str]":
    components = [cell for cell in _boxes(graph).values() if "variants:" in cell.label]
    return _failed(
        (_any(graph, "shape=hexagon"), "at least one token"),
        (
            len(components) > 1 and all("states:" in cell.label for cell in components),
            "each component lists its states",
        ),
        (
            all(_labelled(cell) for cell in _edges(graph) if _has(cell, "dashed=1")),
            "token uses are labelled",
        ),
    )


NOTATION: "dict[str, Callable[[Graph], list[str]]]" = {
    "context": _context,
    "product-tree": _product_tree,
    "architecture": _architecture,
    "sequence": _sequence,
    "state": _state,
    "data-model": _data_model,
    "flowchart": _flowchart,
    "plan": _plan,
    "deployment": _deployment,
    "class": _class,
    "threat-model": _threat_model,
    "user-flow": _user_flow,
    "wireframe": _wireframe,
    "component-library": _component_library,
}


def notation_errors(slug: str, graph: Graph) -> "list[str]":
    """Return the failed notation assertions of one diagram of kind `slug`."""
    return _failed(
        (
            all(
                cell.source in graph and cell.target in graph for cell in _edges(graph)
            ),
            "every line joins two cells",
        ),
        (
            not any("link" in cell.attrs for cell in graph.values()),
            "templates carry no link",
        ),
    ) + NOTATION[slug](graph)


def _inventory_errors(fs: FileSystem, directory: Path) -> "list[str]":
    """Require exactly one source/export pair per declared diagram kind."""
    expected = {
        f"{slug}{suffix}"
        for slug in DIAGRAM_KINDS
        for suffix in (".drawio", ".drawio.svg")
    }
    # Only the directory's own entries count; a missing directory has none.
    _, folders, files = next(fs.walk(directory, strict=False), ("", [], []))
    actual = {name for name in folders + files if name.endswith((".drawio", ".svg"))}
    missing = [
        f"designs/diagrams/{name}: missing diagram source/export pair member"
        for name in sorted(expected - actual)
    ]
    unlisted = [
        f"designs/diagrams/{name}: unlisted diagram; declare its kind in DIAGRAM_KINDS"
        for name in sorted(actual - expected)
    ]
    return missing + unlisted


def _graph_errors(
    source: Path, slug: str, root: ET.Element, count_boxes: BoxCounter
) -> "list[str]":
    """Check the cells, the title, the box limit and the notation of one page."""
    cells, problems = read_cells(root)
    errors = [f"{source}: {problem}" for problem in problems]
    kind = DIAGRAM_KINDS[slug]
    title = cells.get("title")
    if (
        title is None
        or not title.style.startswith("text;")
        or title.label != f"{kind}: {{scope}}"
    ):
        expected = f"{kind}: {{scope}}"
        errors.append(
            f"{source}: title must be a text cell named 'title' with '{expected}'"
        )
    boxes, nested = count_boxes(root)
    if not 1 <= boxes <= 15 or nested:  # noqa: PLR2004 - AGENTS.md 8.4 box limit
        errors.append(
            f"{source}: box gate failed: boxes={boxes} (require 1..15), nested={nested}"
        )
    errors.extend(
        f"{source}: {slug} notation: {assertion}"
        for assertion in notation_errors(slug, cells)
    )
    return errors


def _only_root(document: ET.Element) -> "ET.Element | None":
    """Return the model root of a document's only page, else None."""
    pages = document.findall("./diagram")
    if len(pages) != 1:
        return None
    (page,) = pages
    return page.find("./mxGraphModel/root")


def _export_errors(
    fs: FileSystem, source: Path, export: Path, root: ET.Element
) -> "list[str]":
    """Require a visible SVG whose embedded model equals the source model."""
    svg = parse_xml(fs.read_bytes(export))
    content = svg.get("content")
    if svg.tag != SVG + "svg" or not content:
        return [f"{export}: SVG export lacks embedded draw.io content"]
    errors = []
    if not any(element.tag in VISIBLE for element in svg.iter()):
        errors.append(f"{export}: empty SVG rendering; export visible diagram content")
    embedded_root = _only_root(parse_xml(content.encode("utf-8")))
    if embedded_root is None:
        errors.append(f"{export}: embedded diagram must have one editable page")
    elif graph_signature(root) != graph_signature(embedded_root):
        errors.append(
            f"{export}: stale SVG embedded model differs from source; "
            f"re-export {source}"
        )
    return errors


def _pair_errors(
    fs: FileSystem, source: Path, slug: str, count_boxes: BoxCounter
) -> "list[str]":
    """Check one editable source and its SVG export."""
    document = parse_xml(fs.read_bytes(source))
    pages = document.findall("./diagram")
    if document.tag != "mxfile" or len(pages) != 1:
        return [f"{source}: diagram must have exactly one page"]
    (page,) = pages
    root = page.find("./mxGraphModel/root")
    if root is None:
        return [f"{source}: missing editable mxGraphModel/root"]
    export = source.with_name(source.name + ".svg")
    # mtimes are deliberately irrelevant: a git checkout can assign the
    # same timestamp to both files or write the source after the export.
    return _graph_errors(source, slug, root, count_boxes) + _export_errors(
        fs, source, export, root
    )


def validate_diagrams(
    fs: FileSystem, directory: Path, count_boxes: BoxCounter
) -> "list[str]":
    """Check diagram inventory, editable graphs, notation and SVG equality."""
    errors = _inventory_errors(fs, directory)
    for slug in DIAGRAM_KINDS:
        source = directory / f"{slug}.drawio"
        export = directory / f"{slug}.drawio.svg"
        if not fs.is_file(source) or not fs.is_file(export):
            continue
        try:
            errors.extend(_pair_errors(fs, source, slug, count_boxes))
        # expat checks the document before ElementTree parses it, so every
        # syntax error arrives as ExpatError, never as ET.ParseError.
        except (expat.ExpatError, ValueError, OSError) as error:
            errors.append(f"{source} / {export}: invalid diagram XML: {error}")
    return errors
