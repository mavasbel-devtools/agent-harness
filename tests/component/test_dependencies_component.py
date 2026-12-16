# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Dependency provisioning through its inbound port, with fakes at every port.

The fake runner plays node, npm, the UI/UX initializer and the bytecode probe;
the fake filesystem holds the package source, the configuration and the skill.
"""

from __future__ import annotations

import marshal
import unittest
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, cast

from tests.fakes.console import RecordingConsole
from tests.fakes.dependencies_filesystem import DependencyFileSystem
from tests.fakes.dependencies_json import dumps, field, loads
from tests.fakes.dependencies_process import FakeHost, FakeProcessRunner, ok
from tests.fakes.dependencies_tools import GUIDE, PINS, SEARCH, FakeTools, package_files
from tools.common.ports import ProcessResult
from tools.dependencies import commands
from tools.dependencies.inventory import snapshot
from tools.dependencies.model import (
    PUBLICATION_NAME,
    ROOT_NAME,
    STAGE_NAME,
    STAGE_PREFIX,
    DependencyError,
)
from tools.dependencies.service import DependencyService

if TYPE_CHECKING:
    from tools.dependencies.ports import DependencyUseCases

SOURCE = Path("/repo/dependencies")
BASE = Path("/base")
CONFIG = BASE / "config"
ROOT = CONFIG / ROOT_NAME
LOCK = CONFIG / (ROOT_NAME + ".lock")
SKILL = BASE / "skills/ui-ux-pro-max"
SCRATCH = BASE / "scratch"
CANONICAL = "use an absolute, canonical path without symlinks"
# The temporary directories in creation order: work area, root and skill candidates.
WORK = SCRATCH / "dependency-provision-1"
ROOT_CANDIDATE = CONFIG / (STAGE_PREFIX + "2")
SKILL_CANDIDATE = SKILL.parent / (STAGE_PREFIX + "3")
CACHE = SKILL / "scripts/__pycache__"
WRITES = {
    "write_text",
    "create_exclusive",
    "link",
    "symlink",
    "unlink",
    "mkdir",
    "rmdir",
    "chmod",
    "copyfile",
    "copytree",
    "rmtree",
    "make_temp_dir",
    "temporary_directory",
}


def same(test: unittest.TestCase, actual: object, expected: object) -> None:
    """Compare two values."""
    test.assertEqual(actual, expected)


class DependencyLifecycleTest(unittest.TestCase):
    """Provision, check and remove over one fake host."""

    def setUp(self) -> None:
        """Create the package source, an empty configuration and the tools."""
        self.fs = DependencyFileSystem()
        for name, data in package_files().items():
            self.fs.add_file(SOURCE / name, data)
        self.fs.add_dir(CONFIG)
        self.fs.add_dir(BASE / "home")
        self.runner = FakeProcessRunner()
        self.host = FakeHost(
            environ={"PATH": "/bin", "npm_config_token": "secret"},
            executables={
                name: "/bin/" + name
                for name in ("node", "npm", "drawio", "plannotator")
            },
            home=BASE / "home",
        )
        self.service: DependencyUseCases = DependencyService(
            self.fs, self.runner, self.host, SOURCE
        )
        self.fake = FakeTools(self.fs)

    def tools(self, count: int) -> None:
        """Script count child-process answers."""
        self.runner.script(*[self.fake] * count)

    def tearDown(self) -> None:
        """Every scripted child-process answer was used."""
        same(self, self.runner.responses, [])

    def provision(self, children: int | None = None) -> str:
        """Provision; by default a fresh run starts three children, a repeat one."""
        self.tools((1 if self.fs.exists(ROOT) else 3) if children is None else children)
        return self.service.provision(str(CONFIG), str(SKILL), str(SCRATCH))

    def remove(self, skill: Path = SKILL) -> str:
        """Remove through the port."""
        return self.service.remove(str(CONFIG), str(skill))

    def writes(self) -> list[tuple[object, ...]]:
        """Return the recorded writing calls in order."""
        return [call for call in self.fs.calls if call[0] in WRITES]

    def stages(self) -> list[str]:
        """Return every remaining staging directory."""
        return [name for name in self.fs.names() if STAGE_PREFIX in name]

    def bytecode(self, source: bytes = SEARCH) -> Path:
        """Write the bytecode Python generates for the skill's search script."""
        code = compile(
            source, str(SKILL / "scripts/search.py"), "exec", dont_inherit=True
        )
        header = bytes(4) + len(source).to_bytes(4, "little")
        data = self.host.magic + bytes(4) + header + marshal.dumps(code)
        return self.fs.add_file(CACHE / ("search." + self.host.tag + ".pyc"), data)

    def test_source_pins_and_integrities_are_recorded(self) -> None:
        """The manifest records the exact pins and both source digests."""
        self.provision()
        state = loads(self.fs.data(ROOT / "manifest.json"))
        same(self, field(state, "source", "pins"), PINS)
        same(
            self,
            sorted(cast("dict[str, str]", field(state, "source", "sha256"))),
            ["package-lock.json", "package.json"],
        )

    def test_fresh_idempotent_remove_preserves_unrelated_config(self) -> None:
        """Provision, repeat, then remove; an unrelated file stays byte-identical.

        Scenario: dependency-provisioning/provision/component/positive
        """
        config = self.fs.add_file(CONFIG / "opencode.jsonc", b'{"mcp": {}}')
        self.assertEqual(self.provision(), "provisioned")
        self.assertTrue(self.fs.is_symlink(ROOT / "alias.json"))
        self.assertEqual(
            self.fs.data(SKILL / "SKILL.md"),
            b"Run " + str(SKILL).encode() + b"/scripts/search.py\n",
        )
        self.assertEqual(self.provision(), "already provisioned")
        self.assertEqual(self.fake.installs, 1)
        self.assertEqual(self.fs.nodes[ROOT / "manifest.json"].perm, 0o600)
        self.assertEqual(self.remove(), "removed")
        self.assertFalse(self.fs.exists(ROOT))
        self.assertFalse(self.fs.exists(SKILL))
        self.assertEqual(self.fs.data(config), b'{"mcp": {}}')
        self.assertEqual(self.remove(), "not provisioned")
        same(self, self.stages(), [])
        self.assertFalse(self.fs.exists(LOCK))
        self.assertFalse(self.fs.exists(WORK))

    def test_identical_preexisting_skill_is_adopted_and_never_deleted(self) -> None:
        """An identical skill is adopted; a later edit never blocks or is deleted.

        Scenario: dependency-provisioning/remove/component/positive
        """
        self.fs.add_file(
            SKILL / "SKILL.md",
            GUIDE.replace(b"~/.opencode/skills/ui-ux-pro-max", str(SKILL).encode()),
        )
        self.fs.add_file(SKILL / "scripts/search.py", SEARCH)
        self.assertEqual(self.provision(), "provisioned (existing skill adopted)")
        self.fs.add_file(SKILL / "SKILL.md", b"later user edit\n")
        self.assertEqual(self.remove(), "removed")
        self.assertEqual(self.fs.data(SKILL / "SKILL.md"), b"later user edit\n")
        self.assertFalse(self.fs.exists(ROOT))

    def test_incomplete_preexisting_skill_is_preserved(self) -> None:
        """A partial skill blocks provisioning before anything is published."""
        self.fs.add_file(SKILL / "SKILL.md", b"partial\n")
        before = snapshot(self.fs, SKILL)
        with self.assertRaisesRegex(DependencyError, "differs or is incomplete"):
            self.provision()
        self.assertFalse(self.fs.exists(ROOT))
        same(self, snapshot(self.fs, SKILL), before)
        same(
            self,
            [name for name in self.fs.names() if name.startswith(str(SCRATCH) + "/")],
            [],
        )

    def test_modified_owned_skill_blocks_all_deletion(self) -> None:
        """An edited created skill blocks removal of both trees.

        Scenario: dependency-provisioning/remove/component/negative
        """
        self.provision()
        self.fs.add_file(SKILL / "SKILL.md", b"user edit")
        start = len(self.fs.calls)
        with self.assertRaisesRegex(DependencyError, "differs or is incomplete"):
            self.remove()
        self.assertTrue(self.fs.exists(ROOT))
        self.assertTrue(self.fs.exists(SKILL))
        same(
            self,
            [call[0] for call in self.fs.calls[start:] if call[0] in WRITES],
            ["mkdir", "rmdir"],
        )

    def test_modified_runtime_blocks_all_deletion(self) -> None:
        """An edited runtime file blocks removal; the skill stays.

        Scenario: dependency-provisioning/check-removal-safety/component/negative
        """
        self.provision()
        self.fs.add_file(ROOT / "package.json", b"changed")
        with self.assertRaisesRegex(DependencyError, "owned dependency files changed"):
            self.remove()
        self.assertTrue(self.fs.exists(SKILL))
        self.assertFalse(self.fs.exists(LOCK))

    def test_interrupted_skill_publication_can_resume_without_network(self) -> None:
        """A failure while publishing the skill is completed by a repeat run."""
        self.fs.before("make_temp_dir", SKILL.parent, OSError("interrupted"))
        with self.assertRaisesRegex(OSError, "interrupted"):
            self.provision()
        self.assertTrue(self.fs.exists(ROOT / "manifest.json"))
        self.assertFalse(self.fs.exists(SKILL))
        del self.fs.hooks["make_temp_dir", SKILL.parent]
        self.assertEqual(self.provision(), "already provisioned")
        self.assertTrue(self.fs.exists(SKILL / "scripts/search.py"))
        self.assertEqual(self.fake.installs, 1)

    def test_install_failure_never_publishes(self) -> None:
        """A failing npm install publishes nothing and releases the lock.

        Scenario: dependency-provisioning/provision/component/negative
        """
        self.runner.script(self.fake, ProcessResult(1, b"secret-token"))
        with self.assertRaisesRegex(
            DependencyError,
            "^dependency command failed; no command output was disclosed$",
        ):
            self.service.provision(str(CONFIG), str(SKILL), str(SCRATCH))
        self.assertFalse(self.fs.exists(ROOT))
        self.assertFalse(self.fs.exists(SKILL))
        self.assertFalse(self.fs.exists(LOCK))
        self.assertFalse(self.fs.exists(WORK))

    def test_unowned_directory_lock_and_symlink_are_rejected(self) -> None:
        """A foreign root, a held lock and a linked skill path are refused.

        Scenario: dependency-provisioning/provision/component/negative
        """
        self.fs.add_dir(ROOT)
        with self.assertRaisesRegex(DependencyError, "ownership manifest"):
            self.provision()
        self.fs.rmdir(ROOT)
        self.fs.add_dir(LOCK)
        with self.assertRaisesRegex(DependencyError, "locked"):
            self.provision(1)
        self.assertTrue(self.fs.exists(LOCK))
        self.fs.rmdir(LOCK)
        self.fs.add_link(SKILL, str(CONFIG))
        with self.assertRaisesRegex(DependencyError, "symlinks"):
            self.service.provision(str(CONFIG), str(SKILL), str(SCRATCH))

    def test_wrong_skill_path_cannot_remove_another_install(self) -> None:
        """Removal for another skill path is refused and removes nothing.

        Scenario: dependency-provisioning/remove/component/negative
        """
        self.provision()
        with self.assertRaisesRegex(DependencyError, "another skill"):
            self.remove(BASE / "other-skill")
        self.assertTrue(self.fs.exists(ROOT))

    def test_check_is_offline_and_reports_prereqs_without_blocking_safe_removal(
        self,
    ) -> None:
        """Check reports safe removal and a failing drawio probe, installing nothing.

        Scenario: dependency-provisioning/check-removal-safety/component/positive
        """
        self.provision()
        del self.host.executables["drawio"]
        self.runner.script(
            ok(b"v20.1.0"),
            ok(b"10.2.4"),
            ok(b"1.2.3"),
            ok(b"--gate --json --result-file"),
        )
        result = self.service.check(str(CONFIG), str(SKILL))
        self.assertEqual(result["ownership"], "safe to remove")
        prerequisites = result["prerequisites"]
        self.assertIsInstance(prerequisites, dict)
        self.assertEqual(
            str(prerequisites),
            str(
                {
                    "node": {"ok": True, "version": "20.1.0"},
                    "npm": {"ok": True, "version": "10.2.4"},
                    "drawio": {
                        "ok": False,
                        "reason": "not on PATH; installation is required",
                    },
                    "plannotator": {"ok": True, "version": "1.2.3"},
                    "python": {"ok": True, "version": "3.9.6"},
                }
            ),
        )
        self.assertEqual(self.fake.installs, 1)

    def test_outside_symlink_is_not_followed(self) -> None:
        """A link leaving the tree is an error, not a followed entry."""
        self.fs.add_link(BASE / "tree/escape", str(CONFIG))
        with self.assertRaisesRegex(DependencyError, "outside"):
            snapshot(self.fs, BASE / "tree")

    def test_staging_environment_does_not_reuse_user_home_npm_or_node_config(
        self,
    ) -> None:
        """The npm install and the initializer run in the sandbox home.

        No user npm or Node.js setting reaches them.
        """
        self.host.environment.update(
            NODE_OPTIONS="--require=private", NODE_COMPILE_CACHE="/cache"
        )
        self.provision()
        npm, init = self.runner.calls[1], self.runner.calls[2]
        for call in (npm, init):
            env = call.env or {}
            self.assertEqual(env["HOME"], str(WORK / "home"))
            for name in ("npm_config_token", "NODE_OPTIONS", "NODE_COMPILE_CACHE"):
                self.assertNotIn(name, env)

    def test_normal_import_bytecode_allows_repeat_and_removal(self) -> None:
        """Generated bytecode of an owned source neither blocks repeat nor removal.

        Scenario: dependency-provisioning/verify-generated-bytecode/component/positive
        """
        self.provision()
        self.bytecode()
        self.assertEqual(self.provision(2), "already provisioned")
        self.tools(1)
        self.assertEqual(self.remove(), "removed")
        self.assertFalse(self.fs.exists(SKILL))

    def test_unknown_cache_content_is_not_deleted(self) -> None:
        """A foreign file in the cache folder blocks removal."""
        self.provision()
        foreign = self.fs.add_file(CACHE / "personal-notes.txt", b"user content")
        with self.assertRaises(DependencyError):
            self.remove()
        self.assertEqual(self.fs.data(foreign), b"user content")
        self.assertTrue(self.fs.exists(ROOT))

    def test_fake_pyc_header_is_not_enough_to_authorize_deletion(self) -> None:
        """A valid header over foreign bytes blocks removal.

        Scenario: dependency-provisioning/verify-generated-bytecode/component/negative
        """
        self.provision()
        foreign = self.fs.add_file(
            CACHE / ("search." + self.host.tag + ".pyc"),
            self.host.magic + bytes(12) + b"user content",
        )
        with self.assertRaisesRegex(DependencyError, "differs or is incomplete"):
            self.remove()
        self.assertTrue(self.fs.exists(foreign))

    def test_valid_bytecode_with_appended_user_content_is_preserved(self) -> None:
        """Bytecode with appended bytes fails the parser and is kept.

        Scenario: dependency-provisioning/verify-generated-bytecode/component/negative
        """
        self.provision()
        path = self.bytecode()
        self.fs.add_file(path, self.fs.data(path) + b"personal notes")
        self.tools(1)
        with self.assertRaisesRegex(DependencyError, "differs or is incomplete"):
            self.remove()
        self.assertTrue(self.fs.data(path).endswith(b"personal notes"))

    def test_publication_does_not_rename_across_filesystems(self) -> None:
        """Files are published by link from a candidate beside the destination."""
        self.provision()
        links = [call[1:] for call in self.fs.calls if call[0] == "link"]
        self.assertTrue(links)
        parents = set()
        for source, target in links:
            source_path, target_path = Path(str(source)), Path(str(target))
            candidate = next(
                parent
                for parent in source_path.parents
                if parent.name.startswith(STAGE_PREFIX)
            )
            parents.add(candidate.parent)
            destination = ROOT if candidate.parent == CONFIG else SKILL
            same(self, target_path, destination / source_path.relative_to(candidate))
        same(self, parents, {CONFIG, SKILL.parent})
        self.assertNotIn("replace", self.fs.methods())
        same(self, self.stages(), [])

    def test_intervening_empty_root_and_skill_directories_are_never_replaced(
        self,
    ) -> None:
        """An empty directory appearing at the destination is never adopted."""
        for destination in (ROOT, SKILL):
            with self.subTest(destination=destination):
                self.setUp()
                self.fs.before(
                    "mkdir", destination, partial(self.fs.add_dir, destination)
                )
                with self.assertRaises(FileExistsError):
                    self.provision()
                same(
                    self,
                    [
                        name
                        for name in self.fs.names()
                        if name.startswith(str(destination) + "/")
                    ],
                    [],
                )
                same(self, self.stages(), [])

    def test_interrupted_file_publication_resumes_and_cleans_its_candidate(
        self,
    ) -> None:
        """A repeat run finishes an interrupted publication and removes its candidate.

        Scenario: dependency-provisioning/resume-publication/component/positive
        """
        self.fs.before("link", ROOT_CANDIDATE / "manifest.json", OSError("interrupted"))
        with self.assertRaisesRegex(OSError, "interrupted"):
            self.provision()
        self.assertTrue(self.fs.is_file(ROOT / PUBLICATION_NAME))
        del self.fs.hooks["link", ROOT_CANDIDATE / "manifest.json"]
        self.assertEqual(self.provision(), "already provisioned")
        self.assertTrue(self.fs.is_dir(SKILL))
        self.assertFalse(self.fs.exists(ROOT / PUBLICATION_NAME))
        same(self, self.stages(), [])

    def test_interrupted_publication_is_safe_to_remove_but_unknown_entries_are_not(
        self,
    ) -> None:
        """A pending publication is removable only while it holds no foreign entry.

        Scenario: dependency-provisioning/resume-publication/component/negative
        """
        self.fs.before("link", ROOT_CANDIDATE / "manifest.json", OSError("interrupted"))
        with self.assertRaisesRegex(OSError, "interrupted"):
            self.provision()
        foreign = self.fs.add_file(ROOT / "foreign", b"preserve")
        with self.assertRaisesRegex(DependencyError, "unknown or changed"):
            self.remove()
        self.assertEqual(self.fs.data(foreign), b"preserve")
        self.fs.unlink(foreign)
        self.assertEqual(self.remove(), "removed")
        same(self, self.stages(), [])
        self.assertFalse(self.fs.exists(ROOT))

    def test_unknown_content_in_candidate_is_preserved_on_failed_publication(
        self,
    ) -> None:
        """A foreign file in the candidate keeps the candidate when publication fails.

        Scenario: dependency-provisioning/resume-publication/component/negative
        """
        foreign = ROOT_CANDIDATE / "foreign-user-file"

        def race() -> None:
            self.fs.add_file(foreign, b"preserve")
            self.fs.add_dir(ROOT)

        self.fs.before("mkdir", ROOT, race)
        with self.assertRaisesRegex(
            DependencyError,
            "preserving the inventoried candidate at " + str(ROOT_CANDIDATE) + "$",
        ):
            self.provision()
        self.assertEqual(self.fs.data(foreign), b"preserve")
        self.assertIn(
            "expected",
            cast("dict[str, object]", loads(self.fs.data(ROOT_CANDIDATE / STAGE_NAME))),
        )
        same(
            self,
            [name for name in self.fs.names() if name.startswith(str(ROOT) + "/")],
            [],
        )

    def test_interrupted_skill_file_publication_resumes_without_replacing_directory(
        self,
    ) -> None:
        """A pending skill publication is resumed in place, keeping its directory."""
        self.fs.before("link", SKILL_CANDIDATE / "SKILL.md", OSError("interrupted"))
        with self.assertRaisesRegex(OSError, "interrupted"):
            self.provision()
        self.assertTrue(self.fs.is_file(SKILL / PUBLICATION_NAME))
        inode = self.fs.nodes[SKILL].inode
        del self.fs.hooks["link", SKILL_CANDIDATE / "SKILL.md"]
        self.assertEqual(self.provision(), "already provisioned")
        self.assertEqual(self.fs.nodes[SKILL].inode, inode)
        same(self, self.stages(), [])


class CommandAndDoctorTest(unittest.TestCase):
    """The drawio command and the doctor through the command line."""

    def setUp(self) -> None:
        """Create a configuration directory and a host with every tool."""
        self.fs = DependencyFileSystem()
        self.fs.add_dir(CONFIG)
        self.runner = FakeProcessRunner()
        self.host = FakeHost(
            executables={
                name: "/bin/" + name
                for name in ("node", "npm", "drawio", "plannotator")
            }
        )
        self.service = DependencyService(self.fs, self.runner, self.host, SOURCE)
        self.console = RecordingConsole()

    def main(self, *argv: str) -> int:
        """Run the command line over the service."""
        return commands.main(list(argv), self.service, self.console)

    def test_command_through_port_needs_no_skill_dir(self) -> None:
        """The command prints the pinned local entry point and touches nothing.

        Scenario: dependency-provisioning/print-drawio-command/component/positive
        """
        self.assertEqual(self.main("command", "--config-dir", str(CONFIG)), 0)
        entry = str(ROOT / "node_modules/@drawio/mcp/src/index.js")
        same(self, self.console.stdout, [dumps(["node", entry]) + "\n"])
        same(self, [call[0] for call in self.fs.calls], ["resolve"])

    def test_command_rejects_noncanonical_config(self) -> None:
        """A relative or linked configuration path exits 1 with the reason.

        Scenario: dependency-provisioning/print-drawio-command/component/negative
        """
        alias = self.fs.add_link(BASE / "alias", str(CONFIG))
        for config in ("relative", str(alias)):
            with self.subTest(config=config):
                self.console.stderr.clear()
                self.assertEqual(self.main("command", "--config-dir", config), 1)
                same(
                    self,
                    self.console.stderr,
                    ["dependencies: " + CANONICAL + "\n"],
                )
        same(self, self.console.stdout, [])

    def test_doctor_reports_all_ok_with_fake_tools(self) -> None:
        """Every probed tool reports its version and the exit status is 0.

        Scenario: dependency-provisioning/doctor/component/positive
        """
        self.runner.script(
            ok(b"v22.0.0\n"),
            ok(b"10.0.0\n"),
            ok(b"29.0.1\n"),
            ok(b"0.9.0\n"),
            ok(b"--gate --json --result-file"),
        )
        self.assertEqual(self.main("doctor", "--config-dir", str(CONFIG)), 0)
        report = cast("dict[str, object]", loads(self.console.stdout[0]))
        self.assertTrue(all(field(value, "ok") for value in report.values()))
        same(self, report["drawio"], {"ok": True, "version": "29.0.1"})

    def test_doctor_missing_tool_exit_1(self) -> None:
        """A tool missing from PATH is reported and the exit status is 1.

        Scenario: dependency-provisioning/doctor/component/negative
        """
        del self.host.executables["plannotator"]
        self.runner.script(ok(b"v22.0.0\n"), ok(b"10.0.0\n"), ok(b"29.0.1\n"))
        self.assertEqual(self.main("doctor", "--config-dir", str(CONFIG)), 1)
        report = cast("dict[str, object]", loads(self.console.stdout[0]))
        same(
            self,
            report["plannotator"],
            {"ok": False, "reason": "not on PATH; installation is required"},
        )
        same(self, self.runner.responses, [])


if __name__ == "__main__":
    unittest.main()
