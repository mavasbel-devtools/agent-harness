# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The checker's use cases over one filesystem, console and box counter."""

from pathlib import Path

from tools.common.ports import Console, FileSystem
from tools.template_contracts import controls
from tools.template_contracts.contracts import validate
from tools.template_contracts.diagrams import BoxCounter
from tools.template_contracts.resources import package_resources


class TemplateCheckService:
    """Implements TemplateCheckUseCases.

    `library` is the diagram template folder the self-test copies its
    positive diagram fixture from.
    """

    def __init__(
        self, fs: FileSystem, console: Console, count_boxes: BoxCounter, library: Path
    ) -> None:
        """Keep the ports and the diagram library every use case reads."""
        self.fs = fs
        self.console = console
        self.count_boxes = count_boxes
        self.library = library

    def validate_library(
        self, framework: Path, schemas: Path, content: Path
    ) -> "tuple[list[str], int]":
        """Return the findings over the framework's templates and their count."""
        resources, diagram_directory = package_resources(self.fs, framework)
        return validate(
            self.fs,
            schemas,
            content,
            resources,
            rules=framework / "AGENTS.md",
            diagram_directory=diagram_directory,
            count_boxes=self.count_boxes,
        )

    def self_test(self, scratch: Path) -> None:
        """Run the isolated negative controls in scratch and print the result."""
        controls.self_test(
            self.fs, self.console, scratch, self.count_boxes, self.library
        )
