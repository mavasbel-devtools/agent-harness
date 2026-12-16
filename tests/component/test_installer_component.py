# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 asks for pytest idioms, but this
# project uses unittest (pyproject.toml per-file-ignores notes).
"""Installation and uninstallation through the inbound port, with fakes.

The command line, the service and the core are real; the filesystem, the
children, the host and the console are fakes. Each case asserts the order of
writes on the fake (architecture tree, "Behaviour preservation", rule 3).
"""

from __future__ import annotations

import errno
import unittest
from pathlib import Path

from tests.fakes.installer_fixture import (
    CFG,
    DEPENDENCIES,
    GUARDED,
    LIST,
    LIST_TEMPORARY,
    MARKER,
    ROOT,
    SOURCE,
    SRC,
    Installation,
    entry,
    listing,
    same,
)
from tools.common.ports import ProcessResult
from tools.installer.commands import main
from tools.installer.service import InstallerService

WRITES = {"mkdir", "create_exclusive", "replace", "unlink", "rmdir"}


class InstallerComponentTests(unittest.TestCase):
    """The command line and the service over one fake installation."""

    def setUp(self) -> None:
        """Create the fixture; the drawio command prints one line."""
        self.run_ = Installation()
        self.run_.runner.results["command"] = ProcessResult(0, b'["drawio"]\n')

    def main(self, *argv: str) -> int:
        """Run the command line through the real service."""
        fixture = self.run_
        service = InstallerService(
            fixture.fs, fixture.runner, fixture.host, fixture.console, ROOT
        )
        return main(list(argv), service, fixture.console)

    def writes(self) -> list[tuple[object, ...]]:
        """Return the recorded write calls in order."""
        return [call for call in self.run_.fs.calls if call[0] in WRITES]

    def actions(self) -> list[str]:
        """Return the children as script and action."""
        return self.run_.runner.actions()

    def test_install_everything_through_port_with_fakes(self) -> None:
        """Every child runs in order; files and the list match the source.

        Scenario: installation/install-everything/component/positive
        """
        same(self, self.main("install"), 0)
        same(
            self,
            self.actions(),
            [
                "manage_framework_assets.py check",
                "manage_workflow_agents.py check",
                "manage_dependencies.py doctor",
                "manage_dependencies.py provision",
                "manage_framework_assets.py reserve",
                "manage_framework_assets.py copy",
                "manage_dependencies.py command",
                "manage_workflow_agents.py apply",
            ],
        )
        same(self, self.run_.runner.children[-1].argv[-1], '["drawio"]')
        same(self, self.run_.installed(), SOURCE)
        same(self, self.run_.text(LIST), listing(SOURCE))

    def test_missing_config_directory_creates_nothing(self) -> None:
        """Without the config directory nothing runs and nothing is written.

        Scenario: installation/install-everything/component/negative
        """
        self.run_.fs.nodes.pop(CFG)
        same(self, self.main("install"), 1)
        same(
            self,
            self.run_.console.stderr,
            [
                (
                    "install: /cfg/opencode does not exist;"
                    " install and start OpenCode first\n"
                )
            ],
        )
        same(self, (self.writes(), self.actions()), ([], []))

    def test_assets_only_skips_doctor_provision_and_command(self) -> None:
        """--assets-only runs only the guard and the workflow children.

        Scenario: installation/install-assets-only/component/positive
        """
        same(self, self.main("install", "--assets-only"), 0)
        same(
            self,
            self.actions(),
            [
                "manage_framework_assets.py check",
                "manage_workflow_agents.py check",
                "manage_framework_assets.py reserve",
                "manage_framework_assets.py copy",
                "manage_workflow_agents.py apply",
            ],
        )
        self.assertNotIn("--drawio-command", self.run_.words())
        same(self, self.run_.installed(), SOURCE)

    def test_usage_error_touches_nothing(self) -> None:
        """A usage error reads no port and runs no child.

        Scenario: installation/install-assets-only/component/negative
        """
        same(self, self.main("install", "--all"), 2)
        same(self, self.run_.console.stderr, ["usage: install.sh [--assets-only]\n"])
        same(self, (self.run_.fs.calls, self.actions()), ([], []))

    def test_list_written_before_copies_and_final_after(self) -> None:
        """The merged list is renamed into place before the first copy.

        Scenario: installation/digest-list/component/positive
        """
        self.run_.fs.add_file(LIST, b"0  AGENTS.md\n")
        same(self, self.main("install", "--assets-only"), 0)
        replaced = [call[2] for call in self.writes() if call[0] == "replace"]
        same(self, replaced[0], LIST)
        same(self, replaced[-1], LIST)
        same(self, len(replaced), 2 + len(SOURCE) - 1)
        same(self, self.run_.text(LIST), listing(SOURCE))

    def test_aborted_copy_leaves_every_new_file_listed(self) -> None:
        """A copy that fails midway leaves every source file listed.

        Scenario: installation/digest-list/component/negative
        """
        target = Path(f"{CFG}/agents/workflow-planner.md.harness-tmp")
        self.run_.fs.before(
            "create_exclusive",
            target,
            PermissionError(errno.EACCES, "Permission denied", str(target)),
        )
        same(self, self.main("install", "--assets-only"), 1)
        same(self, self.run_.console.stderr, [f"cp: {target}: Permission denied\n"])
        listed = [line.split("  ", 1)[1] for line in self.run_.text(LIST).splitlines()]
        same(self, sorted(listed), sorted(SOURCE))
        same(self, self.run_.installed(), {"AGENTS.md": SOURCE["AGENTS.md"]})

    def test_unedited_dropped_file_and_folder_removed(self) -> None:
        """A dropped file still as installed goes, with its empty folder.

        Scenario: installation/retire-dropped-files/component/positive
        """
        self.run_.fs.add_file(CFG / "skills/dropped/SKILL.md", b"stale")
        self.run_.fs.add_file(LIST, entry("skills/dropped/SKILL.md", b"stale").encode())
        same(self, self.main("install", "--assets-only"), 0)
        same(
            self,
            self.run_.console.stderr,
            [
                (
                    f"removed {CFG}/skills/dropped/SKILL.md"
                    " (no longer in the repository)\n"
                ),
                f"removed {CFG}/skills/dropped\n",
            ],
        )
        self.assertNotIn(str(CFG / "skills/dropped"), self.run_.fs.names())
        same(self, self.run_.text(LIST), listing(SOURCE))

    def test_edited_dropped_file_kept_listed_exit_1(self) -> None:
        """An edited dropped file stays listed; the configuration is not applied.

        Scenario: installation/retire-dropped-files/component/negative
        """
        line = entry("skills/edited/SKILL.md", b"stale")
        self.run_.fs.add_file(CFG / "skills/edited/SKILL.md", b"stale, edited")
        self.run_.fs.add_file(LIST, line.encode())
        same(self, self.main("install", "--assets-only"), 1)
        same(self, self.run_.text(LIST), listing(SOURCE) + line)
        self.assertNotIn("manage_workflow_agents.py apply", self.actions())
        same(self, self.run_.fs.data(CFG / "skills/edited/SKILL.md"), b"stale, edited")

    def test_equal_block_continues(self) -> None:
        """An equal tool-managed block lets the install proceed.

        Scenario: installation/protect-managed-block/component/positive
        """
        self.run_.fs.add_file(CFG / "AGENTS.md", f"old\n{MARKER}\nblock\n".encode())
        same(self, self.main("install", "--assets-only"), 0)
        same(self, self.run_.fs.data(CFG / "AGENTS.md"), SOURCE["AGENTS.md"])

    def test_differing_block_stops_before_any_child(self) -> None:
        """A changed block stops before any child after the guard check.

        Scenario: installation/protect-managed-block/component/negative
        """
        live = f"old\n{MARKER}\nchanged by a tool\n".encode()
        self.run_.fs.add_file(CFG / "AGENTS.md", live)
        same(self, self.main("install"), 1)
        same(self, self.actions(), ["manage_framework_assets.py check"])
        same(self, self.writes(), [])
        same(self, self.run_.fs.data(CFG / "AGENTS.md"), live)

    def install_then_reset(self) -> None:
        """Install the source, own dependencies, and forget the recorded calls."""
        same(self, self.main("install", "--assets-only"), 0)
        self.run_.fs.add_dir(DEPENDENCIES)
        self.run_.fs.calls.clear()
        self.run_.runner.children.clear()
        self.run_.console.stdout.clear()

    def test_uninstall_through_port_with_fakes(self) -> None:
        """Children run in order, then the files, folders and the list go.

        Scenario: uninstallation/uninstall/component/positive
        """
        self.install_then_reset()
        same(self, self.main("uninstall", "ignored"), 0)
        same(
            self,
            self.actions(),
            [
                "manage_workflow_agents.py check-restore",
                "manage_dependencies.py check",
                "manage_workflow_agents.py restore",
                "manage_dependencies.py remove",
            ],
        )
        same(self, self.run_.installed(), {})
        same(self, self.run_.console.stdout[-1], f"removed {LIST}\n")
        unlinked = [
            call[1]
            for call in self.writes()
            if call[0] == "unlink" and not str(call[1]).endswith(".harness-tmp")
        ]
        same(self, unlinked, [*(CFG / name for name in sorted(SOURCE)), LIST])

    def test_child_restore_failure_keeps_list(self) -> None:
        """A failing restore stops before any deletion; the list stays.

        Scenario: uninstallation/uninstall/component/negative
        """
        self.install_then_reset()
        self.run_.runner.results["restore"] = ProcessResult(1, b"")
        same(self, self.main("uninstall"), 1)
        # Only `rm -f` of the temporary list ran before the children.
        same(self, self.writes(), [("unlink", LIST_TEMPORARY)])
        same(self, self.run_.installed(), SOURCE)
        same(self, self.run_.text(LIST), listing(SOURCE))

    def test_leftover_temporary_list_removed(self) -> None:
        """Without a list, a leftover temporary list is removed.

        Scenario: uninstallation/nothing-to-remove/component/positive
        """
        self.run_.fs.add_file(LIST_TEMPORARY, b"partial")
        same(self, self.main("uninstall"), 0)
        same(self, self.writes(), [("unlink", LIST_TEMPORARY)])
        same(
            self,
            self.run_.console.stdout,
            [f"uninstall: {LIST} is missing; nothing to remove\n"],
        )

    def test_absent_config_directory_exit_0_no_write(self) -> None:
        """An absent config directory exits 0 and writes nothing.

        Scenario: uninstallation/nothing-to-remove/component/negative
        """
        self.run_.fs.nodes.pop(CFG)
        before = self.run_.fs.names()
        same(self, self.main("uninstall"), 0)
        # Only `rm -f` of the temporary list is attempted; it finds nothing.
        same(self, self.writes(), [("unlink", LIST_TEMPORARY)])
        same(self, (self.run_.fs.names(), self.actions()), (before, []))

    def test_guarded_files_go_through_the_guard_only(self) -> None:
        """Files inside a workflow skill folder are copied by the guard child."""
        same(self, self.main("install", "--assets-only"), 0)
        created = [call[1] for call in self.writes() if call[0] == "create_exclusive"]
        self.assertNotIn(Path(f"{CFG}/{GUARDED}.harness-tmp"), created)
        copy = self.run_.runner.children[3]
        same(self, (copy.argv[-2:], copy.cwd), (("copy", GUARDED), SRC))


if __name__ == "__main__":
    unittest.main()
