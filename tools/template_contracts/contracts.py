# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Per-template contracts and the checks against copied or generic text.

TSV cells contain semicolon-separated required regular expressions;
alternatives use |. Matching ignores case, Markdown punctuation and
hyphenation. No heading names are prescribed.
"""

import itertools
import re

# Runtime import: an `if TYPE_CHECKING:` block would only add an equivalent
# mutant (`if not TYPE_CHECKING:`) to the mutation tier.
from collections.abc import Iterator  # noqa: TC003
from pathlib import Path
from typing import Optional, cast

from tools.common.ports import FileSystem
from tools.template_contracts.diagrams import BoxCounter, validate_diagrams
from tools.template_contracts.resources import DIAGRAM_README, read_manifest

# Limits of the content checks.
SHARED_INVARIANT_MAX_WORDS = 75
SUBSTANTIVE_MIN_WORDS = 24
TEMPLATE_MIN_WORDS = 35
REPEATED_PARAGRAPHS_LIMIT = 2
REPEATED_WORDS_LIMIT = 80
GENERIC_HEADERS = frozenset(
    (first, second)
    for first in ("field", "item", "aspect")
    for second in ("value", "detail", "details", "description")
)
METADATA_MIN_ROWS = 3
# Membership, not ==: a one-character string is a cached object in CPython,
# so an `is` mutant of `== "-"` would be equivalent.
NO_REQUIREMENT = frozenset({"-"})
SCHEMA_FIELDS = ["path", "artifacts", "gate", "negative", "diagram"]
CONTENT_FIELDS = ["path", "required-semantics"]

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


def normalize(text: str) -> str:
    """Normalize case, punctuation and whitespace for semantic matching."""
    return " ".join(re.sub(r"[^\w]+", " ", text.casefold()).split())


def body(text: str) -> str:
    """Remove headings before testing substantive body equality."""
    # A copied body must still fail after changing any title or heading.
    return "\n".join(
        line for line in text.splitlines() if not re.match(r"^\s*#{1,6}\s", line)
    )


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


def paragraphs(text: str) -> "list[str]":
    """Split only at the fixed, noncapturing paragraph boundary pattern."""
    # This literal has no capture groups, so no optional group can add None.
    return cast("list[str]", re.split(r"\n\s*\n", text))


def substantive_paragraphs(text: str) -> "set[str]":
    """Collect substantive non-invariant prose and table rows."""
    result = set()
    for paragraph in paragraphs(body(text)):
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
            for paragraph in paragraphs(text)
            if re.search(r"diagram|drawio", paragraph, re.IGNORECASE)
        ]
    return normalize("\n".join(sections))


def inherited_diagram_storage(fs: FileSystem, instructions: str, rules: Path) -> bool:
    """Verify an explicit reference to authoritative storage obligations."""
    # A verified authoritative reference is preferable to copying the same
    # source/export invariant into every document. Only these two obligations
    # may be inherited; model kinds and modeled content remain case-specific.
    reference = r"agents(?: md)?(?: section)? 8 4"
    if not re.search(reference, instructions) or not fs.is_file(rules):
        return False
    section = re.search(
        r"(?ms)^4\. \*\*Diagrams\*\*.*?(?=^\d+\. \*\*|\Z)",
        fs.read_text(rules, encoding="utf-8", newline=None),
    )
    return section is not None and all(
        term in normalize(section[0]).split()
        for term in ("source", "svg", "export", "embeds", "gate")
    )


def generic_tables(text: str) -> "Iterator[str]":
    """Yield generic boilerplate headers, preserving specific metadata tables."""
    for paragraph in paragraphs(text):
        rows = [
            line.strip()
            for line in paragraph.splitlines()
            if line.strip().startswith("|")
        ]
        if not rows:
            continue
        header = [normalize(cell) for cell in rows[0].strip("|").split("|")]
        keys = [normalize(row.strip("|").split("|")[0]) for row in rows[2:]]
        generic = tuple(header) in GENERIC_HEADERS
        # A closed set of real plan/session metadata is not a generic body form.
        metadata = len(keys) >= METADATA_MIN_ROWS and set(keys) <= METADATA_KEYS
        triad = {"decision", "required evidence", "failure handling"} <= set(keys)
        if triad or (generic and not metadata):
            yield rows[0]


def _gate_errors(name: str, text: str, contracts: "dict[str, str]") -> "list[str]":
    """Require one paragraph that binds a check to an expected result."""
    # The diagram README describes diagram verification as an operational
    # procedure; it does not define a new project's runtime gate.
    if not name.endswith(".md") or name == DIAGRAM_README:
        return []
    gate_patterns = contracts["gate"].split(";")
    blocks = [normalize(block) for block in paragraphs(text)]
    if any(
        all(re.search(pattern, block) for pattern in gate_patterns)
        and re.search(RUNNABLE_GATE, block)
        for block in blocks
    ):
        return []
    message = (
        f"{name}: no coherent gate block binds a check/command to an "
        "expected output, exit status or threshold"
    )
    return [message]


def contract_errors(
    fs: FileSystem, name: str, text: str, contracts: "dict[str, str]", rules: Path
) -> "list[str]":
    """Check one template's required words, gate block and diagram obligations."""
    errors = []
    normalized = normalize(re.sub(r"^\s*#\s+.*$", "", text, flags=re.MULTILINE))
    diagram_scope = diagram_instructions(text) if name != DIAGRAM_README else normalized
    inherited_storage = inherited_diagram_storage(fs, diagram_scope, rules)
    if name.endswith(".md") and len(normalized.split()) < TEMPLATE_MIN_WORDS:
        errors.append(
            f"{name}: template has fewer than {TEMPLATE_MIN_WORDS} body words; "
            "provide usable fields/instructions"
        )
    for field, patterns in contracts.items():
        if field == "path" or patterns in NO_REQUIREMENT:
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
    errors.extend(_gate_errors(name, text, contracts))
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


def duplication_errors(texts: "dict[str, str]") -> "list[str]":
    """Reject copied documents, copied bodies and repeated substantive prose."""
    errors = []
    full = {name: normalize(text) for name, text in texts.items()}
    bodies = {name: normalize(body(text)) for name, text in texts.items()}
    prose = {name: substantive_paragraphs(text) for name, text in texts.items()}
    for first, second in itertools.combinations(sorted(texts), 2):
        if full[first] == full[second]:
            errors.append(f"{second}: normalized full-body equality with {first}")
            continue
        if bodies[first] == bodies[second]:
            errors.append(
                f"{second}: copied body from {first} (headings/titles stripped)"
            )
            continue
        common = prose[first] & prose[second]
        words = sum(len(paragraph.split()) for paragraph in common)
        if len(common) >= REPEATED_PARAGRAPHS_LIMIT or words >= REPEATED_WORDS_LIMIT:
            sample = min(common)[:120]
            errors.append(
                f"{second}: repeats {len(common)} substantive paragraphs "
                f"({words} words) from {first}; first repeated text: {sample!r}"
            )
    return errors


def validate(  # noqa: PLR0913 - the library check's independent inputs
    fs: FileSystem,
    schemas_path: Path,
    content_path: Path,
    resources: "dict[str, Path]",
    *,
    rules: Path,
    diagram_directory: Optional[Path],  # noqa: FA100 - Python 3.9 runtime
    count_boxes: BoxCounter,
) -> "tuple[list[str], int]":
    """Check independent logical contracts without prescribing template headings.

    `diagram_directory` None skips the diagram library check.
    """
    schemas = read_manifest(fs, schemas_path, SCHEMA_FIELDS)
    contents = read_manifest(fs, content_path, CONTENT_FIELDS)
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
        name: fs.read_text(resources[name], encoding="utf-8", newline=None)
        for name in sorted(actual & schemas.keys() & contents.keys())
    }
    for name, text in texts.items():
        contracts = {**schemas[name], **contents[name]}
        errors.extend(contract_errors(fs, name, text, contracts, rules))
    errors.extend(duplication_errors(texts))
    if diagram_directory is not None:
        errors.extend(validate_diagrams(fs, diagram_directory, count_boxes))
    return errors, len(actual)
