"""Real dependency CLI lifecycle; no mocks or replacement executables."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Callable, cast

HELPER = Path(__file__).resolve().parents[2] / "tools/manage_dependencies.py"
LIVE_ONLY: Callable[[type[unittest.TestCase]], type[unittest.TestCase]] = (
    unittest.skipUnless(
        os.environ.get("DEPENDENCIES_LIVE") == "1",
        "set DEPENDENCIES_LIVE=1 for public npm downloads",
    )
)


def loads(data: str | bytes) -> object:
    """Return the parsed JSON value without exposing json's Any type."""
    return cast("object", json.loads(data))


def field(value: object, *keys: str | int) -> object:
    """Index nested JSON objects (str keys) and arrays (int keys)."""
    for key in keys:
        if isinstance(key, int):
            value = cast("list[object]", value)[key]
        else:
            value = cast("dict[str, object]", value)[key]
    return value


def mapping(value: object) -> dict[str, object]:
    """Return the JSON object value as a string-keyed mapping."""
    return cast("dict[str, object]", value)


def array(value: object) -> list[object]:
    """Return the JSON array value as a list."""
    return cast("list[object]", value)


def text(value: object) -> str:
    """Return the JSON string value."""
    return cast("str", value)


@LIVE_ONLY
class DependencyCliTest(unittest.TestCase):
    """Exercise the real dependency launcher through its command line."""

    def setUp(self) -> None:
        """Create the fixture-only home, config, fake host tools and environment."""
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.work = Path(self.temporary.name).resolve()
        self.config = self.work / "config"
        self.config.mkdir()
        self.skill = self.work / "home/.opencode/skills/ui-ux-pro-max"
        self.unrelated = self.config / "opencode.jsonc"
        self.unrelated.write_text(
            '{"mcp":{"servers":{"drawio":{"type":"local","command":["existing"]}}}}'
        )
        self.before = self.unrelated.read_bytes()
        self.fake_bin = self.work / "bin"
        self.fake_bin.mkdir()
        for name in ("drawio", "plannotator"):
            executable = self.fake_bin / name
            executable.write_text(
                '#!/bin/sh\ncase "$*" in\n'
                '"annotate --help") echo "--gate --json --result-file" ;;\n'
                '"--version") echo "32.8.0" ;;\n*) exit 99 ;;\nesac\n'
            )
            executable.chmod(0o700)
        self.env = os.environ.copy()
        self.env.update(
            HOME=str(self.work / "home"),
            PATH=str(self.fake_bin) + os.pathsep + self.env["PATH"],
            PYTHONDONTWRITEBYTECODE="1",
            AGENT_HARNESS_SCRATCH_DIR=str(self.work / "scratch"),
        )

    def call(
        self, action: str, *, success: bool = True
    ) -> subprocess.CompletedProcess[str]:
        """Run the real launcher for one action and require its exit status."""
        command = [
            sys.executable,
            "-B",
            str(HELPER),
            action,
            "--config-dir",
            str(self.config),
        ]
        if action not in ("command", "doctor"):
            command += ["--skill-dir", str(self.skill)]
        result = subprocess.run(
            command,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
        return result

    def invoke(self, action: str) -> object:
        """Run the launcher successfully and return its parsed JSON report."""
        return loads(self.call(action).stdout)

    def provision_and_search(self) -> None:
        """Provision once, use the skill, and provision again idempotently."""
        self.assertEqual(field(self.invoke("provision"), "result"), "provisioned")
        search_env = self.env.copy()
        search_env.pop("PYTHONDONTWRITEBYTECODE", None)
        search_env.pop("PYTHONPYCACHEPREFIX", None)
        search = subprocess.run(
            [
                sys.executable,
                "-X",
                "pycache_prefix=",
                str(self.skill / "scripts/search.py"),
                "keyboard focus",
                "--domain",
                "ux",
            ],
            env=search_env,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(search.returncode, 0, search.stderr)
        compiled = list((self.skill / "scripts/__pycache__").glob("*.pyc"))
        self.assertTrue(compiled)
        self.assertEqual(
            field(self.invoke("provision"), "result"), "already provisioned"
        )
        expected_names: list[str] = ["ui-ux-pro-max"]
        names = sorted(path.name for path in self.skill.parent.iterdir())
        self.assertEqual(names, expected_names)

    def tamper_and_remove(self) -> None:
        """Check, reject a tampered removal, remove, adopt, then fail cleanly."""
        guide = (self.skill / "SKILL.md").read_text()
        self.assertIn("~/.opencode/skills/ui-ux-pro-max/scripts/search.py", guide)
        adoption_source = self.work / "preexisting-copy"
        shutil.copytree(self.skill, adoption_source)
        command = array(self.invoke("command"))
        self.assertEqual(text(command[0]), "node")
        self.assertTrue(Path(text(command[1])).is_file())
        self.assertEqual(
            field(self.invoke("check"), "result", "ownership"), "safe to remove"
        )
        report = mapping(self.invoke("doctor"))
        self.assertTrue(all(field(value, "ok") for value in report.values()))
        guide_file = self.skill / "SKILL.md"
        original = guide_file.read_bytes()
        guide_file.write_text("changed by user")
        self.call("check", success=False)
        self.call("remove", success=False)
        self.assertTrue(Path(text(command[1])).exists())
        self.assertEqual(guide_file.read_text(), "changed by user")
        guide_file.write_bytes(original)
        self.assertEqual(field(self.invoke("remove"), "result"), "removed")
        self.assertFalse(self.skill.exists())
        self.assertFalse((self.config / ".agent-harness-dependencies").exists())
        self.assertEqual(self.unrelated.read_bytes(), self.before)
        self.assertEqual(field(self.invoke("remove"), "result"), "not provisioned")
        shutil.copytree(adoption_source, self.skill)
        self.assertEqual(
            field(self.invoke("provision"), "result"),
            "provisioned (existing skill adopted)",
        )
        self.assertEqual(field(self.invoke("remove"), "result"), "removed")
        self.assertEqual((self.skill / "SKILL.md").read_text(), guide)
        # A missing host executable is a CLI error before publishing a runtime.
        self.env["PATH"] = str(self.fake_bin)
        failure = self.call("provision", success=False)
        self.assertIn("node is required", failure.stderr)
        self.assertFalse((self.config / ".agent-harness-dependencies").exists())
        self.assertEqual((self.skill / "SKILL.md").read_text(), guide)

    def test_real_cli_provision_repeat_check_command_tamper_and_remove(self) -> None:
        """Provision, repeat, use, check, reject a tampered removal, then remove.

        Scenario: dependency-provisioning/provision/e2e/positive
        Scenario: dependency-provisioning/check-removal-safety/e2e/positive
        Scenario: dependency-provisioning/print-drawio-command/e2e/positive
        Scenario: dependency-provisioning/remove/e2e/negative
        """
        self.provision_and_search()
        self.tamper_and_remove()


if __name__ == "__main__":
    unittest.main()
