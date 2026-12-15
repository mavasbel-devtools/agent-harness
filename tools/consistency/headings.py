# ruff: noqa: CPY001
"""Heading index of Markdown documents and section-reference resolution."""

from __future__ import annotations

import re
from typing import cast

_FENCE = re.compile(r"\s*(```|~~~)")
_HEADING = re.compile(r"(#{1,6})\s+(.+?)\s*#*\s*$")
_SECTION = re.compile(r"(\d+)\.\s+(.+)")
_ITEM = re.compile(r"(\d+)\.\s+\*\*(.+?)\*\*")
_LEADING_NUMBER = re.compile(r"^\d+(?:\.\d+)*\.?\s+")


def prose_lines(text: str) -> list[tuple[int, str]]:
    """Return the numbered lines of `text` that lie outside fenced code."""
    lines: list[tuple[int, str]] = []
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if _FENCE.match(line):
            fenced = not fenced
        elif not fenced:
            lines.append((number, line))
    return lines


def heading_levels(text: str) -> list[tuple[int, str, str]]:
    """Return line number, `#` marks and text of every ATX heading.

    The marks stand for the level; comparing two marks as strings compares
    their levels, because they consist of `#` only.
    """
    found: list[tuple[int, str, str]] = []
    for number, line in prose_lines(text):
        match = _HEADING.match(line)
        if match:
            found.append((number, cast("str", match[1]), cast("str", match[2])))
    return found


def headings(text: str) -> list[str]:
    """Return the text of every heading of `text`, in order."""
    return [title for _, _, title in heading_levels(text)]


def normalize(title: str) -> str:
    """Return `title` without markup, leading number and end punctuation."""
    plain = title.replace("`", "").replace("*", "")
    plain = _LEADING_NUMBER.sub("", plain.strip())
    return " ".join(plain.rstrip(".:;,!?").split()).casefold()


def resolve(reference: str, index: dict[str, list[str]]) -> bool:
    """Tell whether `{path}#{title}` names a heading of `path` in `index`.

    A heading also answers to its text before the first colon, so
    "Documents" names "8. Documents: `docs/` is the project directory".
    """
    path, _, title = reference.partition("#")
    wanted = normalize(title)
    return any(
        wanted in {normalize(heading), normalize(heading.split(":")[0])}
        for heading in index.get(path, [])
    )


def numbered_sections(text: str) -> dict[str, str]:
    """Return AGENTS-style section numbers and their citable titles.

    "## 8. Documents: …" gives "8" -> "Documents"; a top-level item
    "4. **Diagrams** …" under it gives "8.4" -> "Diagrams"; an item without
    a bold label gives an empty title.
    """
    sections: dict[str, str] = {}
    current = ""
    for _, line in prose_lines(text):
        heading = _HEADING.match(line)
        item = re.match(r"(\d+)\.\s", line)
        if heading:
            section = _SECTION.match(cast("str", heading[2]))
            current = ""
            if section and cast("str", heading[1]) == "##":
                current = cast("str", section[1])
                sections[current] = cast("str", section[2]).split(":")[0].strip()
        elif current and item:
            label = _ITEM.match(line)
            title = cast("str", label[2]).rstrip(".:") if label else ""
            sections[f"{current}.{item[1]}"] = title
    return sections
