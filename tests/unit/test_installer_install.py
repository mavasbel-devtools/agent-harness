# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 asks for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The install sequence: children, list, copies and retirement, over fakes."""

from __future__ import annotations

import errno
import unittest
from pathlib import Path

from tests.fakes.installer_fixture import (
    AGENTS_TOOL,
    CFG,
    CONFIG,
    DEPENDENCIES_TOOL,
    GUARD,
    GUARDED,
    LIST,
    LIST_TEMPORARY,
    MARKER,
    ROOT,
    SKILL,
    SOURCE,
    SRC,
    STATE,
    Installation,
    entry,
    listing,
    same,
)
from tests.fakes.installer_runner import Child
from tools.common.ports import ProcessResult
from tools.installer import install

CHECK = Child(
    ("python3", "-B", GUARD, str(SRC), str(CFG), "check", ""), cwd=None, capture=False
)
WORKFLOW_CHECK = Child(
    ("python3", AGENTS_TOOL, "check", "--config", CONFIG, "--state", STATE),
    cwd=None,
    capture=False,
)
DOCTOR = Child(
    ("python3", DEPENDENCIES_TOOL, "doctor", "--config-dir", str(CFG)),
    cwd=None,
    capture=False,
)
PROVISION = Child(
    (
        "python3",
        DEPENDENCIES_TOOL,
        "provision",
        "--config-dir",
        str(CFG),
        "--skill-dir",
        SKILL,
    ),
    cwd=None,
    capture=False,
)
RESERVE = Child(
    ("python3", "-B", GUARD, str(SRC), str(CFG), "reserve", ""), cwd=SRC, capture=False
)
COPY = Child(
    ("python3", "-B", GUARD, str(SRC), str(CFG), "copy", GUARDED),
    cwd=SRC,
    capture=False,
)
COMMAND = Child(
    ("python3", DEPENDENCIES_TOOL, "command", "--config-dir", str(CFG)),
    cwd=SRC,
    capture=True,
)
APPLY = ("python3", AGENTS_TOOL, "apply", "--config", CONFIG, "--state", STATE)
FULL = [CHECK, WORKFLOW_CHECK, DOCTOR, PROVISION, RESERVE, COPY, COMMAND]
INSTALLED = [f"installed {CFG}/{name}\n" for name in sorted(SOURCE)]


class InstallTests(unittest.TestCase):
    """install() over a fake repository, config directory and children."""

    def setUp(self) -> None:
        """Create the fixture; the drawio command prints a JSON line."""
        self.run_ = Installation()
        self.run_.runner.results["command"] = ProcessResult(0, b'["x", "\xc3\xa9"]\n\n')

    def install(self, *, assets_only: bool = False) -> int:
        """Run the install use case with the fixture's ports."""
        fixture = self.run_
        return install.install(
            fixture.fs,
            fixture.runner,
            fixture.host,
            fixture.console,
            ROOT,
            assets_only,
        )

    def add_stale(self, name: str, data: bytes) -> str:
        """Install a file the repository no longer has and list it."""
        self.run_.fs.add_file(CFG / name, data)
        return entry(name, data)

    def test_full_sequence_runs_children_in_order_with_same_argv(self) -> None:
        """Every child runs once, in the shell's order, with its argv and cwd.

        Scenario: installation/install-everything/unit/positive
        """
        same(self, self.install(), 0)
        apply = Child(
            (*APPLY, "--drawio-command", '["x", "é"]'), cwd=SRC, capture=False
        )
        same(self, self.run_.runner.children, [*FULL, apply])
        same(self, self.run_.console.stdout, INSTALLED)
        same(self, self.run_.console.stderr, [])
        same(self, self.run_.installed(), SOURCE)
        same(self, self.run_.text(LIST), listing(SOURCE))
        self.assertNotIn(str(LIST_TEMPORARY), self.run_.fs.names())
        # cp creates the copy with the source's permission bits.
        temporary = Path(f"{CFG}/skills/workflow-x.harness-tmp")
        self.assertIn(("create_exclusive", temporary, 0o644, False), self.run_.fs.calls)
        self.assertIn(("mkdir", CFG / "skills", 0o777, True, True), self.run_.fs.calls)

    def test_child_failure_stops_with_its_exit_status(self) -> None:
        """A failing child ends the install with its status; nothing later runs.

        Scenario: installation/install-everything/unit/negative
        """
        apply = Child(
            (*APPLY, "--drawio-command", '["x", "é"]'), cwd=SRC, capture=False
        )
        ran = {
            "check": 1,
            "doctor": 3,
            "provision": 4,
            "reserve": 5,
            "copy": 6,
            "command": 7,
            "apply": 8,
        }
        for word, count in ran.items():
            with self.subTest(word=word):
                self.setUp()
                self.run_.runner.results[word] = ProcessResult(3, b"out")
                same(self, self.install(), 3)
                same(self, self.run_.runner.children, [*FULL, apply][:count])
                same(self, self.run_.console.stderr, [])

    def test_signal_killed_child_exits_like_sh(self) -> None:
        """A child killed by signal 9 ends the install with status 137."""
        for word in ("check", "provision", "command"):
            with self.subTest(word=word):
                self.setUp()
                self.run_.runner.results[word] = ProcessResult(-9, b"")
                same(self, self.install(), 137)

    def test_workflow_check_failure_stops_before_dependencies(self) -> None:
        """The workflow check is the first child after the guard and the block."""
        self.run_.runner.results[AGENTS_TOOL] = ProcessResult(5, b"")
        same(self, self.install(), 5)
        same(self, self.run_.runner.children, [CHECK, WORKFLOW_CHECK])

    def test_assets_only_skips_dependency_children(self) -> None:
        """No doctor, provision or command; apply has no drawio option."""
        same(self, self.install(assets_only=True), 0)
        same(
            self,
            self.run_.runner.children,
            [
                CHECK,
                WORKFLOW_CHECK,
                RESERVE,
                COPY,
                Child(APPLY, cwd=SRC, capture=False),
            ],
        )
        same(self, self.run_.installed(), SOURCE)

    def test_missing_config_directory_stops_first(self) -> None:
        """No config directory: the message names the configured text, exit 1."""
        for env, text in (
            ({"XDG_CONFIG_HOME": "rel", "HOME": "/h"}, "rel/opencode"),
            ({"HOME": "/h"}, "/h/.config/opencode"),
        ):
            with self.subTest(text=text):
                self.setUp()
                self.run_.host.env = env
                same(self, self.install(), 1)
                same(
                    self,
                    self.run_.console.stderr,
                    [
                        (
                            f"install: {text} does not exist;"
                            " install and start OpenCode first\n"
                        )
                    ],
                )
                same(self, self.run_.runner.children, [])

    def test_relative_and_linked_config_directories_resolve(self) -> None:
        """A relative directory is below cwd; the physical path is used."""
        self.run_.fs.add_link(Path("/work/rel/opencode"), "/cfg/opencode")
        self.run_.host.env = {"XDG_CONFIG_HOME": "rel", "HOME": "/home/u"}
        same(self, self.install(assets_only=True), 0)
        same(self, self.run_.runner.children[0], CHECK)

    def test_skill_directory_override_reaches_provision(self) -> None:
        """AGENT_HARNESS_UI_SKILL_DIR replaces the default skill directory."""
        self.run_.host.env["AGENT_HARNESS_UI_SKILL_DIR"] = "/skill"
        same(self, self.install(), 0)
        same(self, self.run_.runner.children[3].argv[-1], "/skill")

    def test_differing_block_stops_after_the_guard_check(self) -> None:
        """A changed tool-managed block stops before every other child."""
        self.run_.fs.add_file(CFG / "AGENTS.md", f"x\n{MARKER}\nother\n".encode())
        same(self, self.install(), 1)
        same(self, self.run_.runner.children, [CHECK])
        # A tail ordered before the repository's differs too.
        self.setUp()
        self.run_.fs.add_file(CFG / "AGENTS.md", f"{MARKER}\naaa\n".encode())
        same(self, self.install(), 1)
        same(self, self.run_.runner.children, [CHECK])
        same(
            self,
            self.run_.console.stderr,
            [
                (
                    f"install: the tool-managed block of {CFG}/AGENTS.md differs"
                    f" from {SRC}/AGENTS.md;\n"
                    "install: copy it into the repository first; nothing was changed\n"
                )
            ],
        )

    def test_equal_absent_or_unmarked_block_continues(self) -> None:
        """Equal tails, no live file, a folder or a file without marker pass."""
        for live in (
            f"old rules\n{MARKER}\nblock\n\n".encode(),
            b"no marker\n",
            None,
        ):
            with self.subTest(live=live):
                self.setUp()
                if live is not None:
                    self.run_.fs.add_file(CFG / "AGENTS.md", live)
                same(self, self.install(assets_only=True), 0)

    def test_copy_onto_a_folder_moves_into_it_and_differs(self) -> None:
        """As `mv` did, the copy lands inside a folder in its way; cmp fails."""
        self.run_.fs.add_dir(CFG / "AGENTS.md")
        same(self, self.install(assets_only=True), 1)
        same(self, self.run_.runner.children[-1], RESERVE)
        moved = CFG / "AGENTS.md/AGENTS.md.harness-tmp"
        same(self, self.run_.fs.data(moved), SOURCE["AGENTS.md"])
        same(
            self,
            self.run_.console.stderr,
            [f"install: {CFG}/AGENTS.md differs from {SRC}/AGENTS.md after the copy\n"],
        )

    def test_list_is_written_before_copies_with_earlier_entries(self) -> None:
        """The merged list is on disk when the first file is copied."""
        earlier = "0  zz\n0  AGENTS.md\n"
        self.run_.fs.add_file(LIST, earlier.encode())
        self.run_.fs.add_file(LIST_TEMPORARY, b"partial")
        seen: list[str] = []

        def reserve(_: tuple[str, ...]) -> None:
            seen.append(self.run_.text(LIST))

        def copy(argv: tuple[str, ...]) -> None:
            seen.append(self.run_.text(LIST))
            self.run_.guard_copy(argv)

        self.run_.runner.hooks["reserve"] = reserve
        self.run_.runner.hooks["copy"] = copy
        same(self, self.install(assets_only=True), 0)
        merged = sorted([*listing(SOURCE).splitlines(), "0  zz", "0  AGENTS.md"])
        same(self, seen, [earlier, "".join(f"{line}\n" for line in merged)])
        same(self, self.run_.text(LIST), listing(SOURCE))
        same(self, self.run_.console.stderr, [])

    def test_unedited_dropped_files_and_folders_are_removed(self) -> None:
        """Dropped files still as installed go, with their empty folders."""
        lines = [
            self.add_stale("skills/a/b/x.md", b"x"),
            self.add_stale("agents/q/y.md", b"y"),
            self.add_stale("skills/top.md", b"t"),
        ]
        self.run_.fs.add_file(CFG / "skills/a/b/x.md.harness-tmp", b"partial")
        lines.append(entry("skills/gone/z.md", b"z"))
        self.run_.fs.add_dir(CFG / "skills/gone")
        lines.append("0  ../outside\n")
        self.run_.fs.add_file(LIST, "".join(lines).encode())
        same(self, self.install(assets_only=True), 0)
        same(
            self,
            self.run_.console.stderr,
            [
                f"install: skipped unsafe entry '../outside' in {LIST}\n",
                f"removed {CFG}/skills/a/b/x.md (no longer in the repository)\n",
                f"removed {CFG}/skills/a/b\n",
                f"removed {CFG}/skills/a\n",
                f"removed {CFG}/agents/q/y.md (no longer in the repository)\n",
                f"removed {CFG}/agents/q\n",
                f"removed {CFG}/skills/top.md (no longer in the repository)\n",
                f"removed {CFG}/skills/gone\n",
            ],
        )
        same(self, self.run_.installed(), SOURCE)
        self.assertIn(str(CFG / "agents"), self.run_.fs.names())
        same(self, self.run_.text(LIST), listing(SOURCE))

    def test_edited_dropped_file_is_kept_listed_and_exits_1(self) -> None:
        """An edited dropped file stays, stays listed, and apply never runs."""
        kept = self.add_stale("skills/edited.md", b"installed")
        self.run_.fs.add_file(CFG / "skills/edited.md", b"edited")
        twice = entry("skills/twice.md", b"old") + self.add_stale(
            "skills/twice.md", b"new"
        )
        self.run_.fs.add_file(LIST, (kept + twice).encode())
        same(self, self.install(assets_only=True), 1)
        same(
            self,
            self.run_.console.stderr,
            [
                (
                    f"install: kept {CFG}/skills/edited.md: no longer in the"
                    " repository, but edited after the install\n"
                ),
                f"removed {CFG}/skills/twice.md (no longer in the repository)\n",
            ],
        )
        same(self, self.run_.text(LIST), listing(SOURCE) + kept)
        same(self, self.run_.runner.children[-1], COPY)

    def test_unreadable_dropped_file_counts_as_edited(self) -> None:
        """A dropped file whose digest cannot be read is kept, as `sha` fails."""
        kept = self.add_stale("skills/dir.md", b"x")
        self.run_.fs.nodes[CFG / "skills/dir.md"].perm = 0o000
        self.run_.fs.add_file(LIST, kept.encode())
        same(self, self.install(assets_only=True), 1)
        same(self, self.run_.text(LIST), listing(SOURCE) + kept)

    def test_plain_copy_replaces_a_leftover_temporary_file(self) -> None:
        """A leftover temporary copy is replaced; the file lands by rename."""
        temporary = Path(f"{CFG}/AGENTS.md.harness-tmp")
        self.run_.fs.add_file(temporary, b"partial")
        same(self, self.install(assets_only=True), 0)
        same(self, self.run_.fs.data(CFG / "AGENTS.md"), SOURCE["AGENTS.md"])
        self.assertNotIn(str(temporary), self.run_.fs.names())
        calls = [call for call in self.run_.fs.calls if temporary in call]
        same(
            self,
            [call[0] for call in calls],
            ["lstat", "unlink", "create_exclusive", "replace"],
        )

    def test_copy_failures_print_the_shell_command_error(self) -> None:
        """Mkdir and cp failures print the command's message and exit 1."""
        self.run_.fs.add_file(CFG / "agents", b"a file")
        same(self, self.install(assets_only=True), 1)
        same(self, self.run_.console.stderr[-1], f"mkdir: {CFG}/agents: fake EEXIST\n")
        same(self, self.run_.console.stdout, INSTALLED[:1])
        same(self, self.run_.runner.children[-1], RESERVE)
        self.setUp()
        source = SRC / "AGENTS.md"
        denied = PermissionError(errno.EACCES, "denied", str(source))
        self.run_.fs.before("stat", source, denied)
        same(self, self.install(assets_only=True), 1)
        same(self, self.run_.console.stderr, [f"cp: {source}: denied\n"])
        self.setUp()
        temporary = Path(f"{CFG}/AGENTS.md.harness-tmp")
        self.run_.fs.before(
            "create_exclusive",
            temporary,
            PermissionError(errno.EACCES, "denied", str(temporary)),
        )
        same(self, self.install(assets_only=True), 1)
        same(self, self.run_.console.stderr, [f"cp: {temporary}: denied\n"])
        merged = sorted(listing(SOURCE).splitlines())
        same(self, self.run_.text(LIST), "".join(f"{line}\n" for line in merged))

    def test_copy_that_differs_after_the_copy_stops(self) -> None:
        """A copy unequal to the source, or unreadable, stops with exit 1."""
        message = (
            f"install: {CFG}/{GUARDED} differs from {SRC}/{GUARDED} after the copy\n"
        )
        cases = (
            (b"other", 0o644),
            (SOURCE[GUARDED] + b"x", 0o644),
            (None, 0),
            (SOURCE[GUARDED], 0),
        )
        for data, perm in cases:
            self.setUp()

            def copy(
                argv: tuple[str, ...], data: bytes | None = data, perm: int = perm
            ) -> None:
                if data is not None:
                    self.run_.fs.add_file(CFG / argv[-1], data, perm=perm)

            self.run_.runner.hooks["copy"] = copy
            same(self, self.install(assets_only=True), 1)
            same(self, self.run_.console.stderr, [message])
            same(self, self.run_.console.stdout, INSTALLED[:2])

    def test_guard_copy_is_only_for_files_inside_a_workflow_folder(self) -> None:
        """skills/workflow-x is a plain file; skills/workflow-/y is guarded."""
        self.run_.fs.add_file(SRC / "skills/workflow-/y", b"y")
        same(self, self.install(assets_only=True), 0)
        copies = [c.argv[-1] for c in self.run_.runner.children if "copy" in c.argv]
        same(self, copies, ["skills/workflow-/y", GUARDED])


if __name__ == "__main__":
    unittest.main()
