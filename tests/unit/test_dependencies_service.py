# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The dependency use cases behind the inbound port."""

from __future__ import annotations

import unittest
from pathlib import Path
from typing import TYPE_CHECKING

from tests.fakes.dependencies_filesystem import DependencyFileSystem
from tests.fakes.dependencies_process import FakeHost, FakeProcessRunner, ok
from tests.fakes.dependencies_tools import FakeTools, package_files
from tools.dependencies.model import DependencyError
from tools.dependencies.service import DependencyService

if TYPE_CHECKING:
    from tools.dependencies.ports import DependencyUseCases

SOURCE = Path("/repo/dependencies")
CONFIG = Path("/config")
ROOT = CONFIG / ".agent-harness-dependencies"
LOCK = CONFIG / ".agent-harness-dependencies.lock"
SKILL = Path("/skills/ui-ux-pro-max")
FLAGS = b"--gate --json --result-file"
REPORT = {
    "node": {"ok": True, "version": "20.0.0"},
    "npm": {"ok": True, "version": "1.0.0"},
    "drawio": {"ok": False, "reason": "not on PATH; installation is required"},
    "plannotator": {"ok": True, "version": "1.0.0"},
    "python": {"ok": True, "version": "3.9.6"},
}


def same(test: unittest.TestCase, actual: object, expected: object) -> None:
    """Compare two values."""
    test.assertEqual(actual, expected)


class ServiceTest(unittest.TestCase):
    """Provision, check, remove, command and doctor over fakes."""

    def setUp(self) -> None:
        """Create the source, the configuration and the tools."""
        self.fs = DependencyFileSystem()
        for name, data in package_files().items():
            self.fs.add_file(SOURCE / name, data)
        self.fs.add_dir(CONFIG)
        self.tools = FakeTools(self.fs)
        self.runner = FakeProcessRunner()
        self.host = FakeHost(
            executables={
                name: "/bin/" + name for name in ("node", "npm", "plannotator")
            }
        )
        self.service: DependencyUseCases = DependencyService(
            self.fs, self.runner, self.host, SOURCE
        )

    def tearDown(self) -> None:
        """Every scripted child-process answer was used."""
        same(self, self.runner.responses, [])

    def provision(self) -> str:
        """Provision through the service."""
        self.runner.script(*[self.tools] * 3)
        return self.service.provision(str(CONFIG), str(SKILL), "/scratch")

    def doctor_answers(self) -> None:
        """Script the doctor's four answers (drawio is missing)."""
        self.runner.script(ok(b"v20.0.0"), ok(b"1.0.0"), ok(b"1.0.0"), ok(FLAGS))

    def test_command_is_pinned_local_entrypoint_not_npx(self) -> None:
        """The command runs the locally installed drawio entry with node.

        Scenario: dependency-provisioning/print-drawio-command/unit/positive
        """
        same(
            self,
            self.service.command("/config"),
            [
                "node",
                "/config/.agent-harness-dependencies/node_modules/@drawio/mcp/src/index.js",
            ],
        )
        same(
            self,
            self.service.command("/absent"),
            [
                "node",
                "/absent/.agent-harness-dependencies/node_modules/@drawio/mcp/src/index.js",
            ],
        )
        with self.assertRaisesRegex(DependencyError, "canonical"):
            self.service.command("relative")

    def test_doctor_reports_the_probes(self) -> None:
        """The doctor is the prerequisite report."""
        self.doctor_answers()
        same(self, self.service.doctor(), REPORT)

    def test_check_and_remove_missing_created_adopted_and_missing_skill(self) -> None:
        """Nothing provisioned, created, adopted and missing-skill removals.

        Scenario: dependency-provisioning/remove/unit/positive
        """
        self.doctor_answers()
        same(
            self,
            self.service.check(str(CONFIG), str(SKILL)),
            {"ownership": "not provisioned", "prerequisites": REPORT},
        )
        same(self, self.service.remove(str(CONFIG), str(SKILL)), "not provisioned")
        self.assertEqual(self.provision(), "provisioned")
        self.doctor_answers()
        same(
            self,
            self.service.check(str(CONFIG), str(SKILL)),
            {"ownership": "safe to remove", "prerequisites": REPORT},
        )
        same(self, self.service.remove(str(CONFIG), str(SKILL)), "removed")
        self.assertFalse(self.fs.exists(ROOT))
        self.assertFalse(self.fs.exists(SKILL))
        self.assertFalse(self.fs.exists(LOCK))
        self.provision()
        self.fs.rmtree(SKILL)
        same(self, self.service.remove(str(CONFIG), str(SKILL)), "removed")
        self.assertFalse(self.fs.exists(ROOT))
        self.assertFalse(self.fs.exists(LOCK))

    def test_adopted_skill_is_never_removed(self) -> None:
        """An adopted skill stays when the runtime is removed."""
        self.provision()
        guide = self.fs.data(SKILL / "SKILL.md")
        self.service.remove(str(CONFIG), str(SKILL))
        self.fs.add_file(SKILL / "SKILL.md", guide)
        self.fs.add_file(SKILL / "scripts/search.py", b"print('search')\n")
        self.assertEqual(self.provision(), "provisioned (existing skill adopted)")
        self.fs.add_file(SKILL / "SKILL.md", b"user edit")
        same(self, self.service.remove(str(CONFIG), str(SKILL)), "removed")
        same(self, self.fs.data(SKILL / "SKILL.md"), b"user edit")
        self.assertFalse(self.fs.exists(ROOT))

    def test_check_and_remove_reject_invalid_paths_and_held_lock(self) -> None:
        """Invalid locations and a held lock stop before any removal."""
        for method in (self.service.check, self.service.remove):
            with self.subTest(method=method.__name__):
                with self.assertRaisesRegex(DependencyError, "separate"):
                    method(str(CONFIG), str(CONFIG))
                self.fs.add_dir(LOCK)
                with self.assertRaisesRegex(DependencyError, "locked"):
                    method(str(CONFIG), str(SKILL))
                self.fs.rmdir(LOCK)


if __name__ == "__main__":
    unittest.main()
