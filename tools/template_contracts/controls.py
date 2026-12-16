# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Isolated self-test controls: every case copies a valid fixture and breaks it."""

import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path

from tools.common.ports import Console, FileSystem
from tools.template_contracts.contracts import SUBSTANTIVE_MIN_WORDS, body, validate
from tools.template_contracts.diagrams import (
    DIAGRAM_KINDS,
    SVG,
    BoxCounter,
    parse_xml,
    validate_diagrams,
)
from tools.template_contracts.resources import directory_resources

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
TOO_MANY_BOXES = 15
Change = Callable[[FileSystem, Path], None]


def _read(fs: FileSystem, path: Path) -> str:
    return fs.read_text(path, encoding="utf-8", newline=None)


def _replace(fs: FileSystem, path: Path, old: str, new: str, suffix: str = "") -> None:
    """Replace text in a fixture file and optionally append a suffix."""
    fs.write_text(path, _read(fs, path).replace(old, new) + suffix)


def _append(fs: FileSystem, path: Path, text: str) -> None:
    """Append text to a fixture file."""
    fs.write_text(path, _read(fs, path) + text)


def _copied_body(fs: FileSystem, copy: Path) -> None:
    alpha = _read(fs, copy / "templates/alpha.md")
    fs.write_text(copy / "templates/beta.md", "# Different title\n" + body(alpha))


def _full_copy(fs: FileSystem, copy: Path) -> None:
    fs.copyfile(copy / "templates/alpha.md", copy / "templates/beta.md")


def _unlisted_file(fs: FileSystem, copy: Path) -> None:
    fs.copyfile(copy / "templates/alpha.md", copy / "templates/unlisted.md")


def _filler_table(fs: FileSystem, copy: Path) -> None:
    _append(fs, copy / "templates/alpha.md", "\n| Field | Value |\n| --- | --- |\n")


def _repeated_paragraphs(fs: FileSystem, copy: Path) -> None:
    text = (
        "\n\n"
        + " ".join(f"substantive{n}" for n in range(SUBSTANTIVE_MIN_WORDS))
        + "\n\n"
        + " ".join(f"different{n}" for n in range(SUBSTANTIVE_MIN_WORDS))
    )
    for name in ("alpha.md", "beta.md"):
        _append(fs, copy / "templates" / name, text)


def _disconnected_gate(fs: FileSystem, copy: Path) -> None:
    _replace(
        fs,
        copy / "templates/alpha.md",
        "Verification command: <command>. Expected result:",
        "Verification command: <command>.\n\nExpected result:",
    )


def _incidental_diagram(fs: FileSystem, copy: Path) -> None:
    _replace(
        fs,
        copy / "templates/alpha.md",
        "Flowchart consensus source",
        "Wireframe consensus source",
        "\nFlowchart consensus outside the diagram contract.\n",
    )


def _generic_triad(fs: FileSystem, copy: Path) -> None:
    _append(
        fs,
        copy / "templates/alpha.md",
        "\n| Item | Description |\n| --- | --- |\n"
        "| Decision | <value> |\n| Required evidence | <value> |\n"
        "| Failure handling | <value> |\n",
    )


def _missing_gate(fs: FileSystem, copy: Path) -> None:
    _replace(
        fs,
        copy / "templates/alpha.md",
        "Verification command: <command>. Expected result: <exit status and "
        "assertion>.",
        "",
    )


def _missing_semantic(fs: FileSystem, copy: Path) -> None:
    _replace(fs, copy / "templates/alpha.md", "Quorum, ", "")


CONTENT_CONTROLS: "tuple[tuple[str, str, Change], ...]" = (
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


def _check_fixture(fs: FileSystem, path: Path, count_boxes: BoxCounter) -> "list[str]":
    """Run the content contracts over one copied fixture without diagrams."""
    return validate(
        fs,
        path / "schemas.tsv",
        path / "content.tsv",
        directory_resources(fs, path / "templates"),
        rules=path / "AGENTS.md",
        diagram_directory=None,
        count_boxes=count_boxes,
    )[0]


def _content_fixture(fs: FileSystem, base: Path) -> Path:
    """Write the known-valid two-template fixture."""
    fixture = base / "positive"
    templates = fixture / "templates"
    fs.mkdir(templates, parents=True)
    fs.write_text(fixture / "schemas.tsv", SCHEMAS)
    fs.write_text(fixture / "content.tsv", CONTENT)
    fs.write_text(templates / "alpha.md", ALPHA)
    fs.write_text(templates / "beta.md", BETA)
    return fixture


def _require(condition: bool, message: str) -> None:  # noqa: FBT001 - a predicate
    if not condition:
        raise ValueError(message)


def _copy(fs: FileSystem, fixture: Path, copy: Path) -> None:
    fs.copytree(fixture, copy, symlinks=False, dirs_exist_ok=False)


def _content_controls(fs: FileSystem, base: Path, count_boxes: BoxCounter) -> None:
    """Accept the valid fixture and reject each content defect."""
    fixture = _content_fixture(fs, base)
    errors = _check_fixture(fs, fixture, count_boxes)
    _require(not errors, f"positive fixture rejected: {errors}")
    for label, expected, change in CONTENT_CONTROLS:
        copy = base / label.replace(" ", "-")
        _copy(fs, fixture, copy)
        change(fs, copy)
        found = _check_fixture(fs, copy, count_boxes)
        _require(
            any(expected in error for error in found),
            f"negative control did not detect {label}",
        )
    reference = base / "reference"
    _copy(fs, fixture, reference)
    rules = reference / "AGENTS.md"
    fs.write_text(
        rules, "4. **Diagrams**\nsource SVG export embeds gate\n5. **Review**\n"
    )
    _replace(
        fs,
        reference / "templates/alpha.md",
        "Flowchart consensus source and SVG: <paths>.",
        "Flowchart consensus. Apply AGENTS.md section 8.4 storage and export "
        "obligations.",
    )
    errors = _check_fixture(fs, reference, count_boxes)
    _require(not errors, f"verified diagram-storage reference rejected: {errors}")
    fs.write_text(rules, "4. **Diagrams**\nsource export embeds gate\n5. **Review**\n")
    _require(
        any(
            "missing diagram requirement /svg/" in error
            for error in _check_fixture(fs, reference, count_boxes)
        ),
        "broken authoritative diagram-storage reference was accepted",
    )


def _diagram_fixture(fs: FileSystem, base: Path, library: Path) -> Path:
    """Copy the 14 template pairs of the diagram library."""
    fixture = base / "diagram-positive"
    fs.mkdir(fixture)
    for slug in DIAGRAM_KINDS:
        for suffix in (".drawio.svg", ".drawio"):
            fs.copyfile(library / f"{slug}{suffix}", fixture / f"{slug}{suffix}")
    return fixture


def _graph_root(document: ET.Element) -> ET.Element:
    """Return the editable root of a fixture diagram."""
    root = document.find("./diagram/mxGraphModel/root")
    if root is None:
        msg = "fixture diagram lacks mxGraphModel/root"
        raise ValueError(msg)
    return root


def _cell(document: ET.Element, identity: str) -> ET.Element:
    """Return one cell or wrapper of the page by id."""
    cell = _graph_root(document).find(f"./*[@id='{identity}']")
    if cell is None:
        msg = f"fixture diagram lacks cell {identity}"
        raise ValueError(msg)
    return cell


def _write(fs: FileSystem, path: Path, document: ET.Element) -> None:
    fs.write_text(path, ET.tostring(document, encoding="unicode"))


def _edit_source(
    fs: FileSystem, copy: Path, edit: "Callable[[ET.Element], object]"
) -> None:
    """Apply one edit to the parsed context source and write it back."""
    source = copy / "context.drawio"
    document = parse_xml(fs.read_bytes(source))
    edit(document)
    _write(fs, source, document)


def _missing_export(fs: FileSystem, copy: Path) -> None:
    fs.unlink(copy / "context.drawio.svg")


def _stale_export(fs: FileSystem, copy: Path) -> None:
    _edit_source(fs, copy, lambda d: _cell(d, "legend").set("value", "New source"))


def _wrong_title(fs: FileSystem, copy: Path) -> None:
    _edit_source(fs, copy, lambda d: _cell(d, "title").set("value", "Wrong: {scope}"))


def _add_boxes(document: ET.Element) -> None:
    for number in range(TOO_MANY_BOXES):
        extra = {"id": f"extra{number}", "vertex": "1", "parent": "1"}
        ET.SubElement(_graph_root(document), "mxCell", extra)


def _too_many_boxes(fs: FileSystem, copy: Path) -> None:
    _edit_source(fs, copy, _add_boxes)


def _nest_box(document: ET.Element) -> None:
    nested = {"id": "nested", "vertex": "1", "parent": "system"}
    ET.SubElement(_graph_root(document), "mxCell", nested)


def _nested_boxes(fs: FileSystem, copy: Path) -> None:
    _edit_source(fs, copy, _nest_box)


def _multiple_pages(fs: FileSystem, copy: Path) -> None:
    _edit_source(fs, copy, lambda d: ET.SubElement(d, "diagram", {"id": "two"}))


def _invalid_xml(fs: FileSystem, copy: Path) -> None:
    fs.write_text(copy / "context.drawio", "<invalid")


def _unlisted_diagram(fs: FileSystem, copy: Path) -> None:
    fs.copyfile(copy / "context.drawio", copy / "extra.drawio")


def _empty_rendering(fs: FileSystem, copy: Path) -> None:
    content = _read(fs, copy / "context.drawio")
    _write(
        fs, copy / "context.drawio.svg", ET.Element(SVG + "svg", {"content": content})
    )


def _entity_declaration(fs: FileSystem, copy: Path) -> None:
    source = copy / "context.drawio"
    bomb = '<!DOCTYPE mxfile [<!ENTITY a "aaaa">]>\n'
    fs.write_text(source, bomb + _read(fs, source))


DIAGRAM_CONTROLS: "tuple[tuple[str, str, Change], ...]" = (
    ("missing export", "missing diagram", _missing_export),
    ("stale export", "stale SVG", _stale_export),
    ("wrong title", "title must", _wrong_title),
    ("too many boxes", "box gate", _too_many_boxes),
    ("nested boxes", "nested=['nested']", _nested_boxes),
    ("multiple pages", "exactly one page", _multiple_pages),
    ("invalid XML", "invalid diagram XML", _invalid_xml),
    ("unlisted diagram", "unlisted diagram", _unlisted_diagram),
    ("empty rendering", "empty SVG rendering", _empty_rendering),
    ("entity declaration", "entity declarations are not allowed", _entity_declaration),
)


def _diagram_controls(
    fs: FileSystem, base: Path, count_boxes: BoxCounter, library: Path
) -> None:
    """Accept valid pairs regardless of write order and reject each defect."""
    # The fixture copies each export before its source, so no source is older
    # than its export: a checkout order that an mtime check would reject.
    fixture = _diagram_fixture(fs, base, library)
    errors = validate_diagrams(fs, fixture, count_boxes)
    _require(not errors, f"positive diagram fixture rejected: {errors}")
    for label, expected, change in DIAGRAM_CONTROLS:
        copy = base / label.replace(" ", "-")
        _copy(fs, fixture, copy)
        change(fs, copy)
        _require(
            any(
                expected in error for error in validate_diagrams(fs, copy, count_boxes)
            ),
            f"negative control did not detect {label}",
        )


def self_test(
    fs: FileSystem,
    console: Console,
    scratch: Path,
    count_boxes: BoxCounter,
    library: Path,
) -> None:
    """Copy a known-valid fixture for each control; never change the library."""
    fs.mkdir(scratch, parents=True, exist_ok=True)
    with fs.temporary_directory("template-controls-", scratch) as directory:
        _content_controls(fs, directory, count_boxes)
        _diagram_controls(fs, directory, count_boxes, library)
    content_total = len((*CONTENT_CONTROLS, "broken storage reference"))
    console.out(
        "ok - valid copied fixture, specific metadata and verified storage "
        f"reference accepted; {content_total}/{content_total} content negative "
        "controls rejected (including disconnected gate keywords, incidental "
        "diagram type, generic triad and broken storage reference)\n"
        f"ok - {len(DIAGRAM_KINDS)} valid diagram pairs accepted independent of "
        f"mtimes; {len(DIAGRAM_CONTROLS)}/{len(DIAGRAM_CONTROLS)} diagram "
        "negative controls rejected\n"
    )
