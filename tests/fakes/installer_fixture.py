# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 asks for pytest idioms, but this
# project uses unittest (pyproject.toml per-file-ignores notes).
"""A fake repository and config directory for the installer's tests."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import TYPE_CHECKING

from tests.fakes.console import RecordingConsole
from tests.fakes.filesystem import FakeFileSystem
from tests.fakes.installer_host import FixedHost
from tests.fakes.installer_runner import RecordingRunner

if TYPE_CHECKING:
    import unittest

ROOT = Path("/repo")
SRC = ROOT / "opencode"
CFG = Path("/cfg/opencode")
LIST = CFG / ".agent-harness-installed"
LIST_TEMPORARY = CFG / ".agent-harness-installed.harness-tmp"
DEPENDENCIES = CFG / ".agent-harness-dependencies"
CONFIG = str(CFG / "opencode.jsonc")
STATE = str(CFG / ".agent-harness-workflow-state.json")
SKILL = "/home/u/.opencode/skills/ui-ux-pro-max"
GUARD = str(ROOT / "tools/manage_framework_assets.py")
AGENTS_TOOL = str(ROOT / "tools/manage_workflow_agents.py")
DEPENDENCIES_TOOL = str(ROOT / "tools/manage_dependencies.py")
MARKER = "<!-- TOOL-MANAGED BLOCK -->"
GUARDED = "skills/workflow-planning/SKILL.md"
# The source tree, in C byte order of the names.
SOURCE = {
    "AGENTS.md": f"rules\n{MARKER}\nblock\n".encode(),
    "agents/workflow-planner.md": b"planner\n",
    GUARDED: b"skill\n",
    "skills/workflow-x": b"plain\n",
}


def same(test: unittest.TestCase, actual: object, expected: object) -> None:
    """Compare with a typed expected value (no Any from assertEqual's context)."""
    test.assertEqual(actual, expected)


def digest(data: bytes) -> str:
    """Return the SHA-256 of the bytes."""
    return hashlib.sha256(data).hexdigest()


def entry(name: str, data: bytes) -> str:
    """Return the list line of a file holding data."""
    return digest(data) + "  " + name + "\n"


def listing(names: dict[str, bytes]) -> str:
    """Return the list of the files, in C byte order."""
    return "".join(entry(name, names[name]) for name in sorted(names))


class Installation:
    """The ports of one installer test over a fake repository and config."""

    def __init__(self, env: dict[str, str] | None = None, cwd: str = "/work") -> None:
        """Create the source tree, the config directory and the fakes."""
        self.fs = FakeFileSystem()
        for name, data in SOURCE.items():
            self.fs.add_file(SRC / name, data, perm=0o755 if name == GUARDED else 0o644)
        self.fs.add_dir(CFG)
        self.runner = RecordingRunner()
        self.runner.hooks["copy"] = self.guard_copy
        self.host = FixedHost(
            {"XDG_CONFIG_HOME": "/cfg", "HOME": "/home/u"} if env is None else env,
            cwd,
        )
        self.console = RecordingConsole()

    def guard_copy(self, argv: tuple[str, ...]) -> None:
        """Copy the named file as the real guard would."""
        name = argv[-1]
        self.fs.add_file(CFG / name, bytes(bytearray(self.fs.data(SRC / name))))

    def installed(self) -> dict[str, bytes]:
        """Return every file below the config directory except the list."""
        prefix = str(CFG) + "/"
        return {
            name[len(prefix) :]: self.fs.data(Path(name))
            for name in self.fs.names()
            if name.startswith(prefix)
            and self.fs.nodes[Path(name)].kind == "file"
            and Path(name) != LIST
        }

    def words(self) -> list[str]:
        """Return every argv word of every recorded child."""
        return [word for child in self.runner.children for word in child.argv]

    def text(self, path: Path) -> str:
        """Return a fake file's text."""
        return self.fs.data(path).decode()
