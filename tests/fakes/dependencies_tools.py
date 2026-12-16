# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Scripted node, npm, UI/UX initializer and bytecode parser over a fake tree.

FakeTools is a FakeProcessRunner response: called with a recorded call, it
writes what the real tool would write into the fake filesystem.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from tests.fakes.dependencies_json import dumps
from tests.fakes.dependencies_process import bytecode_parser, ok

if TYPE_CHECKING:
    from tests.fakes.dependencies_filesystem import DependencyFileSystem
    from tests.fakes.dependencies_process import Call
    from tools.common.ports import ProcessResult

PINS = {"@drawio/mcp": "1.5.0", "ui-ux-pro-max-cli": "2.15.0"}
GUIDE = b"Run ~/.opencode/skills/ui-ux-pro-max/scripts/search.py\n"
SEARCH = b"print('search')\n"


def package_files() -> dict[str, bytes]:
    """Return package.json and package-lock.json agreeing with the pins."""
    packages: dict[str, object] = {"": {"dependencies": PINS}}
    for name, version in PINS.items():
        packages["node_modules/" + name] = {"version": version, "integrity": "sha512-x"}
    return {
        "package.json": dumps({"dependencies": PINS}).encode(),
        "package-lock.json": dumps({"packages": packages}).encode(),
    }


class FakeTools:
    """Answers node --version, npm ci, the initializer and the parser."""

    def __init__(self, fs: DependencyFileSystem, node: bytes = b"v20.11.1\n") -> None:
        """Keep the tree the tools write into and node's version output."""
        self.fs = fs
        self.node = node
        self.installed = dict(PINS)
        self.installs = 0

    def __call__(self, call: Call) -> ProcessResult:
        """Write what the tool writes, then answer."""
        if call.argv[1:] == ["--version"]:
            return ok(self.node)
        if call.argv[1:2] == ["ci"]:
            self.installs += 1
            stage = call.cwd or Path("/")
            for name, version in self.installed.items():
                document = dumps({"version": version}).encode()
                self.fs.add_file(
                    stage / "node_modules" / name / "package.json", document
                )
            self.fs.add_file(stage / "node_modules/@drawio/mcp/src/index.js", b"server")
            self.fs.add_link(stage / "alias.json", "package.json")
            return ok()
        if call.argv[2:3] == ["init"]:
            home = Path((call.env or {})["HOME"])
            generated = home / ".opencode/skills/ui-ux-pro-max"
            self.fs.add_file(generated / "SKILL.md", GUIDE)
            self.fs.add_file(generated / "scripts/search.py", SEARCH)
            self.fs.add_file(home / ".opencode/skills/sibling/SKILL.md", b"sibling")
            return ok()
        return bytecode_parser(call)
