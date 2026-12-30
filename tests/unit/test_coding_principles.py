# ruff: noqa: CPY001, PT009
"""Unit tests of abstraction-first and design-artifact-first coding principles."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOUNDATION = "opencode/skills/coding-foundation/SKILL.md"
EXPERIENCE = "opencode/skills/coding-experience/SKILL.md"
PLANNING = "opencode/skills/coding-planning/SKILL.md"


def read(path: str) -> str:
    """Return the UTF-8 text of a repository file."""
    return (ROOT / path).read_text(encoding="utf-8")


class CodingPrinciplesContractTest(unittest.TestCase):
    """The skills enforce abstractions or designs before implementation."""

    def test_foundation_requires_abstractions_before_implementation(self) -> None:
        """Non-visual work defines contracts and domain objects before code."""
        text = read(FOUNDATION)
        for token in (
            "### Abstraction-first principle (non-visually-rich work)",
            "OpenAPI",
            "every inbound and outbound port",
            "every domain object used as a port argument or return type",
            (
                "do not implement business logic, adapters, controllers, "
                "presenters, services, validations"
            ),
            "Abstraction-first gate:",
        ):
            with self.subTest(token=token):
                self.assertIn(token, text)
        self.assertLess(
            text.index("### Abstraction-first principle"),
            text.rindex("### Capability-to-code allocation"),
        )

    def test_experience_requires_design_artifacts_before_ui_code(self) -> None:
        """Visually rich work defines OpenPencil components before UI code."""
        text = read(EXPERIENCE)
        for token in (
            "### Design-artifact-first principle (visually rich work)",
            (
                "styles, tokens, atoms, molecules, organisms, templates, "
                "pages, mockups and prototypes"
            ),
            "actual OpenPencil components",
            "do not implement UI code",
            (
                "export tokens and implement UI code in order: atoms, fragments, "
                "primitives, components, containers, layouts and slots"
            ),
            "Design-artifact-first gate:",
        ):
            with self.subTest(token=token):
                self.assertIn(token, text)
        self.assertLess(
            text.index("### Design-artifact-first principle"),
            text.index("1. Inspect users, tasks"),
        )

    def test_planning_enforces_required_order(self) -> None:
        """Plans place the abstraction or design gate before implementation."""
        text = read(PLANNING)
        for token in (
            "### Abstraction-first and design-artifact-first ordering",
            (
                "before any step implementing business logic, adapters, controllers, "
                "presenters, services, validations"
            ),
            "before any step exporting tokens or implementing UI code",
            "no implementation step precedes its abstraction-first gate",
            (
                "A plan that places implementation before its abstraction-first or "
                "design-artifact-first gate blocks handoff."
            ),
        ):
            with self.subTest(token=token):
                self.assertIn(token, text)


if __name__ == "__main__":
    unittest.main()
