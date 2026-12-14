"""Validate template contracts using Python's standard library only.

TSV cells contain semicolon-separated required regular expressions; alternatives
use |. Matching ignores case, Markdown punctuation, and hyphenation. No heading
names are prescribed. Add a contract deliberately when adding a template.
"""

from __future__ import annotations

import argparse
import csv
import html
import itertools
import os
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple, cast
from xml.parsers import expat

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

ROOT = Path(__file__).resolve().parents[1]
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
DIAGRAM_README = "designs/diagrams/README.md"

# Limits of the content checks.
SHARED_INVARIANT_MAX_WORDS = 75
SUBSTANTIVE_MIN_WORDS = 24
TEMPLATE_MIN_WORDS = 35
REPEATED_PARAGRAPHS_LIMIT = 2
REPEATED_WORDS_LIMIT = 80
GENERIC_TABLE_COLUMNS = 2
METADATA_MIN_ROWS = 3
MAX_DIAGRAM_BOXES = 15

GENERIC_FILLER = (
    (
        r"\*\*(?:Decision|Required evidence|Failure handling):\*\*\s*"
        r"<(?:decision|evidence|handling)>"
    ),
    (
        r"(?i)fill (?:in|out) (?:the|this) (?:table|section) "
        r"(?:as appropriate|with relevant information)"
    ),
)
RUNNABLE_GATE = (
    r"(?:command|invocation|validator|runner|verifier|test).{0,360}"
    r"(?:exit|output|expected|pass|threshold|count)"
    r"|(?:expected|pass|threshold).{0,220}(?:command|invocation|verifier)"
)
METADATA_KEYS = {
    "objective",
    "repository",
    "session record",
    "worktree",
    "base commit",
    "plan file",
    "approval sidecar path",
    "authorization source",
    "scratch",
    "steps done total",
    "final gate",
    "integration",
    "open work",
    "phase",
    "progress",
    "current step",
    "last gate result",
    "changed paths",
    "plan path",
}


class Cell(NamedTuple):
    """One draw.io graph cell, reduced to what the diagram gate inspects."""

    parent: str | None
    style: str
    vertex: bool
    label: str


def normalize(text: str) -> str:
    """Normalize case, punctuation and whitespace for semantic matching."""
    return " ".join(re.sub(r"[^\w]+", " ", text.casefold()).split())


def body(text: str) -> str:
    """Remove headings before testing substantive body equality."""
    # A copied body must still fail after changing any title or heading.
    return "\n".join(
        line for line in text.splitlines() if not re.match(r"^\s*#{1,6}\s", line)
    )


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


def _check_patterns(path: Path, number: int, row: dict[str, str]) -> None:
    """Require every contract cell to hold compilable, non-empty expressions."""
    for key, value in row.items():
        if key == "path" or value == "-":
            continue
        for pattern in value.split(";"):
            if not pattern:
                msg = f"{path}:{number}: empty {key} expression"
                raise ValueError(msg)
            re.compile(pattern)


def read_manifest(path: Path, fields: list[str]) -> dict[str, dict[str, str]]:
    """Read the exact TSV columns and reject malformed contract rows."""
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if reader.fieldnames != fields:
            msg = f"{path}: expected TSV columns {fields}, got {reader.fieldnames}"
            raise ValueError(msg)
        rows: dict[str, dict[str, str]] = {}
        # DictReader has no custom field names or row factories here. Header
        # keys are strings; surplus cells use None and missing cells are None.
        raw_rows = cast("Iterator[dict[str | None, str | list[str] | None]]", reader)
        for number, row in enumerate(raw_rows, 2):
            # Only the surplus-cells key (None), never "path", can hold a list.
            name = cast("str | None", row["path"])
            if not name or name.startswith("/") or ".." in Path(name).parts:
                msg = f"{path}:{number}: unsafe or empty template path {name!r}"
                raise ValueError(msg)
            if name in rows:
                msg = f"{path}:{number}: duplicate contract for {name}"
                raise ValueError(msg)
            if None in row or any(not value for value in row.values()):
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


def shared_invariant(paragraph: str) -> bool:
    """Exempt only short diagram-storage and test-accounting invariants.

    Whole documents are never exempt from equality checks. Long substantive
    paragraphs cannot hide behind one mention of a common invariant.
    """
    words = paragraph.split()
    if len(words) > SHARED_INVARIANT_MAX_WORDS:
        return False
    diagram = bool(
        re.match(
            r"(?:store|keep|save|copy) (?:each|the|both|every) (?:diagram )?source\b",
            paragraph,
        )
    )
    diagram = diagram and all(word in words for word in ("source", "svg", "export"))
    accounting = bool(
        re.match(r"(?:mutation )?score (?:is|equals|killed)\b", paragraph)
    )
    accounting = accounting and all(
        word in words for word in ("killed", "timeout", "survived", "coverage")
    )
    return diagram or accounting


def _paragraphs(text: str) -> list[str]:
    """Split only at the fixed, noncapturing paragraph boundary pattern."""
    # This literal has no capture groups, so no optional group can add None.
    return cast("list[str]", re.split(r"\n\s*\n", text))


def substantive_paragraphs(text: str) -> set[str]:
    """Collect substantive non-invariant prose and table rows."""
    result = set()
    for paragraph in _paragraphs(body(text)):
        # Table rows are independent field specifications, not a prose paragraph.
        chunks = (
            paragraph.splitlines()
            if paragraph.lstrip().startswith("|")
            else [paragraph]
        )
        for chunk in chunks:
            normalized = normalize(chunk)
            if len(normalized.split()) >= SUBSTANTIVE_MIN_WORDS and not (
                shared_invariant(normalized)
            ):
                result.add(normalized)
    return result


def diagram_instructions(text: str) -> str:
    """Read diagram sections, not an incidental model word elsewhere in prose."""
    sections = []
    active = False
    for line in text.splitlines():
        if re.match(r"^#{1,6}\s", line):
            active = bool(
                re.search(r"diagram|visual model|notation", line, re.IGNORECASE)
            )
        if active:
            sections.append(line)
    if not sections:
        sections = [
            paragraph
            for paragraph in _paragraphs(text)
            if re.search(r"diagram|drawio", paragraph, re.IGNORECASE)
        ]
    return normalize("\n".join(sections))


def inherited_diagram_storage(instructions: str, rules: Path) -> bool:
    """Verify an explicit reference to authoritative storage obligations."""
    # A verified authoritative reference is preferable to copying the same
    # source/export invariant into every document. Only these two obligations
    # may be inherited; model kinds and modeled content remain case-specific.
    reference = r"agents(?: md)?(?: section)? 8 4"
    if not re.search(reference, instructions) or not rules.is_file():
        return False
    section = re.search(
        r"(?ms)^4\. \*\*Diagrams\*\*.*?(?=^\d+\. \*\*|\Z)",
        rules.read_text(encoding="utf-8"),
    )
    return section is not None and all(
        term in normalize(section[0]).split()
        for term in ("source", "svg", "export", "embeds", "gate")
    )


def generic_tables(text: str) -> Iterator[str]:
    """Yield generic boilerplate headers, preserving specific metadata tables."""
    for paragraph in _paragraphs(text):
        rows = [
            line.strip()
            for line in paragraph.splitlines()
            if line.strip().startswith("|")
        ]
        if not rows:
            continue
        header = [normalize(cell) for cell in rows[0].strip("|").split("|")]
        keys = [normalize(row.strip("|").split("|")[0]) for row in rows[2:]]
        generic = (
            len(header) == GENERIC_TABLE_COLUMNS
            and header[0] in {"field", "item", "aspect"}
            and header[1] in {"value", "detail", "details", "description"}
        )
        # A closed set of real plan/session metadata is not a generic body form.
        metadata = len(keys) >= METADATA_MIN_ROWS and set(keys) <= METADATA_KEYS
        triad = {"decision", "required evidence", "failure handling"} <= set(keys)
        if triad or (generic and not metadata):
            yield rows[0]


def graph_signature(element: ET.Element) -> tuple[object, ...]:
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


def _inventory_errors(directory: Path) -> list[str]:
    """Require exactly one source/export pair per declared diagram kind."""
    expected = {
        f"{slug}{suffix}"
        for slug in DIAGRAM_KINDS
        for suffix in (".drawio", ".drawio.svg")
    }
    actual = (
        {
            path.name
            for path in directory.iterdir()
            if path.name.endswith((".drawio", ".svg"))
        }
        if directory.is_dir()
        else set()
    )
    missing = [
        f"designs/diagrams/{name}: missing diagram source/export pair member"
        for name in sorted(expected - actual)
    ]
    unlisted = [
        f"designs/diagrams/{name}: unlisted diagram; declare its kind in DIAGRAM_KINDS"
        for name in sorted(actual - expected)
    ]
    return missing + unlisted


def _cells(source: Path, root: ET.Element, errors: list[str]) -> dict[str, Cell]:
    """Read every graph cell of the page, reporting malformed or duplicate ids."""
    cells: dict[str, Cell] = {}
    for element in root:
        cell = element if element.tag == "mxCell" else element.find("mxCell")
        if cell is None:
            errors.append(f"{source}: unexpected graph element {element.tag}")
            continue
        identity = element.get("id", cell.get("id"))
        if identity is None or identity in cells:
            errors.append(f"{source}: missing or duplicate cell id {identity!r}")
        cells[str(identity)] = Cell(
            cell.get("parent"),
            cell.get("style", ""),
            cell.get("vertex") == "1",
            html.unescape(html.unescape(element.get("value", cell.get("value", "")))),
        )
    return cells


def _nested(cells: dict[str, Cell], layers: set[str]) -> list[str]:
    """List boxes drawn inside other boxes, except lifelines and stacked lists."""
    nested = []
    for identity, cell in cells.items():
        if not cell.vertex or cell.parent in layers or cell.parent not in cells:
            continue
        container = cells[cell.parent]
        stacked = (
            container.style.startswith("swimlane;")
            and "childLayout=stackLayout" in container.style
        )
        if (
            container.vertex
            and "shape=umlLifeline" not in container.style
            and not stacked
        ):
            nested.append(identity)
    return nested


def _graph_errors(source: Path, kind: str, cells: dict[str, Cell]) -> list[str]:
    """Check the title cell and the box limit of one diagram page."""
    errors = []
    title = cells.get("title")
    if (
        title is None
        or not title.style.startswith("text;")
        or title.label != f"{kind}: <scope>"
    ):
        errors.append(
            f"{source}: title must be a text cell named 'title' with '{kind}: <scope>'"
        )
    layers = {identity for identity, cell in cells.items() if cell.parent == "0"}
    boxes = [
        identity
        for identity, cell in cells.items()
        if cell.vertex and cell.parent in layers and not cell.style.startswith("text;")
    ]
    nested = _nested(cells, layers)
    if not 1 <= len(boxes) <= MAX_DIAGRAM_BOXES or nested:
        errors.append(
            f"{source}: box gate failed: boxes={len(boxes)} "
            f"(require 1..{MAX_DIAGRAM_BOXES}), nested={nested}"
        )
    return errors


def _export_errors(source: Path, export: Path, root: ET.Element) -> list[str]:
    """Require a visible SVG whose embedded model equals the source model."""
    svg = parse_xml(export.read_bytes())
    content = svg.get("content")
    if svg.tag != SVG + "svg" or not content:
        return [f"{export}: SVG export lacks embedded draw.io content"]
    errors = []
    visible = {SVG + tag for tag in ("path", "rect", "text", "image", "foreignObject")}
    if not any(element.tag in visible for element in svg.iter()):
        errors.append(f"{export}: empty SVG rendering; export visible diagram content")
    embedded = parse_xml(content.encode("utf-8"))
    embedded_root = embedded.find("./diagram/mxGraphModel/root")
    if len(embedded.findall("./diagram")) != 1 or embedded_root is None:
        errors.append(f"{export}: embedded diagram must have one editable page")
    elif graph_signature(root) != graph_signature(embedded_root):
        errors.append(
            f"{export}: stale SVG embedded model differs from source; "
            f"re-export {source}"
        )
    return errors


def _pair_errors(source: Path, export: Path, kind: str) -> list[str]:
    """Check one editable source and its SVG export."""
    document = parse_xml(source.read_bytes())
    pages = document.findall("./diagram")
    if document.tag != "mxfile" or len(pages) != 1:
        return [f"{source}: diagram must have exactly one page"]
    root = pages[0].find("./mxGraphModel/root")
    if root is None:
        return [f"{source}: missing editable mxGraphModel/root"]
    errors: list[str] = []
    cells = _cells(source, root, errors)
    errors.extend(_graph_errors(source, kind, cells))
    errors.extend(_export_errors(source, export, root))
    # mtimes are deliberately irrelevant: a git checkout can assign the
    # same timestamp to both files or write the source after the export.
    return errors


def validate_diagrams(directory: Path) -> list[str]:
    """Check diagram inventory, editable graphs and embedded SVG equality."""
    errors = _inventory_errors(directory)
    for slug, kind in DIAGRAM_KINDS.items():
        source = directory / f"{slug}.drawio"
        export = directory / f"{slug}.drawio.svg"
        if not source.is_file() or not export.is_file():
            continue
        try:
            errors.extend(_pair_errors(source, export, kind))
        except (ET.ParseError, expat.ExpatError, ValueError, OSError) as error:
            errors.append(f"{source} / {export}: invalid diagram XML: {error}")
    return errors


def directory_resources(templates: Path) -> dict[str, Path]:
    """Map every textual template below one directory to its file."""
    return {
        path.relative_to(templates).as_posix(): path
        for path in templates.rglob("*")
        if path.is_file()
        and path.suffix != ".drawio"
        and not path.name.endswith(".drawio.svg")
        and path.name != ".DS_Store"
    }


def _contract_errors(
    name: str, text: str, contracts: dict[str, str], rules: Path
) -> list[str]:
    """Check one template's required words, gate block and diagram obligations."""
    errors = []
    normalized = normalize(re.sub(r"^\s*#\s+.*$", "", text, flags=re.MULTILINE))
    diagram_scope = diagram_instructions(text) if name != DIAGRAM_README else normalized
    inherited_storage = inherited_diagram_storage(diagram_scope, rules)
    if name.endswith(".md") and len(normalized.split()) < TEMPLATE_MIN_WORDS:
        errors.append(
            f"{name}: template has fewer than {TEMPLATE_MIN_WORDS} body words; "
            "provide usable fields/instructions"
        )
    for field, patterns in contracts.items():
        if field == "path" or patterns == "-":
            continue
        scope = diagram_scope if field == "diagram" else normalized
        for pattern in patterns.split(";"):
            inherited = (
                field == "diagram"
                and pattern in {"source", "svg"}
                and inherited_storage
            )
            if not inherited and not re.search(pattern, scope):
                errors.append(f"{name}: missing {field} requirement /{pattern}/")
    # The diagram README describes diagram verification as an operational
    # procedure; it does not define a new project's runtime gate.
    if name.endswith(".md") and name != DIAGRAM_README:
        gate_patterns = contracts["gate"].split(";")
        blocks = [normalize(block) for block in _paragraphs(text)]
        if not any(
            all(re.search(pattern, block) for pattern in gate_patterns)
            and re.search(RUNNABLE_GATE, block)
            for block in blocks
        ):
            errors.append(
                f"{name}: no coherent gate block binds a check/command to an "
                "expected output, exit status or threshold"
            )
    errors.extend(
        f"{name}: generic filler/table boilerplate /{pattern}/; "
        "use case-specific fields"
        for pattern in GENERIC_FILLER
        if re.search(pattern, text)
    )
    errors.extend(
        f"{name}: generic filler/table boilerplate {header!r}; use case-specific "
        "fields (specific plan/session metadata is permitted)"
        for header in generic_tables(text)
    )
    return errors


def _duplication_errors(texts: dict[str, str]) -> list[str]:
    """Reject copied documents, copied bodies and repeated substantive prose."""
    errors = []
    full = {name: normalize(text) for name, text in texts.items()}
    bodies = {name: normalize(body(text)) for name, text in texts.items()}
    paragraphs = {name: substantive_paragraphs(text) for name, text in texts.items()}
    for first, second in itertools.combinations(sorted(texts), 2):
        if full[first] == full[second]:
            errors.append(f"{second}: normalized full-body equality with {first}")
            continue
        if bodies[first] == bodies[second]:
            errors.append(
                f"{second}: copied body from {first} (headings/titles stripped)"
            )
            continue
        common = paragraphs[first] & paragraphs[second]
        words = sum(len(paragraph.split()) for paragraph in common)
        if len(common) >= REPEATED_PARAGRAPHS_LIMIT or words >= REPEATED_WORDS_LIMIT:
            sample = min(common)[:120]
            errors.append(
                f"{second}: repeats {len(common)} substantive paragraphs "
                f"({words} words) from {first}; first repeated text: {sample!r}"
            )
    return errors


def validate(
    schemas_path: Path,
    content_path: Path,
    resources: dict[str, Path],
    *,
    rules: Path,
    diagram_directory: Path | None,
) -> tuple[list[str], int]:
    """Check independent logical contracts without prescribing template headings.

    `diagram_directory` None skips the diagram library check.
    """
    schemas = read_manifest(
        schemas_path, ["path", "artifacts", "gate", "negative", "diagram"]
    )
    contents = read_manifest(content_path, ["path", "required-semantics"])
    actual = set(resources)
    errors: list[str] = []
    for label, inventory in (("schema", schemas), ("semantic", contents)):
        errors.extend(
            f"{name}: unlisted file; add an independent {label} contract"
            for name in sorted(actual - inventory.keys())
        )
        errors.extend(
            f"{name}: missing template required by {label} inventory"
            for name in sorted(inventory.keys() - actual)
        )
    texts = {
        name: resources[name].read_text(encoding="utf-8")
        for name in sorted(actual & schemas.keys() & contents.keys())
    }
    for name, text in texts.items():
        contracts = {**schemas[name], **contents[name]}
        errors.extend(_contract_errors(name, text, contracts, rules))
    errors.extend(_duplication_errors(texts))
    if diagram_directory is not None:
        errors.extend(validate_diagrams(diagram_directory))
    return errors, len(actual)


# Isolated controls: every case copies a known-valid fixture and changes it.

ALPHA = (
    "# Consensus design\n\nQuorum, replica and consensus fields identify "
    "participating nodes, their vote weights and the minimum agreement needed "
    "before accepting an operation.\n\n"
    "Output ledger records the selected leader and committed term for each "
    "participant.\n\n"
    "Verification command: <command>. Expected result: <exit status and "
    "assertion>.\n\n"
    "Invalid input: <rejection and preserved state>.\n\n"
    "## Diagram contract\n\nFlowchart consensus source and SVG: <paths>.\n\n"
    "## Metadata\n\n| Field | Value |\n| --- | --- |\n"
    "| Objective | <result> |\n| Repository | <path> |\n| Scratch | <path> |\n"
)
BETA = (
    "# Archive recovery\n\nArchive, restore and retention fields describe the "
    "backup schedule, recovery destination, historical versions and expiry "
    "policy for protected customer records.\n\n"
    "Recovery record links the selected snapshot to the recovered dataset and "
    "its reconciliation totals.\n\n"
    "Check command: <command>. Pass criterion: <exit status and observed "
    "checksum>.\n\n"
    "Denied access: <safe refusal>. State diagram source and SVG: <paths>.\n"
)
SCHEMAS = (
    "path\tartifacts\tgate\tnegative\tdiagram\n"
    "alpha.md\toutput ledger\tverification command;expected result\t"
    "invalid input\tflowchart.{0,70}consensus;source;svg\n"
    "beta.md\trecovery record\tcheck command;pass criterion\tdenied access\t"
    "state;source;svg\n"
)
CONTENT = (
    "path\trequired-semantics\n"
    "alpha.md\tquorum;replica;consensus\n"
    "beta.md\tarchive;restore;retention\n"
)


def _replace(path: Path, old: str, new: str, suffix: str = "") -> None:
    """Replace text in a fixture file and optionally append a suffix."""
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace(old, new) + suffix, encoding="utf-8")


def _append(path: Path, text: str) -> None:
    """Append text to a fixture file."""
    with path.open("a", encoding="utf-8") as stream:
        stream.write(text)


def _copied_body(copy: Path) -> None:
    alpha = (copy / "templates/alpha.md").read_text(encoding="utf-8")
    (copy / "templates/beta.md").write_text(
        "# Different title\n" + body(alpha), encoding="utf-8"
    )


def _full_copy(copy: Path) -> None:
    shutil.copyfile(copy / "templates/alpha.md", copy / "templates/beta.md")


def _unlisted_file(copy: Path) -> None:
    shutil.copyfile(copy / "templates/alpha.md", copy / "templates/unlisted.md")


def _filler_table(copy: Path) -> None:
    _append(copy / "templates/alpha.md", "\n| Field | Value |\n| --- | --- |\n")


def _repeated_paragraphs(copy: Path) -> None:
    paragraphs = (
        "\n\n"
        + " ".join(f"substantive{n}" for n in range(30))
        + "\n\n"
        + " ".join(f"different{n}" for n in range(30))
    )
    for name in ("alpha.md", "beta.md"):
        _append(copy / "templates" / name, paragraphs)


def _disconnected_gate(copy: Path) -> None:
    _replace(
        copy / "templates/alpha.md",
        "Verification command: <command>. Expected result:",
        "Verification command: <command>.\n\nExpected result:",
    )


def _incidental_diagram(copy: Path) -> None:
    _replace(
        copy / "templates/alpha.md",
        "Flowchart consensus source",
        "Wireframe consensus source",
        "\nFlowchart consensus outside the diagram contract.\n",
    )


def _generic_triad(copy: Path) -> None:
    _append(
        copy / "templates/alpha.md",
        "\n| Item | Description |\n| --- | --- |\n"
        "| Decision | <value> |\n| Required evidence | <value> |\n"
        "| Failure handling | <value> |\n",
    )


def _missing_gate(copy: Path) -> None:
    _replace(
        copy / "templates/alpha.md",
        "Verification command: <command>. Expected result: <exit status and "
        "assertion>.",
        "",
    )


def _missing_semantic(copy: Path) -> None:
    _replace(copy / "templates/alpha.md", "Quorum, ", "")


CONTENT_CONTROLS: tuple[tuple[str, str, Callable[[Path], None]], ...] = (
    ("missing gate", "verification command", _missing_gate),
    ("missing semantic field", "quorum", _missing_semantic),
    ("copied body", "headings/titles stripped", _copied_body),
    ("full copy", "full-body equality", _full_copy),
    ("unlisted file", "unlisted file", _unlisted_file),
    ("filler table", "generic filler", _filler_table),
    ("repeated paragraphs", "substantive paragraphs", _repeated_paragraphs),
    ("disconnected gate keywords", "no coherent gate block", _disconnected_gate),
    ("incidental diagram type", "missing diagram requirement", _incidental_diagram),
    ("generic triad", "generic filler", _generic_triad),
)


def _check_fixture(path: Path) -> list[str]:
    """Run the content contracts over one copied fixture without diagrams."""
    return validate(
        path / "schemas.tsv",
        path / "content.tsv",
        directory_resources(path / "templates"),
        rules=path / "AGENTS.md",
        diagram_directory=None,
    )[0]


def _content_fixture(base: Path) -> Path:
    """Write the known-valid two-template fixture."""
    fixture = base / "positive"
    templates = fixture / "templates"
    templates.mkdir(parents=True)
    (fixture / "schemas.tsv").write_text(SCHEMAS, encoding="utf-8")
    (fixture / "content.tsv").write_text(CONTENT, encoding="utf-8")
    (templates / "alpha.md").write_text(ALPHA, encoding="utf-8")
    (templates / "beta.md").write_text(BETA, encoding="utf-8")
    return fixture


def _content_controls(base: Path) -> None:
    """Accept the valid fixture and reject each content defect."""
    fixture = _content_fixture(base)
    errors = _check_fixture(fixture)
    if errors:
        msg = f"positive fixture rejected: {errors}"
        raise ValueError(msg)
    for label, expected, change in CONTENT_CONTROLS:
        copy = base / label.replace(" ", "-")
        shutil.copytree(fixture, copy)
        change(copy)
        if not any(expected in error for error in _check_fixture(copy)):
            msg = f"negative control did not detect {label}"
            raise ValueError(msg)
    reference = base / "reference"
    shutil.copytree(fixture, reference)
    rules = reference / "AGENTS.md"
    rules.write_text(
        "4. **Diagrams**\nsource SVG export embeds gate\n5. **Review**\n",
        encoding="utf-8",
    )
    _replace(
        reference / "templates/alpha.md",
        "Flowchart consensus source and SVG: <paths>.",
        "Flowchart consensus. Apply AGENTS.md section 8.4 storage and export "
        "obligations.",
    )
    errors = _check_fixture(reference)
    if errors:
        msg = f"verified diagram-storage reference rejected: {errors}"
        raise ValueError(msg)
    rules.write_text(
        "4. **Diagrams**\nsource export embeds gate\n5. **Review**\n",
        encoding="utf-8",
    )
    if not any(
        "missing diagram requirement /svg/" in error
        for error in _check_fixture(reference)
    ):
        msg = "broken authoritative diagram-storage reference was accepted"
        raise ValueError(msg)


def _diagram_fixture(base: Path) -> Path:
    """Write one valid source/export pair per diagram kind."""
    fixture = base / "diagram-positive"
    fixture.mkdir()
    for slug, kind in DIAGRAM_KINDS.items():
        document = ET.Element("mxfile")
        page = ET.SubElement(document, "diagram", {"id": "one"})
        model = ET.SubElement(page, "mxGraphModel")
        root = ET.SubElement(model, "root")
        ET.SubElement(root, "mxCell", {"id": "0"})
        ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})
        title = {"id": "title", "parent": "1", "vertex": "1", "style": "text;"}
        title["value"] = f"{kind}: <scope>"
        ET.SubElement(root, "mxCell", title)
        box = {"id": "box", "parent": "1", "vertex": "1", "value": "Example"}
        ET.SubElement(root, "mxCell", box)
        ET.ElementTree(document).write(fixture / f"{slug}.drawio", encoding="utf-8")
        content = ET.tostring(document, encoding="unicode")
        svg = ET.Element(SVG + "svg", {"content": content})
        ET.SubElement(svg, SVG + "rect", {"width": "100", "height": "100"})
        ET.ElementTree(svg).write(fixture / f"{slug}.drawio.svg", encoding="utf-8")
    return fixture


def _graph_root(document: ET.Element) -> ET.Element:
    """Return the editable root of a fixture diagram."""
    root = document.find("./diagram/mxGraphModel/root")
    if root is None:
        msg = "fixture diagram lacks mxGraphModel/root"
        raise ValueError(msg)
    return root


def _cell(document: ET.Element, identity: str) -> ET.Element:
    """Return one fixture cell by id."""
    cell = _graph_root(document).find(f"./mxCell[@id='{identity}']")
    if cell is None:
        msg = f"fixture diagram lacks cell {identity}"
        raise ValueError(msg)
    return cell


def _replace_file(copy: Path, label: str, document: ET.Element) -> bool:
    """Apply a defect that replaces or removes a whole file; report if applied."""
    source = copy / "context.drawio"
    export = copy / "context.drawio.svg"
    if label == "missing export":
        export.unlink()
    elif label == "invalid XML":
        source.write_text("<invalid", encoding="utf-8")
    elif label == "unlisted diagram":
        shutil.copyfile(source, copy / "extra.drawio")
    elif label == "entity declaration":
        bomb = '<!DOCTYPE mxfile [<!ENTITY a "aaaa">]>\n'
        source.write_text(bomb + source.read_text(encoding="utf-8"), encoding="utf-8")
    elif label == "empty rendering":
        content = ET.tostring(document, encoding="unicode")
        empty = ET.Element(SVG + "svg", {"content": content})
        ET.ElementTree(empty).write(export)
    else:
        return False
    return True


def _edit_graph(label: str, document: ET.Element) -> None:
    """Apply a defect inside the source model."""
    root = _graph_root(document)
    if label == "stale export":
        _cell(document, "box").set("value", "New source")
    elif label == "wrong title":
        _cell(document, "title").set("value", "Wrong: <scope>")
    elif label == "too many boxes":
        for number in range(MAX_DIAGRAM_BOXES):
            extra = {"id": f"extra{number}", "vertex": "1", "parent": "1"}
            ET.SubElement(root, "mxCell", extra)
    elif label == "nested boxes":
        nested = {"id": "nested", "vertex": "1", "parent": "box"}
        ET.SubElement(root, "mxCell", nested)
    elif label == "multiple pages":
        ET.SubElement(document, "diagram", {"id": "two"})


def _break_diagram(copy: Path, label: str) -> None:
    """Introduce exactly one diagram defect into a copied fixture."""
    source = copy / "context.drawio"
    document = parse_xml(source.read_bytes())
    if not _replace_file(copy, label, document):
        _edit_graph(label, document)
        ET.ElementTree(document).write(source)


DIAGRAM_CONTROLS = (
    ("missing export", "missing diagram"),
    ("stale export", "stale SVG"),
    ("wrong title", "title must"),
    ("too many boxes", "box gate"),
    ("nested boxes", "nested=['nested']"),
    ("multiple pages", "exactly one page"),
    ("invalid XML", "invalid diagram XML"),
    ("unlisted diagram", "unlisted diagram"),
    ("empty rendering", "empty SVG rendering"),
    ("entity declaration", "entity declarations are not allowed"),
)


def _diagram_controls(base: Path) -> None:
    """Accept valid pairs regardless of mtimes and reject each diagram defect."""
    fixture = _diagram_fixture(base)
    errors = validate_diagrams(fixture)
    if errors:
        msg = f"positive diagram fixture rejected: {errors}"
        raise ValueError(msg)
    for path in fixture.iterdir():
        # Prove source-newer-than-export checkouts remain valid.
        timestamp = 200 if path.suffix == ".drawio" else 100
        os.utime(path, (timestamp, timestamp))
    if validate_diagrams(fixture):
        msg = "equal models must pass regardless of checkout mtimes"
        raise ValueError(msg)
    for label, expected in DIAGRAM_CONTROLS:
        copy = base / label.replace(" ", "-")
        shutil.copytree(fixture, copy)
        _break_diagram(copy, label)
        if not any(expected in error for error in validate_diagrams(copy)):
            msg = f"negative control did not detect {label}"
            raise ValueError(msg)


def self_test(scratch: Path) -> None:
    """Copy a known-valid fixture for each mutation; never mutate the library."""
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix="template-controls-", dir=scratch
    ) as directory:
        _content_controls(Path(directory))
        _diagram_controls(Path(directory))
    content_total = len(CONTENT_CONTROLS) + 1
    sys.stdout.write(
        "ok - valid copied fixture, specific metadata and verified storage "
        f"reference accepted; {content_total}/{content_total} content negative "
        "controls rejected (including disconnected gate keywords, incidental "
        "diagram type, generic triad and broken storage reference)\n"
        f"ok - {len(DIAGRAM_KINDS)} valid diagram pairs accepted independent of "
        f"mtimes; {len(DIAGRAM_CONTROLS)}/{len(DIAGRAM_CONTROLS)} diagram "
        "negative controls rejected\n"
    )


def package_resources(framework: Path) -> tuple[dict[str, Path], Path]:
    """Map each template's path below its skill's templates folder to the file.

    The key is the path relative to `skills/workflow-*/assets/templates/`. A key
    owned by two skills, or a symbolic link, is rejected.
    """
    resources: dict[str, Path] = {}
    for package in sorted((framework / "skills").glob("workflow-*")):
        base = package / "assets/templates"
        for path in sorted(base.rglob("*")):
            if path.is_symlink():
                msg = f"symlink resource location: {path}"
                raise ValueError(msg)
            if (
                not path.is_file()
                or path.suffix == ".drawio"
                or path.name.endswith(".drawio.svg")
                or path.name == ".DS_Store"
            ):
                continue
            key = path.relative_to(base).as_posix()
            if key in resources:
                msg = f"template owned by two skills: {key}"
                raise ValueError(msg)
            resources[key] = path
    diagram_readme = resources.get(DIAGRAM_README)
    expected = framework / "skills/workflow-diagrams/assets/templates" / DIAGRAM_README
    if diagram_readme != expected:
        msg = "diagram library must be owned by workflow-diagrams"
        raise ValueError(msg)
    return resources, diagram_readme.parent


class Options(argparse.Namespace):
    """Typed command-line options."""

    framework: Path
    schemas: Path
    content: Path
    self_test: bool
    scratch: Path | None


def main() -> int:
    """Run the independent library gate or isolated negative controls."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--framework", type=Path, default=ROOT / "opencode")
    parser.add_argument(
        "--schemas", type=Path, default=ROOT / "tests/template-schemas.tsv"
    )
    parser.add_argument(
        "--content", type=Path, default=ROOT / "tests/template-content.tsv"
    )
    parser.add_argument(
        "--self-test", action="store_true", help="run isolated validator controls only"
    )
    parser.add_argument(
        "--scratch", type=Path, help="owned scratch directory required for controls"
    )
    options = parser.parse_args(namespace=Options())
    try:
        if options.self_test:
            if options.scratch is None:
                parser.error(
                    "--self-test requires --scratch with an owned scratch directory"
                )
            self_test(options.scratch)
            return 0
        resources, diagram_directory = package_resources(options.framework)
        findings, count = validate(
            options.schemas,
            options.content,
            resources,
            rules=options.framework / "AGENTS.md",
            diagram_directory=diagram_directory,
        )
    except (OSError, ValueError, KeyError, TypeError, re.error) as error:
        sys.stderr.write(f"FAIL - template contracts: {error}\n")
        return 1
    if findings:
        sys.stderr.writelines(f"FAIL - {finding}\n" for finding in findings)
        sys.stderr.write(
            f"FAIL - {len(findings)} contract findings across {count} templates\n"
        )
        return 1
    sys.stdout.write(
        f"ok - {count} templates: exact inventory, semantic/artifact/gate/"
        "negative/diagram contracts, distinct bodies and substantive paragraphs\n"
        f"ok - {len(DIAGRAM_KINDS)} diagram pairs: exact inventory, one page, "
        "titles, box limits and source/embedded-SVG model equality (independent "
        "of checkout mtimes)\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
