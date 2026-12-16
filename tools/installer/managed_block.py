# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The block of AGENTS.md that other tools own, from its marker line to the end."""

MARKER = "<!-- TOOL-MANAGED BLOCK -->"


def has_marker(text: str) -> bool:
    """Return whether a whole line equals the marker (`grep -qxF`)."""
    return MARKER in text.split("\n")


def tail(text: str) -> str:
    """Return the lines from the first marker line to the end, "" without one.

    Trailing newlines are stripped, as `$(sed -n "/^marker$/,$p" file)` does.
    """
    lines = text.split("\n")
    if MARKER not in lines:
        return ""
    return "\n".join(lines[lines.index(MARKER) :]).rstrip("\n")
