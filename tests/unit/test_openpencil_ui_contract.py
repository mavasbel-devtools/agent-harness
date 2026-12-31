# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 asks for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Unit tests of the OpenPencil contract in coding-experience and UI templates."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = "opencode/skills/coding-experience/SKILL.md"
TEMPLATES = (
    (
        "opencode/skills/coding-experience/assets/templates/designs/documents/"
        "experience/ui-ux-design.md"
    ),
    (
        "opencode/skills/coding-experience/assets/templates/designs/documents/"
        "experience/design-system.md"
    ),
    (
        "opencode/skills/coding-experience/assets/templates/designs/documents/"
        "experience/accessibility.md"
    ),
    (
        "opencode/skills/coding-experience/assets/templates/designs/documents/"
        "experience/ui-specification.md"
    ),
    (
        "opencode/skills/coding-experience/assets/templates/designs/documents/"
        "experience/content-design.md"
    ),
    (
        "opencode/skills/coding-experience/assets/templates/plans/extensions/"
        "ui-ux-delivery.md"
    ),
    (
        "opencode/skills/coding-experience/assets/templates/designs/scenarios/"
        "experience/ui-interaction-cases.md"
    ),
    (
        "opencode/skills/coding-experience/assets/templates/designs/scenarios/"
        "experience/accessibility-cases.md"
    ),
    (
        "opencode/skills/coding-experience/assets/templates/designs/scenarios/"
        "experience/visual-regression-cases.md"
    ),
)
FORBIDDEN = re.compile(
    r"(?is)(?:never|forbidden|no)[^.]{0,140}"
    r"(?:\.drawio|drawio|hand-written svg|html/css mockup)"
    r"|(?:\.drawio|drawio|hand-written svg|html/css mockup)[^.]{0,140}"
    r"(?:never|forbidden|substitute|prohibit)"
)


def read(path: str) -> str:
    """Return the UTF-8 text of a repository file."""
    return (ROOT / path).read_text(encoding="utf-8")


class UiTemplateOpenPencilContractTest(unittest.TestCase):
    """Every UI template carries the OpenPencil authoring and evidence fields."""

    def test_authoring_reference_precedes_jsx(self) -> None:
        """Each template calls get_authoring_reference before design JSX."""
        for path in TEMPLATES:
            with self.subTest(path=path):
                text = read(path)
                self.assertIn("open-pencil", text)
                self.assertIn("get_authoring_reference", text)
                self.assertRegex(
                    text,
                    r"get_authoring_reference`? before writing (?:any )?design JSX",
                )

    def test_inspection_precedes_edits_and_preserves_masters(self) -> None:
        """Each template inspects documents, pages and masters before edits."""
        for path in TEMPLATES:
            with self.subTest(path=path):
                text = read(path)
                for token in (
                    "list_documents",
                    "list_pages",
                    "get_page_tree",
                    "master",
                    "authoriz",
                ):
                    self.assertIn(token, text)

    def test_saved_fig_source_and_identity_fields(self) -> None:
        """Each template requires a workspace .fig source and identity columns."""
        for path in TEMPLATES:
            with self.subTest(path=path):
                text = read(path)
                self.assertIn(".fig", text)
                self.assertIn("project workspace", text)
                for column in (
                    "Page ID",
                    "Frame ID",
                    "Exported evidence paths",
                    "Authoring reference evidence",
                ):
                    self.assertIn(column, text)

    def test_forbidden_substitutes_are_prohibited(self) -> None:
        """Each template prohibits drawio, hand-written SVG and HTML mockups."""
        for path in TEMPLATES:
            with self.subTest(path=path):
                text = read(path).casefold()
                self.assertIn("drawio", text)
                self.assertIn("hand-written svg", text)
                self.assertIn("html/css mockup", text)
                self.assertRegex(text, FORBIDDEN)

    def test_exports_never_replace_runtime_proof(self) -> None:
        """Each template states exports never replace runtime evidence."""
        for path in TEMPLATES:
            with self.subTest(path=path):
                text = read(path)
                self.assertIn("never replace", text)
                self.assertRegex(text, r"(?i)(?:block|missing openpencil)")


class OpenPencilMcpOnlyContractTest(unittest.TestCase):
    """The harness requires OpenPencil MCP tools and forbids CLI fallback."""

    def test_agents_and_experience_skill_require_mcp_only(self) -> None:
        """Both the global rule and the UI skill name the MCP-only boundary."""
        for path in ("opencode/AGENTS.md", SKILL):
            with self.subTest(path=path):
                text = " ".join(read(path).split())
                for token in (
                    (
                        "All UI/UX design reading, editing, saving and export use "
                        "`open-pencil` MCP tools through `execute`"
                    ),
                    (
                        "do not call `@open-pencil/cli` or another OpenPencil CLI "
                        "from shell"
                    ),
                    "report `BLOCKED` instead of switching to the CLI",
                ):
                    self.assertIn(token, text)


class ExperienceSkillOpenPencilContractTest(unittest.TestCase):
    """The coding-experience skill requires the OpenPencil authoring sequence."""

    def test_skill_requires_authoring_sequence_and_saved_source(self) -> None:
        """Skill names reference, inspection tools, .fig source and identity IDs."""
        text = read(SKILL)
        for token in (
            "open-pencil",
            "get_authoring_reference",
            "list_documents",
            "list_pages",
            "get_page_tree",
            ".fig",
            "project workspace",
            "page ID",
            "frame ID",
            "exported evidence",
        ):
            with self.subTest(token=token):
                self.assertIn(token, text.lower() if token.islower() else text)

    def test_skill_prohibits_substitutes_and_stops_when_missing(self) -> None:
        """Skill forbids visual substitutes and blocks on missing OpenPencil."""
        text = read(SKILL)
        self.assertRegex(text, FORBIDDEN)
        self.assertIn(".drawio", text)
        self.assertIn("hand-written SVG", text)
        self.assertIn("HTML/CSS mockups", text)
        self.assertIn("Stop when the OpenPencil MCP server", text)
        self.assertIn("no fallback visual", text)


if __name__ == "__main__":
    unittest.main()
