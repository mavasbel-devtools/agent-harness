# ruff: noqa: CPY001
"""One check per defect class of the consistency audit, (a) to (j).

Each check takes the whole corpus and returns findings of the form
`({letter}) {path}:{line}: {message}`.
"""

from __future__ import annotations

import csv
import io
import posixpath
import re
from typing import Callable, NamedTuple, cast

from tools.consistency.headings import (
    heading_levels,
    headings,
    normalize,
    numbered_sections,
    prose_lines,
    resolve,
)

AGENTS = "opencode/AGENTS.md"
MATRIX = "opencode/skills/workflow-planning/assets/templates/plans/selection-matrix.md"
STALE_TERMS = (
    "plan agent",
    "build agent",
    "Plan-mode",
    "current planner",
    "{config}/managed",
    "drawio-design",
    "catalog.json",
    "validate_artifacts",
)
SKELETON = ("when to use", "inputs", "steps", "gate", "stop and recovery", "outputs")
SKELETON_TEXT = "When to use, Inputs, Steps, …, Gate, Stop and recovery, Outputs"
EMPTY_CELLS = ("", "-", "—")

_QUOTED = re.compile(r"(skill\s+)?`([^`\s]+)`\s+\"([^\"]+)\"")
_NAMED = re.compile(
    r"(?:`([^`\s]+)`\s+)?section\s+(?:\"([^\"]+)\"|\*\*([^*]+)\*\*)", re.IGNORECASE
)
_NUMBERED = re.compile(
    r"(?<![\w.])(?:sections?|rule|AGENTS(?:\.md)?)\s+(\d+(?:\.\d+)?)(?!\.?\d)",
    re.IGNORECASE,
)
_ANGLE = re.compile(r"<(?![a-z]+://)([A-Za-z][^<>]*)>")
_GHERKIN_OPEN = re.compile(r"\s*(```|~~~)\s*gherkin\s*$")
_FENCE_CLOSE = re.compile(r"\s*(```|~~~)\s*$")
_PLACEHOLDER = re.compile(r"[{<]")
_LINK = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_CODE_SPAN = re.compile(r"`[^`]*`")
_BACKTICKED = re.compile(r"`([^`]+)`")
_PIPE = re.compile(r"(?<!\\)\|")
_BULLET_TERM = re.compile(r"\s*[-*]\s+\*\*(.+?)\*\*")
_SKILL_FILE = re.compile(r"opencode/skills/([^/]+)/SKILL\.md")


class Corpus(NamedTuple):
    """Everything the checks read."""

    documents: dict[str, str]  # checked document path -> text
    paths: frozenset[str]  # every tracked path, for link and matrix targets
    terms: tuple[tuple[str, str], ...]  # (variant, preferred term)


Check = Callable[[Corpus], "list[str]"]


def parse_terms(text: str) -> tuple[tuple[str, str], ...]:
    """Read `variant<TAB>preferred` rows; raise ValueError when malformed."""
    rows = list(csv.reader(io.StringIO(text), delimiter="\t", quoting=csv.QUOTE_NONE))
    if not rows or rows[0] != ["variant", "preferred"]:
        msg = "consistency terms: the header must be 'variant<TAB>preferred'"
        raise ValueError(msg)
    for number, row in enumerate(rows[1:], 2):
        if [bool(cell) for cell in row] != [True, True]:
            msg = f"consistency terms: line {number}: expected two non-empty fields"
            raise ValueError(msg)
    return tuple((row[0], row[1]) for row in rows[1:])


def _group(match: re.Match[str], index: int) -> str:
    return cast("str", match[index] or "")


def _finding(letter: str, path: str, line: int, message: str) -> str:
    return f"({letter}) {path}:{line}: {message}"


def _markdown(corpus: Corpus) -> list[tuple[str, str]]:
    return [(path, text) for path, text in _all(corpus) if path.endswith(".md")]


def _all(corpus: Corpus) -> list[tuple[str, str]]:
    return [(path, corpus.documents[path]) for path in sorted(corpus.documents)]


def _word(term: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![\w-]){re.escape(term)}(?![\w-])", re.IGNORECASE)


def _backticked(text: str) -> list[str]:
    return cast("list[str]", _BACKTICKED.findall(text))


def _skills(paths: frozenset[str]) -> set[str]:
    return {_group(match, 1) for match in map(_SKILL_FILE.fullmatch, paths) if match}


def _targets(token: str, corpus: Corpus) -> list[str]:
    """Return the documents a backticked file or skill name stands for."""
    if not token.endswith(".md"):
        return [f"opencode/skills/{token}/SKILL.md"]
    if token in corpus.documents:
        return [token]
    return [path for path in sorted(corpus.documents) if path.endswith("/" + token)]


def _references(path: str, line: str, corpus: Corpus) -> list[tuple[str, list[str]]]:
    """Return each (title, candidate documents) a line refers to by name."""
    references: list[tuple[str, list[str]]] = []
    skills = _skills(corpus.paths)
    for match in _QUOTED.finditer(line):
        token = _group(match, 2)
        if match[1] or token in skills or token.endswith(".md"):
            references.append((_group(match, 3), _targets(token, corpus)))
    for match in _NAMED.finditer(line):
        token = _group(match, 1)
        targets = _targets(token, corpus) if token else [path]
        references.append((_group(match, 2) or _group(match, 3), targets))
    return references


def check_section_references(corpus: Corpus) -> list[str]:
    """Check (a): every named section reference resolves to a heading."""
    index = {path: headings(text) for path, text in _markdown(corpus)}
    sections = numbered_sections(corpus.documents.get(AGENTS, ""))
    findings: list[str] = []
    for path, text in _all(corpus):
        for number, line in prose_lines(text):
            findings.extend(
                _finding("a", path, number, f'"{title}" is no heading of {targets}')
                for title, targets in _references(path, line, corpus)
                if not any(resolve(f"{target}#{title}", index) for target in targets)
            )
            findings.extend(
                _finding("a", path, number, f"{AGENTS} has no section {match[1]}")
                for match in _NUMBERED.finditer(line)
                if match[1] not in sections
            )
    return findings


def check_stale_terms(corpus: Corpus) -> list[str]:
    """Check (b): no document uses a term of the stale-terms denylist."""
    patterns = [(term, _word(term)) for term in STALE_TERMS]
    return [
        _finding("b", path, number, f"stale term '{term}'")
        for path, text in _all(corpus)
        for number, line in enumerate(text.splitlines(), 1)
        for term, pattern in patterns
        if pattern.search(line)
    ]


def _number_only(cited: str, title: str, rest: str) -> str:
    """Return the defect of one numbered reference; empty when it is fine."""
    if not title:
        return f"'{cited}' cites an item without a bold label"
    if normalize(rest).startswith(normalize(title)):
        return ""
    return f"number-only '{cited}'; write '{cited} {title}'"


def check_number_only_references(corpus: Corpus) -> list[str]:
    """Check (c): every AGENTS section number is followed by its title."""
    sections = numbered_sections(corpus.documents.get(AGENTS, ""))
    findings: list[str] = []
    for path, text in _all(corpus):
        for number, line in prose_lines(text):
            findings.extend(
                _finding("c", path, number, message)
                for match in _NUMBERED.finditer(line)
                if _group(match, 1) in sections
                for message in [
                    _number_only(match[0], sections[match[1]], line[match.end() :])
                ]
                if message
            )
    return findings


def check_placeholders(corpus: Corpus) -> list[str]:
    """Check (d): Markdown placeholders use `{x}`, never `<x>`."""
    return [
        _finding("d", path, number, f"placeholder '{match[0]}'; write '{{{match[1]}}}'")
        for path, text in _markdown(corpus)
        for number, line in _outside_gherkin(text)
        for match in _ANGLE.finditer(line)
    ]


def _outside_gherkin(text: str) -> list[tuple[int, str]]:
    """Numbered lines outside Gherkin fences, whose `<x>` is outline syntax."""
    lines: list[tuple[int, str]] = []
    in_gherkin = False
    for number, line in enumerate(text.splitlines(), 1):
        if in_gherkin:
            in_gherkin = not _FENCE_CLOSE.match(line)
        elif _GHERKIN_OPEN.match(line):
            in_gherkin = True
        else:
            lines.append((number, line))
    return lines


def check_term_variants(corpus: Corpus) -> list[str]:
    """Check (e): no document uses a variant from the terms file."""
    patterns = [
        (variant, preferred, _word(variant)) for variant, preferred in corpus.terms
    ]
    return [
        _finding("e", path, number, f"'{variant}'; write '{preferred}'")
        for path, text in _all(corpus)
        for number, line in enumerate(text.splitlines(), 1)
        for variant, preferred, pattern in patterns
        if pattern.search(line)
    ]


def _exists(path: str, paths: frozenset[str]) -> bool:
    return path in paths or any(item.startswith(path + "/") for item in paths)


def _link_target(path: str, target: str) -> str:
    """Return the repository path a relative link names; empty if not relative."""
    if "://" in target or target.startswith(("#", "/", "mailto:")) or "{" in target:
        return ""
    return posixpath.normpath(
        posixpath.join(posixpath.dirname(path), target.partition("#")[0])
    )


def check_links(corpus: Corpus) -> list[str]:
    """Check (f): every relative Markdown link target exists."""
    findings: list[str] = []
    for path, text in _markdown(corpus):
        for number, line in prose_lines(text):
            for match in _LINK.finditer(_CODE_SPAN.sub("", line)):
                resolved = _link_target(path, _group(match, 1))
                if resolved and not _exists(resolved, corpus.paths):
                    findings.append(
                        _finding(
                            "f",
                            path,
                            number,
                            f"link target '{match[1]}' does not exist",
                        )
                    )
    return findings


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in cast("list[str]", _PIPE.split(line.strip()))[1:-1]]


def _pipes(line: str) -> list[str]:
    return cast("list[str]", _PIPE.findall(line))


def _tables(text: str) -> list[list[tuple[int, str]]]:
    """Return each block of consecutive table lines outside fenced code."""
    rows = {
        number: line
        for number, line in prose_lines(text)
        if line.lstrip().startswith("|")
    }
    tables: list[list[tuple[int, str]]] = []
    for number, line in rows.items():
        if number - 1 in rows:
            tables[-1].append((number, line))
        else:
            tables.append([(number, line)])
    return tables


def check_table_pipes(corpus: Corpus) -> list[str]:
    """Check (g): every table row has as many pipes as its header row."""
    return [
        _finding(
            "g",
            path,
            number,
            f"{len(_pipes(line))} pipes; the header has {len(_pipes(table[0][1]))}",
        )
        for path, text in _markdown(corpus)
        for table in _tables(text)
        for number, line in table
        if _pipes(line) != _pipes(table[0][1])
    ]


def _terms_lines(text: str) -> set[int]:
    """Return the numbers of the prose lines inside a Terms section."""
    found = {
        number: (marks, normalize(title))
        for number, marks, title in heading_levels(text)
    }
    inside: set[int] = set()
    terms_marks = ""
    for number, _ in prose_lines(text):
        marks, title = found.get(number, ("", ""))
        if title == "terms":
            terms_marks = marks
        elif marks and marks <= terms_marks:
            terms_marks = ""
        elif terms_marks:
            inside.add(number)
    return inside


def _defined_terms(text: str) -> list[tuple[int, str]]:
    """Return the line and term of every entry of the Terms sections.

    An entry is a bold bullet label or the first cell of a table body row.
    """
    inside = _terms_lines(text)
    entries = [
        (number, _group(bullet, 1))
        for number, line in prose_lines(text)
        for bullet in [_BULLET_TERM.match(line)]
        if bullet and number in inside
    ]
    entries += [
        (number, _cells(line)[0])
        for table in _tables(text)
        for number, line in table[2:]
        if number in inside
    ]
    return [(number, term) for number, term in entries if not _PLACEHOLDER.search(term)]


def check_single_definitions(corpus: Corpus) -> list[str]:
    """Check (h): each Terms entry is defined once, never again in prose."""
    first: dict[str, tuple[str, int, str]] = {}
    inside: set[tuple[str, int]] = set()
    findings: list[str] = []
    for path, text in _markdown(corpus):
        inside.update((path, number) for number in _terms_lines(text))
        for number, term in sorted(_defined_terms(text)):
            if normalize(term) in first:
                where = first[normalize(term)]
                message = f"'{term}' is also defined at {where[0]}:{where[1]}"
                findings.append(_finding("h", path, number, message))
            else:
                first[normalize(term)] = (path, number, term)
    for key, (origin, line_number, term) in first.items():
        pattern = re.compile(
            rf"(?:^|[.!?]\s)\W*(?:an?\s+{re.escape(key)}\s+(?:is|has|means|needs|requires)\s+(?:an?|one|the|zero|no|when)\s"
            rf"|\*\*{re.escape(key)}\.?\*\*\s*:)",
            re.IGNORECASE,
        )
        message = f"'{term}' is defined again; the definition is {origin}:{line_number}"
        findings.extend(
            _finding("h", path, number, message)
            for path, text in _markdown(corpus)
            for number, line in prose_lines(text)
            if (path, number) not in inside and pattern.search(line)
        )
    return findings


def check_skill_skeleton(corpus: Corpus) -> list[str]:
    """Check (i): each skill has the six skeleton headings in order.

    Extra sections are allowed only between Steps and Gate. Comparing the
    first three and last three headings with the six names is enough: an
    overlap of the two slices can never equal them, as "steps" is not "gate".
    """
    findings: list[str] = []
    for path, text in _all(corpus):
        found = tuple(
            normalize(title)
            for _, marks, title in heading_levels(text)
            if marks == "##"
        )
        if _SKILL_FILE.fullmatch(path) and found[:3] + found[-3:] != SKELETON:
            message = f"level-2 headings must be {SKELETON_TEXT}; found {list(found)}"
            findings.append(_finding("i", path, 1, message))
    return findings


def _owners(token: str, corpus: Corpus) -> set[str]:
    """Return the skills whose folder holds `token`, skill-relative or prefixed."""
    skills = _skills(corpus.paths)
    prefix = token.partition("/")[0]
    if prefix in skills and f"opencode/skills/{token}" in corpus.paths:
        return {prefix}
    return {
        skill for skill in skills if f"opencode/skills/{skill}/{token}" in corpus.paths
    }


def _matrix_cell(cell: str, named: set[str], corpus: Corpus) -> list[str]:
    """Return the defects of one artifact or scenario cell of a matrix row."""
    if cell in EMPTY_CELLS:
        return []
    tokens = [token for token in _backticked(cell) if "{" not in token]
    if not tokens:
        return [f"'{cell}' names no template path"]
    defects: list[str] = []
    for token in tokens:
        owners = _owners(token, corpus)
        if not owners:
            defects.append(f"`{token}` exists under no skill")
        elif not owners & named:
            defects.append(
                f"`{token}` belongs to {sorted(owners)}, not {sorted(named)}"
            )
    return defects


def check_selection_matrix(corpus: Corpus) -> list[str]:
    """Check (j): each matrix path exists and belongs to the row's skill."""
    text = corpus.documents.get(MATRIX)
    if text is None:
        return [_finding("j", MATRIX, 1, "the selection matrix is missing")]
    findings: list[str] = []
    for table in _tables(text):
        header = [normalize(cell) for cell in _cells(table[0][1])]
        columns = [
            index
            for index, name in enumerate(header)
            if "artifact" in name or "scenario" in name
        ]
        for number, line in table[2:] if "skill" in header else []:
            cells = _cells(line) + [""] * len(header)
            named = set(_backticked(cells[header.index("skill")]))
            findings.extend(
                _finding("j", MATRIX, number, defect)
                for column in columns
                for defect in _matrix_cell(cells[column], named, corpus)
            )
    return findings


ALL_CHECKS: tuple[tuple[str, Check], ...] = (
    ("a", check_section_references),
    ("b", check_stale_terms),
    ("c", check_number_only_references),
    ("d", check_placeholders),
    ("e", check_term_variants),
    ("f", check_links),
    ("g", check_table_pipes),
    ("h", check_single_definitions),
    ("i", check_skill_skeleton),
    ("j", check_selection_matrix),
)


def run_all(corpus: Corpus) -> list[str]:
    """Return the findings of every check, in check order."""
    return [finding for _, check in ALL_CHECKS for finding in check(corpus)]
