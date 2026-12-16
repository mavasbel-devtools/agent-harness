# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Sandboxed staging of the pinned packages and the provision flow."""

from __future__ import annotations

import unittest
from pathlib import Path
from typing import TYPE_CHECKING, cast

from tests.fakes.dependencies_filesystem import DependencyFileSystem
from tests.fakes.dependencies_json import dumps, field, loads
from tests.fakes.dependencies_process import Call, FakeHost, FakeProcessRunner
from tests.fakes.dependencies_tools import GUIDE, PINS, SEARCH, FakeTools, package_files
from tools.dependencies import provisioning
from tools.dependencies.inventory import snapshot
from tools.dependencies.model import PUBLICATION_NAME, DependencyError
from tools.dependencies.prerequisites import source_metadata

if TYPE_CHECKING:
    from tools.common.ports import ProcessResult

SOURCE = Path("/repo/dependencies")
CONFIG = Path("/config")
ROOT = CONFIG / ".agent-harness-dependencies"
SKILL = Path("/skills/ui-ux-pro-max")
HOME = Path("/home")
WORK = Path("/work")
STAGE = WORK / "installation"
SCRATCH = Path("/scratch")


def same(test: unittest.TestCase, actual: object, expected: object) -> None:
    """Compare two values."""
    test.assertEqual(actual, expected)


class Fixture(unittest.TestCase):
    """A package source, a configuration directory and the scripted tools."""

    def setUp(self) -> None:
        """Create the source, the configuration and a host with node and npm."""
        self.fs = DependencyFileSystem()
        for name, data in package_files().items():
            self.fs.add_file(SOURCE / name, data)
        self.fs.add_dir(CONFIG)
        self.fs.add_dir(HOME)
        self.tools = FakeTools(self.fs)
        self.runner = FakeProcessRunner()
        self.host = FakeHost(
            environ={"PATH": "/bin"},
            executables={"node": "/bin/node", "npm": "/bin/npm"},
            home=HOME,
        )

    def tearDown(self) -> None:
        """Every scripted child-process answer was used."""
        same(self, self.runner.responses, [])

    def script(self, count: int) -> None:
        """Script count tool answers."""
        self.runner.script(*[self.tools] * count)


class SandboxTest(Fixture):
    """The staging environment is isolated from user configuration."""

    def test_sandbox_strips_user_configuration_and_keeps_path(self) -> None:
        """Npm and Node.js settings are removed; home and caches live in work."""
        self.fs.add_dir(WORK)
        self.host.environment.update(
            {
                "npm_config_token": "private",
                "NPM_CONFIG_USERCONFIG": "/private",
                "npm_configx": "kept",
                "NODE_OPTIONS": "--require=x",
                "NODE_PATH": "/x",
                "NODE_COMPILE_CACHE": "/y",
                "CUSTOM": "retained",
            }
        )
        env = provisioning.sandbox_environment(self.fs, self.host, WORK)
        same(
            self,
            env,
            {
                "PATH": "/bin",
                "npm_configx": "kept",
                "CUSTOM": "retained",
                "HOME": "/work/home",
                "TMPDIR": "/work/tmp",
                "XDG_CACHE_HOME": "/work/cache",
                "XDG_CONFIG_HOME": "/work/config",
                "XDG_DATA_HOME": "/work/data",
                "PYTHONDONTWRITEBYTECODE": "1",
                "PLANNOTATOR_UPDATE_CHECK": "0",
                "NO_UPDATE_NOTIFIER": "1",
            },
        )
        same(
            self,
            self.fs.calls,
            [
                ("mkdir", WORK / "home", 0o777, False, False),
                ("mkdir", WORK / "tmp", 0o777, False, False),
                ("write_text", WORK / "user.npmrc"),
                ("write_text", WORK / "global.npmrc"),
            ],
        )
        same(self, self.fs.data(WORK / "user.npmrc"), b"")
        same(self, self.fs.data(WORK / "global.npmrc"), b"")


class StagingTest(Fixture):
    """npm installs the locked packages; the initializer makes the skill."""

    def stage(self, skill: Path = SKILL) -> tuple[Path, object]:
        """Stage into the work directory."""
        self.fs.add_dir(WORK)
        return provisioning.stage_packages(
            self.fs, self.runner, self.host, WORK, skill, "node", "npm", SOURCE
        )

    def test_real_entrypoint_arguments_and_custom_or_home_references(self) -> None:
        """The exact npm and initializer calls; the guide names the skill path."""
        self.script(2)
        stage, metadata = self.stage()
        same(self, stage, STAGE)
        same(self, metadata, source_metadata(self.fs, SOURCE))
        npm, init = self.runner.calls
        same(
            self,
            npm.argv,
            [
                "npm",
                "ci",
                "--ignore-scripts",
                "--no-audit",
                "--no-fund",
                "--registry=https://registry.npmjs.org/",
                "--cache=/work/npm-cache",
                "--userconfig=/work/user.npmrc",
                "--globalconfig=/work/global.npmrc",
            ],
        )
        same(self, (npm.cwd, npm.timeout, npm.capture), (STAGE, 180, True))
        same(
            self,
            init.argv,
            [
                "node",
                "/work/installation/node_modules/ui-ux-pro-max-cli/dist/index.js",
                "init",
                "--ai",
                "opencode",
                "--global",
                "--offline",
            ],
        )
        same(self, (init.cwd, (init.env or {})["HOME"]), (WORK, "/work/home"))
        same(
            self,
            self.fs.data(STAGE / "skill-source/SKILL.md"),
            b"Run /skills/ui-ux-pro-max/scripts/search.py\n",
        )
        same(self, self.fs.data(STAGE / "skill-source/scripts/search.py"), SEARCH)
        same(
            self, self.fs.data(STAGE / "package.json"), package_files()["package.json"]
        )
        self.assertNotIn(str(STAGE / "skill-source/sibling"), self.fs.names())
        same(
            self,
            [call for call in self.fs.calls if call[0] in {"copyfile", "copytree"}],
            [
                ("copyfile", SOURCE / "package.json", STAGE / "package.json"),
                ("copyfile", SOURCE / "package-lock.json", STAGE / "package-lock.json"),
                (
                    "copytree",
                    WORK / "home/.opencode/skills/ui-ux-pro-max",
                    STAGE / "skill-source",
                    False,
                    False,
                ),
            ],
        )
        self.setUp()
        self.script(2)
        self.stage(Path("/abc/ui-ux-pro-max"))
        same(
            self,
            self.fs.data(STAGE / "skill-source/SKILL.md"),
            b"Run /abc/ui-ux-pro-max/scripts/search.py\n",
        )
        self.setUp()
        self.script(2)
        self.stage(HOME / ".opencode/skills/ui-ux-pro-max")
        same(self, self.fs.data(STAGE / "skill-source/SKILL.md"), GUIDE)
        same(self, self.fs.encodings[-1], (None, None))

    def test_wrong_package_version_and_missing_generated_files(self) -> None:
        """A mismatched installed version or a missing skill file fails.

        Scenario: dependency-provisioning/provision/unit/negative
        """
        for name, version in ((n, v) for n in PINS for v in ("0.0.0", "9.9.9")):
            with self.subTest(name=name, version=version):
                self.setUp()
                self.tools.installed[name] = version
                self.script(1)
                with self.assertRaisesRegex(
                    DependencyError,
                    "^installed dependency does not match its version pin$",
                ):
                    self.stage()
        for missing in ("SKILL.md", "scripts/search.py"):
            with self.subTest(missing=missing):
                self.setUp()
                generated = WORK / "home/.opencode/skills/ui-ux-pro-max"

                def remove(
                    call: Call, missing: str = missing, generated: Path = generated
                ) -> ProcessResult:
                    result = self.tools(call)
                    del self.fs.nodes[generated / missing]
                    return result

                self.runner.script(self.tools, remove)
                with self.assertRaisesRegex(
                    DependencyError,
                    "^UI/UX initializer did not produce the requested skill$",
                ):
                    self.stage()


class ProvisionTest(Fixture):
    """The whole provision flow."""

    def provision(self, scratch: str | None = str(SCRATCH)) -> str:
        """Provision the configuration and skill."""
        return provisioning.provision(
            self.fs, self.runner, self.host, SOURCE, str(CONFIG), str(SKILL), scratch
        )

    def test_fresh_created_adopted_and_scratch_selection(self) -> None:
        """A fresh run creates both trees; an identical skill is adopted.

        Scenario: dependency-provisioning/provision/unit/positive
        """
        self.script(3)
        self.assertEqual(self.provision(), "provisioned")
        state = loads(self.fs.data(ROOT / "manifest.json"))
        expected_state = {
            "version": 1,
            "source": source_metadata(self.fs, SOURCE),
            "skill_dir": str(SKILL),
            "skill_created": True,
            "skill_files": snapshot(self.fs, SKILL),
            "files": {
                name: value
                for name, value in snapshot(self.fs, ROOT).items()
                if name != "manifest.json"
            },
        }
        same(self, state, expected_state)
        same(
            self,
            self.fs.data(ROOT / "manifest.json"),
            (dumps(expected_state, indent=2, sort_keys=True) + "\n").encode(),
        )
        same(self, self.fs.nodes[ROOT / "manifest.json"].perm, 0o600)
        same(
            self,
            [
                call
                for call in self.fs.calls
                if call[0] in {"temporary_directory", "temporary_cleanup"}
            ][:1],
            [("temporary_directory", SCRATCH, "dependency-provision-")],
        )
        self.assertIn(("mkdir", SCRATCH, 0o777, True, True), self.fs.calls)
        self.assertFalse(self.fs.exists(CONFIG / ".agent-harness-dependencies.lock"))
        same(
            self, [name for name in self.fs.names() if name.startswith("/scratch/")], []
        )
        skill = self.fs.data(SKILL / "SKILL.md")
        self.setUp()
        self.fs.add_file(SKILL / "SKILL.md", skill)
        self.fs.add_file(SKILL / "scripts/search.py", SEARCH)
        self.script(3)
        self.assertEqual(self.provision(), "provisioned (existing skill adopted)")
        self.assertFalse(
            field(loads(self.fs.data(ROOT / "manifest.json")), "skill_created")
        )

    def test_scratch_directory_selection(self) -> None:
        """Argument, then AGENT_HARNESS_SCRATCH_DIR, then the session directory."""
        cases: tuple[tuple[dict[str, str], str | None, Path], ...] = (
            ({}, None, Path("/temporary/opencode/dependencies")),
            ({"OPENCODE_SESSION_ID": "ses"}, None, Path("/temporary/opencode/ses")),
            (
                {"AGENT_HARNESS_SCRATCH_DIR": "/env", "OPENCODE_SESSION_ID": "ses"},
                None,
                Path("/env"),
            ),
            (
                {"AGENT_HARNESS_SCRATCH_DIR": ""},
                None,
                Path("/temporary/opencode/dependencies"),
            ),
            ({"AGENT_HARNESS_SCRATCH_DIR": "/env"}, "", Path("/env")),
            ({"AGENT_HARNESS_SCRATCH_DIR": "/env"}, "/argument", Path("/argument")),
        )
        for environ, argument, expected in cases:
            with self.subTest(environ=environ, argument=argument):
                self.setUp()
                self.host.environment.update(environ)
                self.script(3)
                self.provision(argument)
                self.assertIn(
                    ("temporary_directory", expected, "dependency-provision-"),
                    self.fs.calls,
                )

    def test_provision_existing_repeat_resume_missing_created_and_adopted(self) -> None:
        """A repeat resumes, restores a missing created skill, refuses the rest."""
        self.script(3)
        self.provision()
        self.script(1)
        self.assertEqual(self.provision(), "already provisioned")
        self.assertEqual(self.tools.installs, 1)
        saved = {
            name: node
            for name, node in self.fs.nodes.items()
            if name == SKILL or SKILL in name.parents
        }
        for name in saved:
            del self.fs.nodes[name]
        self.script(1)
        self.assertEqual(self.provision(), "already provisioned")
        self.assertTrue(self.fs.exists(SKILL / "SKILL.md"))
        manifest = ROOT / "manifest.json"
        state = cast("dict[str, object]", loads(self.fs.data(manifest)))
        self.fs.rmtree(SKILL)
        self.fs.add_file(manifest, dumps(dict(state, skill_created=False)).encode())
        self.fs.nodes[manifest].perm = 0o600
        self.script(1)
        with self.assertRaisesRegex(
            DependencyError,
            "^adopted skill is missing; restore it before reprovisioning$",
        ):
            self.provision()
        self.fs.add_file(
            manifest, dumps(dict(state, source={"different": True})).encode()
        )
        self.script(1)
        with self.assertRaisesRegex(
            DependencyError,
            "^dependency pins or source changed; "
            "remove the owned installation before upgrading$",
        ):
            self.provision()
        self.assertFalse(self.fs.exists(CONFIG / ".agent-harness-dependencies.lock"))

    def test_repeat_resumes_pending_root_and_skill_publications(self) -> None:
        """Interrupted root and skill publications are completed by a repeat."""
        self.script(3)
        self.fs.before(
            "link", Path("/skills/.agent-harness-stage-3/SKILL.md"), OSError("stop")
        )
        with self.assertRaisesRegex(OSError, "stop"):
            self.provision()
        self.assertTrue(self.fs.exists(SKILL / PUBLICATION_NAME))
        del self.fs.hooks["link", Path("/skills/.agent-harness-stage-3/SKILL.md")]
        self.script(1)
        self.assertEqual(self.provision(), "already provisioned")
        self.assertFalse(self.fs.exists(SKILL / PUBLICATION_NAME))
        same(self, self.fs.data(SKILL / "scripts/search.py"), SEARCH)

    def test_inputs_and_prerequisites_are_checked_in_order(self) -> None:
        """Paths first, then node, then the source metadata."""
        with self.assertRaisesRegex(DependencyError, "canonical"):
            provisioning.provision(
                self.fs, self.runner, self.host, SOURCE, "relative", str(SKILL), None
            )
        same(self, self.runner.calls, [])
        self.fs.add_file(SOURCE / "package.json", b'{"dependencies": {}}')
        self.tools.node = b"v18.0.0"
        self.script(1)
        with self.assertRaisesRegex(DependencyError, "Node.js 20"):
            self.provision()
        self.tools.node = b"v20.0.0"
        self.script(1)
        with self.assertRaisesRegex(DependencyError, "two exact version pins"):
            self.provision()
        same(self, [call for call in self.fs.calls if call[0] == "mkdir"], [])

    def test_publish_skill_pending_existing_and_new(self) -> None:
        """A pending skill is resumed; an existing one matched; a new one published."""
        source = Path("/skill-source")
        self.fs.add_file(source / "SKILL.md", b"skill")
        provisioning.publish_skill(self.fs, self.runner, self.host, source, SKILL)
        same(self, self.fs.data(SKILL / "SKILL.md"), b"skill")
        self.fs.calls.clear()
        provisioning.publish_skill(self.fs, self.runner, self.host, source, SKILL)
        self.assertNotIn("make_temp_dir", self.fs.methods())
        self.fs.add_file(SKILL / "SKILL.md", b"edited")
        with self.assertRaisesRegex(DependencyError, "differs or is incomplete"):
            provisioning.publish_skill(self.fs, self.runner, self.host, source, SKILL)
        self.fs.rmtree(SKILL)
        self.fs.add_link(SKILL, "/missing")
        with self.assertRaisesRegex(DependencyError, "physical"):
            provisioning.publish_skill(self.fs, self.runner, self.host, source, SKILL)

    def test_publish_new_skill_without_pending_journal(self) -> None:
        """A pending skill journal is resumed before matching."""
        source = Path("/skill-source")
        self.fs.add_file(source / "SKILL.md", b"skill")
        self.fs.before(
            "link", Path("/skills/.agent-harness-stage-1/SKILL.md"), OSError("stop")
        )
        with self.assertRaisesRegex(OSError, "stop"):
            provisioning.publish_skill(self.fs, self.runner, self.host, source, SKILL)
        del self.fs.hooks["link", Path("/skills/.agent-harness-stage-1/SKILL.md")]
        provisioning.publish_skill(self.fs, self.runner, self.host, source, SKILL)
        self.assertFalse(self.fs.exists(SKILL / PUBLICATION_NAME))
        same(self, self.fs.data(SKILL / "SKILL.md"), b"skill")


if __name__ == "__main__":
    unittest.main()
