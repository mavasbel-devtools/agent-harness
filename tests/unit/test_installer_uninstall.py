# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 asks for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The uninstall sequence: preflight, children, deletions, over fakes."""

from __future__ import annotations

import unittest
from pathlib import Path

from tests.fakes.installer_fixture import (
    AGENTS_TOOL,
    CFG,
    CONFIG,
    DEPENDENCIES,
    DEPENDENCIES_TOOL,
    LIST,
    LIST_TEMPORARY,
    ROOT,
    SKILL,
    STATE,
    Installation,
    entry,
    same,
)
from tests.fakes.installer_runner import Child
from tools.common.ports import ProcessResult
from tools.installer import uninstall

WORKFLOW = ("--config", CONFIG, "--state", STATE)
DEPENDENCY = ("--config-dir", str(CFG), "--skill-dir", SKILL)
CHECK_RESTORE = Child(
    ("python3", AGENTS_TOOL, "check-restore", *WORKFLOW), cwd=None, capture=False
)
DEPENDENCY_CHECK = Child(
    ("python3", DEPENDENCIES_TOOL, "check", *DEPENDENCY), cwd=None, capture=False
)
RESTORE = Child(("python3", AGENTS_TOOL, "restore", *WORKFLOW), cwd=None, capture=False)
REMOVE = Child(
    ("python3", DEPENDENCIES_TOOL, "remove", *DEPENDENCY), cwd=None, capture=False
)
ALL = [CHECK_RESTORE, DEPENDENCY_CHECK, RESTORE, REMOVE]
FILES = {
    "AGENTS.md": b"rules\n",
    "agents/workflow-planner.md": b"planner\n",
    "skills/a/b/SKILL.md": b"skill\n",
}


class UninstallTests(unittest.TestCase):
    """uninstall() over a fake config directory and children."""

    def setUp(self) -> None:
        """Install FILES, list them and own dependencies."""
        self.run_ = Installation()
        self.lines = []
        for name, data in FILES.items():
            self.run_.fs.add_file(CFG / name, data)
            self.lines.append(entry(name, data))
        self.write_list()
        self.run_.fs.add_dir(DEPENDENCIES)

    def write_list(self) -> None:
        """Write self.lines as the list."""
        self.run_.fs.add_file(LIST, "".join(self.lines).encode())

    def uninstall(self) -> int:
        """Run the uninstall use case with the fixture's ports."""
        fixture = self.run_
        return uninstall.uninstall(
            fixture.fs, fixture.runner, fixture.host, fixture.console, ROOT
        )

    def test_sequence_preflight_children_then_deletions(self) -> None:
        """Children run in order, then files, folders and the list go.

        Scenario: uninstallation/uninstall/unit/positive
        """
        self.run_.fs.add_file(CFG / "skills/a/b/SKILL.md.harness-tmp", b"partial")
        self.run_.fs.add_file(LIST_TEMPORARY, b"partial")
        same(self, self.uninstall(), 0)
        same(self, self.run_.runner.children, ALL)
        same(
            self,
            self.run_.console.stdout,
            [
                f"removed {CFG}/AGENTS.md\n",
                f"removed {CFG}/agents/workflow-planner.md\n",
                f"removed {CFG}/skills/a/b/SKILL.md\n",
                f"removed {CFG}/skills/a/b\n",
                f"removed {CFG}/skills/a\n",
                f"removed {LIST}\n",
            ],
        )
        same(self, self.run_.console.stderr, [])
        same(self, self.run_.installed(), {})
        self.assertNotIn(str(LIST), self.run_.fs.names())
        self.assertIn(str(CFG / "agents"), self.run_.fs.names())
        self.assertIn(str(CFG / "skills"), self.run_.fs.names())

    def test_edited_file_in_preflight_removes_nothing(self) -> None:
        """An edited file stops the uninstall before any child or deletion.

        Scenario: uninstallation/uninstall/unit/negative
        """
        self.run_.fs.add_file(CFG / "AGENTS.md", b"edited\n")
        self.lines.append("0  ../outside\n")
        self.write_list()
        same(self, self.uninstall(), 1)
        same(
            self,
            self.run_.console.stderr,
            [
                f"uninstall: kept {CFG}/AGENTS.md: edited after the install\n",
                f"uninstall: skipped unsafe entry '../outside' in {LIST}\n",
            ],
        )
        same(self, (self.run_.runner.children, self.run_.console.stdout), ([], []))
        same(self, len(self.run_.installed()), 3)

    def test_unsafe_entry_alone_stops_in_preflight(self) -> None:
        """One unsafe entry is enough to stop before any child."""
        self.lines.insert(0, "0  /etc/passwd\n")
        self.write_list()
        same(self, self.uninstall(), 1)
        same(
            self,
            self.run_.console.stderr,
            [f"uninstall: skipped unsafe entry '/etc/passwd' in {LIST}\n"],
        )
        same(self, self.run_.runner.children, [])

    def test_child_failure_returns_its_status_and_removes_nothing(self) -> None:
        """Each failing child stops the uninstall with its own status."""
        for index, word in enumerate(["check-restore", "check", "restore", "remove"]):
            with self.subTest(word=word):
                self.setUp()
                self.run_.runner.results[word] = ProcessResult(4, b"")
                same(self, self.uninstall(), 4)
                same(self, self.run_.runner.children, ALL[: index + 1])
                same(self, len(self.run_.installed()), 3)
                self.assertIn(str(LIST), self.run_.fs.names())

    def test_dependency_children_need_the_ownership_record(self) -> None:
        """Without the record only the workflow children run; it is read twice."""
        self.run_.fs.nodes.pop(DEPENDENCIES)
        same(self, self.uninstall(), 0)
        same(self, self.run_.runner.children, [CHECK_RESTORE, RESTORE])
        self.setUp()
        self.run_.runner.hooks["restore"] = lambda _: self.run_.fs.nodes.pop(
            DEPENDENCIES
        )
        same(self, self.uninstall(), 0)
        same(self, self.run_.runner.children, ALL[:3])

    def test_missing_list_prints_nothing_to_remove(self) -> None:
        """No list: a leftover temporary list goes; nothing else happens.

        Scenario: uninstallation/nothing-to-remove/unit/positive
        """
        self.run_.fs.nodes.pop(LIST)
        self.run_.fs.add_file(LIST_TEMPORARY, b"partial")
        same(self, self.uninstall(), 0)
        same(
            self,
            self.run_.console.stdout,
            [f"uninstall: {LIST} is missing; nothing to remove\n"],
        )
        self.assertNotIn(str(LIST_TEMPORARY), self.run_.fs.names())
        same(self, self.run_.runner.children, [])
        same(self, len(self.run_.installed()), 3)

    def test_absent_config_directory_is_not_resolved_or_created(self) -> None:
        """An absent directory is named as configured and never created.

        Scenario: uninstallation/nothing-to-remove/unit/negative
        """
        self.run_ = Installation({"XDG_CONFIG_HOME": "rel", "HOME": "/h"})
        self.run_.fs.add_link(Path("/work/link"), "/cfg")
        before = self.run_.fs.names()
        same(self, self.uninstall(), 0)
        same(
            self,
            self.run_.console.stdout,
            [
                (
                    "uninstall: rel/opencode/.agent-harness-installed is missing;"
                    " nothing to remove\n"
                )
            ],
        )
        self.assertNotIn("resolve", self.run_.fs.methods())
        same(self, self.run_.fs.names(), before)

    def test_relative_linked_directory_is_resolved_physically(self) -> None:
        """A relative, linked config directory prints its physical path."""
        self.run_.host.env = {"XDG_CONFIG_HOME": "link", "HOME": "/h"}
        self.run_.fs.add_link(Path("/work/link"), "/cfg")
        same(self, self.uninstall(), 0)
        same(self, self.run_.console.stdout[-1], f"removed {LIST}\n")
        same(self, self.run_.runner.children[1].argv[4], str(CFG))

    def test_entry_listed_twice_or_already_gone(self) -> None:
        """Either digest of a twice-listed file matches; a gone file is skipped."""
        self.lines.insert(0, entry("AGENTS.md", b"older\n"))
        self.lines.append(entry("skills/gone/x.md", b"x"))
        self.write_list()
        self.run_.fs.add_dir(CFG / "skills/gone")
        same(self, self.uninstall(), 0)
        self.assertIn(f"removed {CFG}/skills/gone\n", self.run_.console.stdout)
        same(self, self.run_.console.stdout.count(f"removed {CFG}/AGENTS.md\n"), 1)
        same(self, self.run_.installed(), {})

    def test_edit_after_the_children_keeps_the_file_and_the_list(self) -> None:
        """A file edited after preflight is kept; the rest goes; exit 1."""

        def change(_: object) -> None:
            self.run_.fs.add_file(CFG / "AGENTS.md", b"edited\n")

        self.run_.runner.hooks["restore"] = change
        same(self, self.uninstall(), 1)
        same(
            self,
            self.run_.console.stderr,
            [f"uninstall: kept {CFG}/AGENTS.md: edited after the install\n"],
        )
        same(
            self,
            self.run_.console.stdout,
            [
                f"removed {CFG}/agents/workflow-planner.md\n",
                f"removed {CFG}/skills/a/b/SKILL.md\n",
                f"removed {CFG}/skills/a/b\n",
                f"removed {CFG}/skills/a\n",
            ],
        )
        self.assertIn(str(LIST), self.run_.fs.names())
        self.assertIn(str(CFG / "AGENTS.md"), self.run_.fs.names())

    def test_unsafe_entry_after_the_children_skips_only_itself(self) -> None:
        """An unsafe first entry appearing after preflight is skipped; exit 1."""

        def change(_: object) -> None:
            self.lines.insert(0, "0  ..\n")
            self.write_list()

        self.run_.runner.hooks["restore"] = change
        same(self, self.uninstall(), 1)
        same(
            self,
            self.run_.console.stderr,
            [f"uninstall: skipped unsafe entry '..' in {LIST}\n"],
        )
        same(self, self.run_.installed(), {})
        self.assertIn(str(LIST), self.run_.fs.names())

    def test_signal_killed_child_exits_like_sh(self) -> None:
        """A child killed by signal 15 ends the uninstall with status 143."""
        self.run_.runner.results["restore"] = ProcessResult(-15, b"")
        same(self, self.uninstall(), 143)
        same(self, len(self.run_.installed()), 3)

    def test_unreadable_file_counts_as_edited(self) -> None:
        """A file whose digest cannot be read is kept, as `sha` fails."""
        self.run_.fs.nodes[CFG / "AGENTS.md"].perm = 0o000
        same(self, self.uninstall(), 1)
        same(self, self.run_.runner.children, [])

    def test_removal_failure_prints_rm_error(self) -> None:
        """A temporary path that cannot be removed prints `rm`'s error, exit 1."""
        self.run_.fs.add_dir(Path(f"{CFG}/AGENTS.md.harness-tmp"))
        same(self, self.uninstall(), 1)
        same(
            self,
            self.run_.console.stderr,
            [f"rm: {CFG}/AGENTS.md.harness-tmp: fake EPERM\n"],
        )
        self.assertIn(str(LIST), self.run_.fs.names())


if __name__ == "__main__":
    unittest.main()
