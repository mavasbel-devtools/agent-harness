# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 asks for pytest idioms, but this
# project uses unittest (pyproject.toml per-file-ignores notes).
"""The checker service wires its ports into the library check and self-test."""

from __future__ import annotations

import unittest
from pathlib import Path
from typing import TYPE_CHECKING
from unittest import mock

from tests.fakes.console import RecordingConsole
from tests.fakes.filesystem import FakeFileSystem
from tools.template_contracts.service import TemplateCheckService

if TYPE_CHECKING:
    import xml.etree.ElementTree as ET

    from tools.template_contracts.ports import TemplateCheckUseCases

FRAMEWORK = Path("/f")
LIBRARY = Path("/lib")
README = (
    FRAMEWORK / "skills/workflow-diagrams/assets/templates/designs/diagrams/README.md"
)


RESOURCES: dict[str, Path] = {"designs/diagrams/README.md": README}


def count(_: ET.Element) -> tuple[int, list[str]]:
    """Count one box and nothing nested."""
    return 1, []


class ServiceTests(unittest.TestCase):
    """Each use case passes its ports and paths through."""

    def setUp(self) -> None:
        """Create the ports and the service."""
        self.fs = FakeFileSystem()
        self.console = RecordingConsole()
        self.service: TemplateCheckUseCases = TemplateCheckService(
            self.fs, self.console, count, LIBRARY
        )

    def test_validate_library_reads_the_framework(self) -> None:
        """Templates of the framework, its AGENTS.md and its diagram library."""
        self.fs.add_file(README, b"text")
        with mock.patch(
            "tools.template_contracts.service.validate", return_value=(["x"], 1)
        ) as validate:
            result = self.service.validate_library(
                FRAMEWORK, Path("/s.tsv"), Path("/c.tsv")
            )
        self.assertEqual(result, (["x"], 1))
        validate.assert_called_once_with(
            self.fs,
            Path("/s.tsv"),
            Path("/c.tsv"),
            RESOURCES,
            rules=FRAMEWORK / "AGENTS.md",
            diagram_directory=README.parent,
            count_boxes=count,
        )

    def test_self_test_uses_the_ports_and_library(self) -> None:
        """The controls get the filesystem, console, scratch, counter and library."""
        with mock.patch(
            "tools.template_contracts.service.controls.self_test"
        ) as self_test:
            self.service.self_test(Path("/scratch"))
        self_test.assert_called_once_with(
            self.fs, self.console, Path("/scratch"), count, LIBRARY
        )


if __name__ == "__main__":
    unittest.main()
