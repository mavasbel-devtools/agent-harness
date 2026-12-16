# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The dependency use cases over the filesystem, child processes and host."""

from pathlib import Path

from tools.common.ports import FileSystem, Host, ProcessRunner
from tools.dependencies.inventory import absolute_path, locations
from tools.dependencies.model import ROOT_NAME
from tools.dependencies.ownership import locked, ownership_check
from tools.dependencies.prerequisites import doctor
from tools.dependencies.provisioning import provision
from tools.dependencies.publication import discard_tree

DRAWIO_ENTRY = "node_modules/@drawio/mcp/src/index.js"


class DependencyService:
    """Implements DependencyUseCases over the three outbound ports."""

    def __init__(
        self, fs: FileSystem, runner: ProcessRunner, host: Host, source: Path
    ) -> None:
        """Keep the ports and the directory holding the pinned package files."""
        self.fs = fs
        self.runner = runner
        self.host = host
        self.source = source

    def provision(
        self, config_dir: str, skill_dir: str, scratch_dir: "str | None"
    ) -> str:
        """Provision or repeat the owned installation; return the result text."""
        return provision(
            self.fs,
            self.runner,
            self.host,
            self.source,
            config_dir,
            skill_dir,
            scratch_dir,
        )

    def check(self, config_dir: str, skill_dir: str) -> dict[str, object]:
        """Return the removal safety and the prerequisite report."""
        config, root, skill = locations(self.fs, config_dir, skill_dir)
        with locked(self.fs, config):
            state = ownership_check(self.fs, self.runner, self.host, root, skill)
        return {
            "ownership": "safe to remove" if state else "not provisioned",
            "prerequisites": self.doctor(),
        }

    def remove(self, config_dir: str, skill_dir: str) -> str:
        """Remove the verified owned installation; return the result text."""
        config, root, skill = locations(self.fs, config_dir, skill_dir)
        with locked(self.fs, config):
            state = ownership_check(self.fs, self.runner, self.host, root, skill)
            if state is None:
                return "not provisioned"
            # Every owned tree is checked before the first deletion.
            # Adopted skills are untouched.
            if state["skill_created"] and self.fs.exists(skill):
                discard_tree(self.fs, skill)
            discard_tree(self.fs, root)
        return "removed"

    def command(self, config_dir: str) -> list[str]:
        """Return the drawio MCP server command line."""
        config = absolute_path(self.fs, config_dir)
        return ["node", str(config / ROOT_NAME / DRAWIO_ENTRY)]

    def doctor(self) -> dict[str, dict[str, object]]:
        """Return the prerequisite report of every probed tool."""
        return doctor(self.runner, self.host)
