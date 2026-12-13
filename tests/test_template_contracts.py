#!/usr/bin/env python3
"""Validate template contracts using Python's standard library only.

TSV cells contain semicolon-separated required regular expressions; alternatives
use |. Matching ignores case, Markdown punctuation, and hyphenation. No heading
names are prescribed. Add a contract deliberately when adding a template.
"""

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


ROOT = Path(__file__).resolve().parents[1]
DIAGRAM_KINDS = {
    "context": "Context", "product-tree": "Product tree", "architecture": "Architecture",
    "sequence": "Sequence", "state": "State", "data-model": "Data model",
    "flowchart": "Flowchart", "deployment": "Deployment", "class": "Class",
    "threat-model": "Threat model", "user-flow": "User flow", "wireframe": "Wireframe",
    "component-library": "Component library", "plan": "Plan",
}


def normalize(text):
    return " ".join(re.sub(r"[^\w]+", " ", text.casefold()).split())


def body(text):
    # A copied body must still fail after changing any title or heading.
    return "\n".join(line for line in text.splitlines()
                     if not re.match(r"^\s*#{1,6}\s", line))


def read_manifest(path, fields):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if reader.fieldnames != fields:
            raise ValueError(f"{path}: expected TSV columns {fields}, got {reader.fieldnames}")
        rows = {}
        for number, row in enumerate(reader, 2):
            name = row["path"]
            if not name or name.startswith("/") or ".." in Path(name).parts:
                raise ValueError(f"{path}:{number}: unsafe or empty template path {name!r}")
            if name in rows:
                raise ValueError(f"{path}:{number}: duplicate contract for {name}")
            if None in row or any(not value for value in row.values()):
                raise ValueError(f"{path}:{number}: every contract column must be populated")
            for key, value in row.items():
                if key != "path" and value != "-":
                    for pattern in value.split(";"):
                        if not pattern:
                            raise ValueError(f"{path}:{number}: empty {key} expression")
                        re.compile(pattern)
            rows[name] = row
        if not rows:
            raise ValueError(f"{path}: empty contract inventory")
        return rows


def shared_invariant(paragraph):
    """Exempt only short diagram-storage and test-accounting invariants.

    Whole documents are never exempt from equality checks. Long substantive
    paragraphs cannot hide behind one mention of a common invariant.
    """
    words = paragraph.split()
    if len(words) > 75:
        return False
    diagram = bool(re.match(r"(?:store|keep|save|copy) (?:each|the|both|every) (?:diagram )?source\b", paragraph))
    diagram = diagram and all(word in words for word in ("source", "svg", "export"))
    accounting = bool(re.match(r"(?:mutation )?score (?:is|equals|killed)\b", paragraph))
    accounting = accounting and all(word in words for word in ("killed", "timeout", "survived", "coverage"))
    return diagram or accounting


def substantive_paragraphs(text):
    result = set()
    for paragraph in re.split(r"\n\s*\n", body(text)):
        # Table rows are independent field specifications, not a prose paragraph.
        chunks = paragraph.splitlines() if paragraph.lstrip().startswith("|") else [paragraph]
        for chunk in chunks:
            normalized = normalize(chunk)
            if len(normalized.split()) >= 24 and not shared_invariant(normalized):
                result.add(normalized)
    return result


def diagram_instructions(text):
    """Read diagram sections, not an incidental model word elsewhere in prose."""
    sections = []
    active = False
    for line in text.splitlines():
        if re.match(r"^#{1,6}\s", line):
            active = bool(re.search(r"diagram|visual model|notation", line, re.I))
        if active:
            sections.append(line)
    if not sections:
        sections = [paragraph for paragraph in re.split(r"\n\s*\n", text)
                    if re.search(r"diagram|drawio", paragraph, re.I)]
    return normalize("\n".join(sections))


def inherited_diagram_storage(templates, instructions):
    # A verified authoritative reference is preferable to copying the same
    # source/export invariant into every document. Only these two obligations
    # may be inherited; model kinds and modeled content remain case-specific.
    reference = r"agents(?: md)?(?: section)? 8 4"
    if not re.search(reference, instructions):
        return False
    rules = templates.parent / "AGENTS.md"
    if not rules.is_file():
        return False
    section = re.search(r"(?ms)^4\. \*\*Diagrams\*\*.*?(?=^\d+\. \*\*|\Z)",
                        rules.read_text(encoding="utf-8"))
    return section is not None and all(term in normalize(section[0]).split()
                                       for term in ("source", "svg", "export", "embeds", "gate"))


def generic_tables(text):
    metadata_keys = {
        "objective", "repository", "session record", "worktree", "base commit",
        "plan file", "approval sidecar path", "authorization source", "scratch",
        "steps done total", "final gate", "integration", "open work", "phase",
        "progress", "current step", "last gate result", "changed paths", "plan path",
    }
    for paragraph in re.split(r"\n\s*\n", text):
        rows = [line.strip() for line in paragraph.splitlines() if line.strip().startswith("|")]
        if not rows:
            continue
        header = [normalize(cell) for cell in rows[0].strip("|").split("|")]
        keys = [normalize(row.strip("|").split("|")[0]) for row in rows[2:]]
        generic = (len(header) == 2 and header[0] in {"field", "item", "aspect"}
                   and header[1] in {"value", "detail", "details", "description"})
        # A closed set of real plan/session metadata is not a generic body form.
        metadata = len(keys) >= 3 and set(keys) <= metadata_keys
        triad = {"decision", "required evidence", "failure handling"} <= set(keys)
        if triad or (generic and not metadata):
            yield rows[0]


def graph_signature(element):
    # Exporters reorder attributes and change editor/page metadata. Compare the
    # actual cell tree, including labels, styles, geometry, links and edges.
    return (element.tag, tuple(sorted((key, html.unescape(html.unescape(value)))
                                     for key, value in element.attrib.items())),
            (element.text or "").strip(), tuple(graph_signature(child) for child in element))


def validate_diagrams(directory):
    errors = []
    expected = {f"{slug}{suffix}" for slug in DIAGRAM_KINDS
                for suffix in (".drawio", ".drawio.svg")}
    actual = {path.name for path in directory.iterdir()
              if path.name.endswith((".drawio", ".svg"))} if directory.is_dir() else set()
    for name in sorted(expected - actual):
        errors.append(f"designs/diagrams/{name}: missing diagram source/export pair member")
    for name in sorted(actual - expected):
        errors.append(f"designs/diagrams/{name}: unlisted diagram; declare its kind in DIAGRAM_KINDS")
    for slug, kind in DIAGRAM_KINDS.items():
        source = directory / f"{slug}.drawio"
        export = directory / f"{slug}.drawio.svg"
        if not source.is_file() or not export.is_file():
            continue
        try:
            document = ET.parse(source).getroot()
            pages = document.findall("./diagram")
            if document.tag != "mxfile" or len(pages) != 1:
                errors.append(f"{source}: diagram must have exactly one page")
                continue
            root = pages[0].find("./mxGraphModel/root")
            if root is None:
                errors.append(f"{source}: missing editable mxGraphModel/root")
                continue
            cells = {}
            for element in root:
                cell = element if element.tag == "mxCell" else element.find("mxCell")
                if cell is None:
                    errors.append(f"{source}: unexpected graph element {element.tag}")
                    continue
                identity = element.get("id", cell.get("id"))
                if identity is None or identity in cells:
                    errors.append(f"{source}: missing or duplicate cell id {identity!r}")
                cells[identity] = (cell.get("parent"), cell.get("style", ""),
                                   cell.get("vertex") == "1",
                                   html.unescape(html.unescape(element.get("value", cell.get("value", "")))))
            title = cells.get("title")
            if title is None or not title[1].startswith("text;") or title[3] != f"{kind}: <scope>":
                errors.append(f"{source}: title must be a text cell named 'title' with '{kind}: <scope>'")
            layers = {identity for identity, cell in cells.items() if cell[0] == "0"}
            boxes = [identity for identity, (parent, style, vertex, _) in cells.items()
                     if vertex and parent in layers and not style.startswith("text;")]
            nested = [identity for identity, (parent, _, vertex, _) in cells.items()
                      if vertex and parent not in layers and parent in cells and cells[parent][2]
                      and "shape=umlLifeline" not in cells[parent][1]
                      and not (cells[parent][1].startswith("swimlane;")
                               and "childLayout=stackLayout" in cells[parent][1])]
            if not 1 <= len(boxes) <= 15 or nested:
                errors.append(f"{source}: box gate failed: boxes={len(boxes)} (require 1..15), nested={nested}")
            svg = ET.parse(export).getroot()
            if svg.tag != "{http://www.w3.org/2000/svg}svg" or not svg.get("content"):
                errors.append(f"{export}: SVG export lacks embedded draw.io content")
                continue
            visible_tags = {"{http://www.w3.org/2000/svg}" + tag
                            for tag in ("path", "rect", "text", "image", "foreignObject")}
            if not any(element.tag in visible_tags for element in svg.iter()):
                errors.append(f"{export}: empty SVG rendering; export visible diagram content")
            embedded = ET.fromstring(svg.get("content"))
            embedded_pages = embedded.findall("./diagram")
            embedded_root = embedded.find("./diagram/mxGraphModel/root")
            if len(embedded_pages) != 1 or embedded_root is None:
                errors.append(f"{export}: embedded diagram must have one editable page")
            elif graph_signature(root) != graph_signature(embedded_root):
                errors.append(f"{export}: stale SVG embedded model differs from source; re-export {source}")
            # mtimes are deliberately irrelevant: a git checkout can assign the
            # same timestamp to both files or write the source after the export.
        except (ET.ParseError, OSError) as error:
            errors.append(f"{source} / {export}: invalid diagram XML: {error}")
    return errors


def validate(templates, schemas_path, content_path, diagrams=True):
    schemas = read_manifest(schemas_path, ["path", "artifacts", "gate", "negative", "diagram"])
    contents = read_manifest(content_path, ["path", "required-semantics"])
    errors = []
    actual = {p.relative_to(templates).as_posix() for p in templates.rglob("*")
              if p.is_file() and p.suffix != ".drawio" and not p.name.endswith(".drawio.svg")
              and p.name != ".DS_Store"}
    for label, inventory in (("schema", schemas), ("semantic", contents)):
        for name in sorted(actual - inventory.keys()):
            errors.append(f"{name}: unlisted file; add an independent {label} contract")
        for name in sorted(inventory.keys() - actual):
            errors.append(f"{name}: missing template required by {label} inventory")
    texts = {}
    normalized_texts = {}
    normalized_bodies = {}
    for name in sorted(actual & schemas.keys() & contents.keys()):
        text = (templates / name).read_text(encoding="utf-8")
        texts[name] = text
        normalized_texts[name] = normalize(text)
        normalized_bodies[name] = normalize(body(text))
        normalized = normalize(re.sub(r"^\s*#\s+.*$", "", text, flags=re.M))
        diagram_scope = diagram_instructions(text) if name != "designs/diagrams/README.md" else normalized
        inherited_storage = inherited_diagram_storage(templates, diagram_scope)
        if name.endswith(".md") and len(normalized.split()) < 35:
            errors.append(f"{name}: template has fewer than 35 body words; provide usable fields/instructions")
        contracts = {**schemas[name], **contents[name]}
        for field, patterns in contracts.items():
            if field == "path" or patterns == "-":
                continue
            for pattern in patterns.split(";"):
                scope = diagram_scope if field == "diagram" else normalized
                inherited = field == "diagram" and pattern in {"source", "svg"} and inherited_storage
                if not inherited and not re.search(pattern, scope):
                    errors.append(f"{name}: missing {field} requirement /{pattern}/")
        if name.endswith(".md"):
            gate_patterns = schemas[name]["gate"].split(";")
            blocks = [normalize(block) for block in re.split(r"\n\s*\n", text)]
            runnable_gate = r"(?:command|invocation|validator|runner|verifier|test).{0,360}(?:exit|output|expected|pass|threshold|count)|(?:expected|pass|threshold).{0,220}(?:command|invocation|verifier)"
            if not any(all(re.search(pattern, block) for pattern in gate_patterns)
                       and re.search(runnable_gate, block) for block in blocks):
                # README describes diagram verification as an operational
                # procedure; it does not define a new project's runtime gate.
                if name != "designs/diagrams/README.md":
                    errors.append(f"{name}: no coherent gate block binds a check/command to an expected output, exit status or threshold")
        for pattern in (
            r"\*\*(?:Decision|Required evidence|Failure handling):\*\*\s*<(?:decision|evidence|handling)>",
            r"(?i)fill (?:in|out) (?:the|this) (?:table|section) (?:as appropriate|with relevant information)",
        ):
            if re.search(pattern, text):
                errors.append(f"{name}: generic filler/table boilerplate /{pattern}/; use case-specific fields")
        for header in generic_tables(text):
            errors.append(f"{name}: generic filler/table boilerplate {header!r}; use case-specific fields (specific plan/session metadata is permitted)")
    paragraphs = {name: substantive_paragraphs(text) for name, text in texts.items()}
    for first, second in itertools.combinations(sorted(texts), 2):
        if normalized_texts[first] == normalized_texts[second]:
            errors.append(f"{second}: normalized full-body equality with {first}")
        elif normalized_bodies[first] == normalized_bodies[second]:
            errors.append(f"{second}: copied body from {first} (headings/titles stripped)")
        else:
            common = paragraphs[first] & paragraphs[second]
            words = sum(len(paragraph.split()) for paragraph in common)
            if len(common) >= 2 or words >= 80:
                sample = min(common)[:120]
                errors.append(f"{second}: repeats {len(common)} substantive paragraphs ({words} words) "
                              f"from {first}; first repeated text: {sample!r}")
    if diagrams:
        errors.extend(validate_diagrams(templates / "designs/diagrams"))
    return errors, len(actual)


def self_test(scratch):
    """Copy a known-valid fixture for each mutation; never mutate the library."""
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="template-controls-", dir=scratch) as directory:
        base = Path(directory)
        fixture = base / "positive"
        templates = fixture / "templates"
        templates.mkdir(parents=True)
        (fixture / "schemas.tsv").write_text(
            "path\tartifacts\tgate\tnegative\tdiagram\n"
            "alpha.md\toutput ledger\tverification command;expected result\tinvalid input\tflowchart.{0,70}consensus;source;svg\n"
            "beta.md\trecovery record\tcheck command;pass criterion\tdenied access\tstate;source;svg\n",
            encoding="utf-8")
        (fixture / "content.tsv").write_text(
            "path\trequired-semantics\nalpha.md\tquorum;replica;consensus\nbeta.md\tarchive;restore;retention\n",
            encoding="utf-8")
        (templates / "alpha.md").write_text(
            "# Consensus design\n\nQuorum, replica and consensus fields identify participating nodes, "
            "their vote weights and the minimum agreement needed before accepting an operation.\n\n"
            "Output ledger records the selected leader and committed term for each participant.\n\n"
            "Verification command: <command>. Expected result: <exit status and assertion>.\n\n"
            "Invalid input: <rejection and preserved state>.\n\n"
            "## Diagram contract\n\nFlowchart consensus source and SVG: <paths>.\n\n"
            "## Metadata\n\n| Field | Value |\n| --- | --- |\n"
            "| Objective | <result> |\n| Repository | <path> |\n| Scratch | <path> |\n",
            encoding="utf-8")
        (templates / "beta.md").write_text(
            "# Archive recovery\n\nArchive, restore and retention fields describe the backup schedule, "
            "recovery destination, historical versions and expiry policy for protected customer records.\n\n"
            "Recovery record links the selected snapshot to the recovered dataset and its reconciliation totals.\n\n"
            "Check command: <command>. Pass criterion: <exit status and observed checksum>.\n\n"
            "Denied access: <safe refusal>. State diagram source and SVG: <paths>.\n",
            encoding="utf-8")

        def check(path):
            return validate(path / "templates", path / "schemas.tsv", path / "content.tsv", diagrams=False)[0]

        errors = check(fixture)
        if errors:
            raise ValueError(f"positive fixture rejected: {errors}")
        mutations = {
            "missing gate": ("verification command", "Verification command: <command>. Expected result: <exit status and assertion>."),
            "missing semantic field": ("quorum", "Quorum, "),
        }
        for label, (diagnostic, remove) in mutations.items():
            copy = base / label.replace(" ", "-")
            shutil.copytree(fixture, copy)
            path = copy / "templates/alpha.md"
            path.write_text(path.read_text(encoding="utf-8").replace(remove, ""), encoding="utf-8")
            if not any(diagnostic in error for error in check(copy)):
                raise ValueError(f"negative control did not detect {label}")
        for label, expected in (("copied body", "headings/titles stripped"),
                                ("full copy", "full-body equality"),
                                ("unlisted file", "unlisted file"),
                                ("filler table", "generic filler"),
                                ("repeated paragraphs", "substantive paragraphs"),
                                ("disconnected gate keywords", "no coherent gate block"),
                                ("incidental diagram type", "missing diagram requirement"),
                                ("generic triad", "generic filler")):
            copy = base / label.replace(" ", "-")
            shutil.copytree(fixture, copy)
            alpha = copy / "templates/alpha.md"
            beta = copy / "templates/beta.md"
            if label == "copied body":
                beta.write_text("# Different title\n" + body(alpha.read_text(encoding="utf-8")), encoding="utf-8")
            elif label == "full copy":
                shutil.copyfile(alpha, beta)
            elif label == "unlisted file":
                shutil.copyfile(alpha, copy / "templates/unlisted.md")
            elif label == "filler table":
                with alpha.open("a", encoding="utf-8") as stream:
                    stream.write("\n| Field | Value |\n| --- | --- |\n")
            elif label == "disconnected gate keywords":
                alpha.write_text(alpha.read_text(encoding="utf-8").replace(
                    "Verification command: <command>. Expected result:",
                    "Verification command: <command>.\n\nExpected result:"), encoding="utf-8")
            elif label == "incidental diagram type":
                alpha.write_text(alpha.read_text(encoding="utf-8").replace(
                    "Flowchart consensus source", "Wireframe consensus source")
                    + "\nFlowchart consensus outside the diagram contract.\n", encoding="utf-8")
            elif label == "generic triad":
                with alpha.open("a", encoding="utf-8") as stream:
                    stream.write("\n| Item | Description |\n| --- | --- |\n"
                                 "| Decision | <value> |\n| Required evidence | <value> |\n"
                                 "| Failure handling | <value> |\n")
            else:
                paragraphs = ("\n\n" + " ".join(f"substantive{n}" for n in range(30))
                              + "\n\n" + " ".join(f"different{n}" for n in range(30)))
                for path in (alpha, beta):
                    with path.open("a", encoding="utf-8") as stream:
                        stream.write(paragraphs)
            if not any(expected in error for error in check(copy)):
                raise ValueError(f"negative control did not detect {label}")
        reference = base / "reference"
        shutil.copytree(fixture, reference)
        rules = reference / "AGENTS.md"
        rules.write_text("4. **Diagrams**\nsource SVG export embeds gate\n5. **Review**\n", encoding="utf-8")
        alpha = reference / "templates/alpha.md"
        alpha.write_text(alpha.read_text(encoding="utf-8").replace(
            "Flowchart consensus source and SVG: <paths>.",
            "Flowchart consensus. Apply AGENTS.md section 8.4 storage and export obligations."), encoding="utf-8")
        if check(reference):
            raise ValueError(f"verified diagram-storage reference rejected: {check(reference)}")
        rules.write_text("4. **Diagrams**\nsource export embeds gate\n5. **Review**\n", encoding="utf-8")
        if not any("missing diagram requirement /svg/" in error for error in check(reference)):
            raise ValueError("broken authoritative diagram-storage reference was accepted")
        diagram_fixture = base / "diagram-positive"
        diagram_fixture.mkdir()
        for slug, kind in DIAGRAM_KINDS.items():
            document = ET.Element("mxfile")
            page = ET.SubElement(document, "diagram", id="one")
            model = ET.SubElement(page, "mxGraphModel")
            root = ET.SubElement(model, "root")
            ET.SubElement(root, "mxCell", id="0")
            ET.SubElement(root, "mxCell", id="1", parent="0")
            ET.SubElement(root, "mxCell", id="title", parent="1", vertex="1",
                          style="text;", value=f"{kind}: <scope>")
            ET.SubElement(root, "mxCell", id="box", parent="1", vertex="1", value="Example")
            source = diagram_fixture / f"{slug}.drawio"
            ET.ElementTree(document).write(source, encoding="utf-8")
            svg = ET.Element("{http://www.w3.org/2000/svg}svg", content=ET.tostring(document, encoding="unicode"))
            ET.SubElement(svg, "{http://www.w3.org/2000/svg}rect", width="100", height="100")
            ET.ElementTree(svg).write(diagram_fixture / f"{slug}.drawio.svg", encoding="utf-8")
        diagram_errors = validate_diagrams(diagram_fixture)
        if diagram_errors:
            raise ValueError(f"positive diagram fixture rejected: {diagram_errors}")
        for path in diagram_fixture.iterdir():
            # Prove source-newer-than-export checkouts remain valid.
            timestamp = 200 if path.suffix == ".drawio" else 100
            os.utime(path, (timestamp, timestamp))
        if validate_diagrams(diagram_fixture):
            raise ValueError("equal models must pass regardless of checkout mtimes")
        for label, expected in (("missing export", "missing diagram"),
                                ("stale export", "stale SVG"),
                                ("wrong title", "title must"),
                                ("too many boxes", "box gate"),
                                ("nested boxes", "nested=['nested']"),
                                ("multiple pages", "exactly one page"),
                                ("invalid XML", "invalid diagram XML"),
                                ("unlisted diagram", "unlisted diagram"),
                                ("empty rendering", "empty SVG rendering")):
            copy = base / label.replace(" ", "-")
            shutil.copytree(diagram_fixture, copy)
            source = copy / "context.drawio"
            document = ET.parse(source)
            root = document.getroot().find("./diagram/mxGraphModel/root")
            if label == "missing export":
                (copy / "context.drawio.svg").unlink()
            elif label == "stale export":
                root.find("./mxCell[@id='box']").set("value", "New source")
                document.write(source)
            elif label == "wrong title":
                root.find("./mxCell[@id='title']").set("value", "Wrong: <scope>")
                document.write(source)
            elif label == "too many boxes":
                for number in range(15):
                    ET.SubElement(root, "mxCell", id=f"extra{number}", vertex="1", parent="1")
                document.write(source)
            elif label == "nested boxes":
                ET.SubElement(root, "mxCell", id="nested", vertex="1", parent="box")
                document.write(source)
            elif label == "multiple pages":
                ET.SubElement(document.getroot(), "diagram", id="two")
                document.write(source)
            elif label == "invalid XML":
                source.write_text("<invalid", encoding="utf-8")
            elif label == "empty rendering":
                export = copy / "context.drawio.svg"
                svg = ET.parse(export)
                svg.getroot().clear()
                svg.getroot().set("content", ET.tostring(document.getroot(), encoding="unicode"))
                svg.write(export)
            else:
                shutil.copyfile(source, copy / "extra.drawio")
            if not any(expected in error for error in validate_diagrams(copy)):
                raise ValueError(f"negative control did not detect {label}")
    print("ok - valid copied fixture, specific metadata and verified storage reference accepted; "
          "11/11 content negative controls rejected (including disconnected gate keywords, "
          "incidental diagram type, generic triad and broken storage reference)")
    print(f"ok - {len(DIAGRAM_KINDS)} valid diagram pairs accepted independent of mtimes; "
          "9/9 diagram negative controls rejected")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--templates", type=Path, default=ROOT / "opencode/templates")
    parser.add_argument("--schemas", type=Path, default=ROOT / "tests/template-schemas.tsv")
    parser.add_argument("--content", type=Path, default=ROOT / "tests/template-content.tsv")
    parser.add_argument("--self-test", action="store_true", help="run isolated validator controls only")
    parser.add_argument("--scratch", type=Path, help="owned scratch directory required for controls")
    args = parser.parse_args()
    try:
        if args.self_test:
            if args.scratch is None:
                parser.error("--self-test requires --scratch with an owned scratch directory")
            self_test(args.scratch)
            return 0
        errors, count = validate(args.templates, args.schemas, args.content)
    except (OSError, ValueError, re.error) as error:
        print(f"FAIL - template contracts: {error}", file=sys.stderr)
        return 1
    for error in errors:
        print(f"FAIL - {error}", file=sys.stderr)
    if errors:
        print(f"FAIL - {len(errors)} contract findings across {count} templates", file=sys.stderr)
        return 1
    print(f"ok - {count} templates: exact inventory, semantic/artifact/gate/negative/diagram "
          "contracts, distinct bodies and substantive paragraphs")
    print(f"ok - {len(DIAGRAM_KINDS)} diagram pairs: exact inventory, one page, titles, "
          "box limits and source/embedded-SVG model equality (independent of checkout mtimes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
