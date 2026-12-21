"""Exercise the real installer composition root in a disposable user environment."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Callable, cast

REPO = Path(__file__).resolve().parents[2]
DISABLED = True
LIVE_ONLY: Callable[[type[unittest.TestCase]], type[unittest.TestCase]] = (
    unittest.skipUnless(
        os.environ.get("DEPENDENCIES_LIVE") == "1",
        "set DEPENDENCIES_LIVE=1 for real host tools and public npm downloads",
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


def text(value: object) -> str:
    """Return the JSON string value."""
    return cast("str", value)


def inventory(root: Path) -> dict[str, tuple[object, ...]]:
    """Compare every entry, mode, file digest and link without following links."""
    result: dict[str, tuple[object, ...]] = {}
    for parent, directories, files in os.walk(root, followlinks=False):
        for name in sorted(directories + files):
            path = Path(parent) / name
            mode = stat.S_IMODE(path.lstat().st_mode)
            value: tuple[object, ...]
            if path.is_symlink():
                value = ("link", mode, path.readlink().as_posix())
            elif path.is_dir():
                value = ("directory", mode)
            else:
                value = ("file", mode, hashlib.sha256(path.read_bytes()).hexdigest())
            result[path.relative_to(root).as_posix()] = value
    return result


def fixture_jsonc(path: Path) -> dict[str, object]:
    """Parse the fixture's whole-line-comment JSONC without altering strings."""
    # The fixture uses whole-line comments only; leave all string values intact.
    raw = re.sub(r"(?m)^\s*//[^\n]*", "", path.read_text())
    return mapping(loads(re.sub(r",\s*([}\]])", r"\1", raw)))


@LIVE_ONLY
class FullInstallerDependenciesTest(unittest.TestCase):
    """Install, repeat, reject edits and uninstall through the real scripts."""

    def setUp(self) -> None:
        """Create the disposable user environment the scenario steps share."""
        self.temporary = tempfile.TemporaryDirectory(
            prefix="agent-harness-composition-root-"
        )
        self.addCleanup(self.temporary.cleanup)
        self.work = Path(self.temporary.name).resolve()
        self.home = self.work / "home"
        xdg = self.work / "config"
        self.config = xdg / "opencode"
        self.skill = self.home / ".opencode/skills/ui-ux-pro-max"
        self.runtime = self.config / ".agent-harness-dependencies"
        for directory in (
            self.home,
            self.config,
            self.work / "tmp",
            self.work / "cache",
            self.skill.parent,
        ):
            directory.mkdir(parents=True, exist_ok=True)
        self.document = self.config / "opencode.jsonc"
        self.document.write_text(
            '{\n  // original user comment\n  "theme": "original-theme"\n}\n'
        )
        self.unrelated_asset = self.config / "user-notes.txt"
        self.unrelated_asset.write_bytes(b"not owned by the harness\n")
        self.sibling = self.skill.parent / "user-skill"
        self.sibling.mkdir()
        (self.sibling / "SKILL.md").write_bytes(b"preexisting unrelated skill\n")
        self.sibling_before = inventory(self.sibling)
        for name in ("user.npmrc", "global.npmrc"):
            (self.work / name).write_text("")
        self.env: dict[str, str] = {
            key: value
            for key, value in os.environ.items()
            if not key.lower().startswith("npm_config_")
            and key
            not in (
                "NODE_OPTIONS",
                "NODE_PATH",
                "NODE_COMPILE_CACHE",
                "PYTHONPYCACHEPREFIX",
                "PYTHONDONTWRITEBYTECODE",
            )
        }
        self.env.update(
            HOME=str(self.home),
            XDG_CONFIG_HOME="config",
            XDG_CACHE_HOME=str(self.work / "cache"),
            XDG_DATA_HOME=str(self.work / "data"),
            TMPDIR=str(self.work / "tmp"),
            AGENT_HARNESS_UI_SKILL_DIR=str(self.skill),
            UI_SKILL_DIR=str(self.skill),
            AGENT_HARNESS_SCRATCH_DIR=str(self.work / "provision-scratch"),
            NPM_CONFIG_CACHE=str(self.work / "cache/npm"),
            NPM_CONFIG_USERCONFIG=str(self.work / "user.npmrc"),
            NPM_CONFIG_GLOBALCONFIG=str(self.work / "global.npmrc"),
            PLANNOTATOR_UPDATE_CHECK="0",
            NO_UPDATE_NOTIFIER="1",
            PYTHONDONTWRITEBYTECODE="1",
        )

    def run_command(
        self,
        command: list[str],
        *,
        environment: dict[str, str] | None = None,
        expected: int = 0,
        timeout: int = 300,
    ) -> subprocess.CompletedProcess[str]:
        """Run one fixture-owned command and require its exit status."""
        result = subprocess.run(
            command,
            cwd=self.work,
            env=environment or self.env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        return result

    def probe_host_tools(self) -> None:
        """Probe the actual host executables, never a replacement or UI action."""
        for name in ("node", "npm", "drawio", "plannotator"):
            executable = shutil.which(name, path=self.env.get("PATH"))
            self.assertIsNotNone(executable, name + " must be installed on the host")
            executable_path = cast("str", executable)
            self.assertRegex(
                self.run_command([executable_path, "--version"], timeout=30).stdout,
                r"\d+\.\d+\.\d+",
            )
            if name == "drawio":
                self.run_command([executable_path, "--help"], timeout=30)
            elif name == "plannotator":
                help_text = self.run_command(
                    [executable_path, "annotate", "--help"], timeout=30
                ).stdout
                for flag in ("--gate", "--json", "--result-file"):
                    self.assertIn(flag, help_text)

    def install_and_verify_payload(self) -> None:
        """Install once and verify every installed file and owned setting."""
        install = ["/bin/sh", str(REPO / "install.sh")]
        self.run_command(install)
        sources = {
            path.relative_to(REPO / "opencode").as_posix(): path
            for path in (REPO / "opencode").rglob("*")
            if path.is_file() and path.name != ".DS_Store"
        }
        self.assertTrue(sources)
        for relative, source in sources.items():
            self.assertEqual(
                (self.config / relative).read_bytes(), source.read_bytes(), relative
            )
        installed_list = self.config / ".agent-harness-installed"
        expected_list = [
            hashlib.sha256(source.read_bytes()).hexdigest() + "  " + relative
            for relative, source in sorted(sources.items())
        ]
        self.assertEqual(installed_list.read_text().splitlines(), expected_list)
        settings = fixture_jsonc(self.document)
        self.assertEqual(field(settings, "default_agent"), "workflow-planner")
        for name in ("plan", "build"):
            self.assertIs(field(settings, "agents", name, "disabled"), DISABLED)
        drawio = field(settings, "mcp", "servers", "drawio")
        expected_drawio: dict[str, object] = {
            "type": "local",
            "disabled": True,
            "command": [
                "node",
                str(self.runtime / "node_modules/@drawio/mcp/src/index.js"),
            ],
        }
        self.assertEqual(drawio, expected_drawio)
        self.assertTrue(Path(text(field(drawio, "command", 1))).is_file())
        self.assertEqual(field(settings, "theme"), "original-theme")
        self.assertIn("// original user comment", self.document.read_text())
        pins = mapping(
            field(
                loads((REPO / "dependencies/package.json").read_text()), "dependencies"
            )
        )
        manifest = loads((self.runtime / "manifest.json").read_text())
        self.assertEqual(field(manifest, "source", "pins"), pins)
        self.assertIs(field(manifest, "skill_created"), DISABLED)
        self.assertEqual(field(manifest, "skill_dir"), str(self.skill))
        for name, version in pins.items():
            package = loads(
                (self.runtime / "node_modules" / name / "package.json").read_text()
            )
            self.assertEqual(field(package, "version"), version)
        for name in ("package.json", "package-lock.json"):
            self.assertEqual(
                (self.runtime / name).read_bytes(),
                (REPO / "dependencies" / name).read_bytes(),
            )
        self.assertEqual(
            inventory(self.skill), inventory(self.runtime / "skill-source")
        )
        self.assertTrue((self.skill / "scripts/search.py").is_file())
        self.assertIn(
            "~/.opencode/skills/ui-ux-pro-max/scripts/search.py",
            (self.skill / "SKILL.md").read_text(),
        )
        expected_names: list[str] = ["ui-ux-pro-max", "user-skill"]
        names = sorted(path.name for path in self.skill.parent.iterdir())
        self.assertEqual(names, expected_names)

    def search_repeat_and_reject_edits(self) -> None:
        """Use the skill, repeat offline, then reject both user edits."""
        install = ["/bin/sh", str(REPO / "install.sh")]
        uninstall = ["/bin/sh", str(REPO / "uninstall.sh")]
        installed_list = self.config / ".agent-harness-installed"
        expected_list = installed_list.read_text().splitlines()
        # Ordinary Python usage must be removable; do not suppress its bytecode.
        search_env = self.env.copy()
        search_env.pop("PYTHONDONTWRITEBYTECODE", None)
        search_env.pop("PYTHONPYCACHEPREFIX", None)
        search = self.run_command(
            [
                sys.executable,
                "-X",
                "pycache_prefix=",
                str(self.skill / "scripts/search.py"),
                "keyboard focus",
                "--domain",
                "ux",
            ],
            environment=search_env,
            timeout=30,
        )
        self.assertIn("focus", search.stdout.lower())
        compiled = list((self.skill / "scripts/__pycache__").glob("*.pyc"))
        self.assertTrue(compiled)

        # Deny external npm traffic without replacing any executable.
        offline = self.env.copy()
        offline.update(NPM_CONFIG_OFFLINE="true", NO_PROXY="", no_proxy="")
        for key in (
            "HTTP_PROXY",
            "HTTPS_PROXY",
            "ALL_PROXY",
            "http_proxy",
            "https_proxy",
            "all_proxy",
        ):
            offline[key] = "http://127.0.0.1:9"
        before_repeat = (inventory(self.config), inventory(self.skill.parent))
        self.run_command(install, environment=offline)
        self.assertEqual(
            (inventory(self.config), inventory(self.skill.parent)), before_repeat
        )
        self.assertEqual(installed_list.read_text().splitlines(), expected_list)

        installed_config = self.document.read_bytes()
        self.assertEqual(self.document.read_text().count('"workflow-planner"'), 1)
        self.document.write_bytes(
            installed_config.replace(b'"workflow-planner"', b'"user-agent"', 1)
        )
        changed_config = (inventory(self.config), inventory(self.skill.parent))
        self.run_command(uninstall, expected=1)
        self.assertEqual(
            (inventory(self.config), inventory(self.skill.parent)), changed_config
        )
        self.document.write_bytes(installed_config)

        guide = self.skill / "SKILL.md"
        installed_guide = guide.read_bytes()
        guide.write_bytes(installed_guide + b"\nUser changed the created skill.\n")
        changed_skill = (inventory(self.config), inventory(self.skill.parent))
        self.run_command(uninstall, expected=1)
        self.assertEqual(
            (inventory(self.config), inventory(self.skill.parent)), changed_skill
        )
        guide.write_bytes(installed_guide)

    def uninstall_and_verify_cleanup(self) -> None:
        """Uninstall and verify user content survives while owned content goes."""
        uninstall = ["/bin/sh", str(REPO / "uninstall.sh")]
        sources = {
            path.relative_to(REPO / "opencode").as_posix(): path
            for path in (REPO / "opencode").rglob("*")
            if path.is_file() and path.name != ".DS_Store"
        }
        installed_list = self.config / ".agent-harness-installed"
        # Keep post-install user changes while releasing only owned fields.
        self.document.write_text(
            self.document.read_text().replace(
                '"theme": "original-theme"',
                '"theme": "original-theme",\n  // added after install\n'
                '  "username": "local-fixture"',
                1,
            )
        )
        self.run_command(uninstall)
        expected_settings: dict[str, object] = {
            "theme": "original-theme",
            "username": "local-fixture",
        }
        self.assertEqual(fixture_jsonc(self.document), expected_settings)
        self.assertIn("// original user comment", self.document.read_text())
        self.assertIn("// added after install", self.document.read_text())
        self.assertEqual(
            self.unrelated_asset.read_bytes(), b"not owned by the harness\n"
        )
        self.assertEqual(inventory(self.sibling), self.sibling_before)
        for relative in sources:
            self.assertFalse((self.config / relative).exists(), relative)
        for path in (
            self.runtime,
            self.skill,
            installed_list,
            self.config / ".agent-harness-workflow-state.json",
        ):
            self.assertFalse(path.exists(), str(path))
        remaining = {
            path.relative_to(self.config).as_posix()
            for path in self.config.rglob("*")
            if path.is_file()
        }
        expected_files: set[str] = {"opencode.jsonc", "user-notes.txt"}
        self.assertEqual(remaining, expected_files)
        after_uninstall = (inventory(self.config), inventory(self.skill.parent))
        self.run_command(uninstall)
        self.assertEqual(
            (inventory(self.config), inventory(self.skill.parent)), after_uninstall
        )

    def test_full_install_search_offline_repeat_reject_edits_and_uninstall(
        self,
    ) -> None:
        """Install, repeat, reject an edit and uninstall through install.sh.

        Scenario: installation/install-everything/e2e/positive
        """
        self.probe_host_tools()
        self.install_and_verify_payload()
        self.search_repeat_and_reject_edits()
        self.uninstall_and_verify_cleanup()


if __name__ == "__main__":
    unittest.main()
