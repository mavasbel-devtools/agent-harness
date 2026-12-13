"""Exercise the real installer composition root in a disposable user environment."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[2]
SCRATCH = Path(
    "/private/var/folders/_m/jyv5nmsn4y305mjjcm_4fq240000gn/T/opencode/"
    "ses_d96dccc4effe3mqMtuAOzCRoFM/installer-e2e"
)


def inventory(root):
    """Compare every entry, mode, file digest and link without following links."""
    result = {}
    for parent, directories, files in os.walk(root, followlinks=False):
        for name in sorted(directories + files):
            path = Path(parent) / name
            mode = stat.S_IMODE(path.lstat().st_mode)
            if path.is_symlink():
                value = ("link", mode, os.readlink(path))
            elif path.is_dir():
                value = ("directory", mode)
            else:
                value = ("file", mode, hashlib.sha256(path.read_bytes()).hexdigest())
            result[path.relative_to(root).as_posix()] = value
    return result


def fixture_jsonc(path):
    # The fixture uses whole-line comments only; leave all string values intact.
    text = re.sub(r"(?m)^\s*//[^\n]*", "", path.read_text())
    return json.loads(re.sub(r",\s*([}\]])", r"\1", text))


@unittest.skipUnless(
    os.environ.get("DEPENDENCIES_LIVE") == "1",
    "set DEPENDENCIES_LIVE=1 for real host tools and public npm downloads",
)
class FullInstallerDependenciesTest(unittest.TestCase):
    def test_full_install_search_offline_repeat_reject_edits_and_uninstall(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="composition-root-", dir=SCRATCH) as temporary:
            work = Path(temporary).resolve()
            home = work / "home"
            xdg = work / "config"
            config = xdg / "opencode"
            skill = home / ".opencode/skills/ui-ux-pro-max"
            runtime = config / ".agent-harness-dependencies"
            for directory in (home, config, work / "tmp", work / "cache", skill.parent):
                directory.mkdir(parents=True, exist_ok=True)
            document = config / "opencode.jsonc"
            document.write_text('{\n  // original user comment\n  "theme": "original-theme"\n}\n')
            unrelated_asset = config / "user-notes.txt"
            unrelated_asset.write_bytes(b"not owned by the harness\n")
            sibling = skill.parent / "user-skill"
            sibling.mkdir()
            (sibling / "SKILL.md").write_bytes(b"preexisting unrelated skill\n")
            sibling_before = inventory(sibling)
            for name in ("user.npmrc", "global.npmrc"):
                (work / name).write_text("")
            env = {
                key: value for key, value in os.environ.items()
                if not key.lower().startswith("npm_config_")
                and key not in ("NODE_OPTIONS", "NODE_PATH", "NODE_COMPILE_CACHE",
                                "PYTHONPYCACHEPREFIX", "PYTHONDONTWRITEBYTECODE")
            }
            env.update(
                HOME=str(home), XDG_CONFIG_HOME=str(xdg), XDG_CACHE_HOME=str(work / "cache"),
                XDG_DATA_HOME=str(work / "data"), TMPDIR=str(work / "tmp"),
                AGENT_HARNESS_UI_SKILL_DIR=str(skill), UI_SKILL_DIR=str(skill),
                AGENT_HARNESS_SCRATCH_DIR=str(work / "provision-scratch"),
                NPM_CONFIG_CACHE=str(work / "cache/npm"),
                NPM_CONFIG_USERCONFIG=str(work / "user.npmrc"),
                NPM_CONFIG_GLOBALCONFIG=str(work / "global.npmrc"),
                PLANNOTATOR_UPDATE_CHECK="0", NO_UPDATE_NOTIFIER="1",
                PYTHONDONTWRITEBYTECODE="1",
            )

            def run(command, environment=None, expected=0, timeout=300):
                result = subprocess.run(
                    command, cwd=work, env=environment or env,
                    capture_output=True, text=True, timeout=timeout,
                )
                self.assertEqual(result.returncode, expected, result.stderr)
                return result

            # Probe the actual host executables, never a replacement or UI action.
            for name in ("node", "npm", "drawio", "plannotator"):
                executable = shutil.which(name, path=env.get("PATH"))
                self.assertIsNotNone(executable, name + " must be installed on the host")
                self.assertRegex(run([executable, "--version"], timeout=30).stdout, r"\d+\.\d+\.\d+")
                if name == "drawio":
                    run([executable, "--help"], timeout=30)
                elif name == "plannotator":
                    help_text = run([executable, "annotate", "--help"], timeout=30).stdout
                    for flag in ("--gate", "--json", "--result-file"):
                        self.assertIn(flag, help_text)

            install = ["/bin/sh", str(REPO / "install.sh")]
            uninstall = ["/bin/sh", str(REPO / "uninstall.sh")]
            run(install)
            sources = {
                path.relative_to(REPO / "opencode").as_posix(): path
                for path in (REPO / "opencode").rglob("*")
                if path.is_file() and path.name != ".DS_Store"
            }
            self.assertTrue(sources)
            for relative, source in sources.items():
                self.assertEqual((config / relative).read_bytes(), source.read_bytes(), relative)
            installed_list = config / ".agent-harness-installed"
            expected_list = [
                hashlib.sha256(source.read_bytes()).hexdigest() + "  " + relative
                for relative, source in sorted(sources.items())
            ]
            self.assertEqual(installed_list.read_text().splitlines(), expected_list)
            settings = fixture_jsonc(document)
            self.assertEqual(settings["default_agent"], "workflow-planner")
            for name in ("plan", "build"):
                self.assertIs(settings["agents"][name]["disabled"], True)
            drawio = settings["mcp"]["servers"]["drawio"]
            self.assertEqual(drawio, {
                "type": "local", "disabled": True,
                "command": ["node", str(runtime / "node_modules/@drawio/mcp/src/index.js")],
            })
            self.assertTrue(Path(drawio["command"][1]).is_file())
            self.assertEqual(settings["theme"], "original-theme")
            self.assertIn("// original user comment", document.read_text())
            pins = json.loads((REPO / "dependencies/package.json").read_text())["dependencies"]
            manifest = json.loads((runtime / "manifest.json").read_text())
            self.assertEqual(manifest["source"]["pins"], pins)
            self.assertIs(manifest["skill_created"], True)
            self.assertEqual(manifest["skill_dir"], str(skill))
            for name, version in pins.items():
                package = json.loads((runtime / "node_modules" / name / "package.json").read_text())
                self.assertEqual(package["version"], version)
            for name in ("package.json", "package-lock.json"):
                self.assertEqual((runtime / name).read_bytes(), (REPO / "dependencies" / name).read_bytes())
            self.assertEqual(inventory(skill), inventory(runtime / "skill-source"))
            self.assertTrue((skill / "scripts/search.py").is_file())
            self.assertIn("~/.opencode/skills/ui-ux-pro-max/scripts/search.py", (skill / "SKILL.md").read_text())
            self.assertEqual(sorted(path.name for path in skill.parent.iterdir()), ["ui-ux-pro-max", "user-skill"])

            # Ordinary Python usage must be removable; do not suppress its bytecode.
            search_env = env.copy()
            search_env.pop("PYTHONDONTWRITEBYTECODE", None)
            search_env.pop("PYTHONPYCACHEPREFIX", None)
            search = run([
                sys.executable, "-X", "pycache_prefix=", str(skill / "scripts/search.py"),
                "keyboard focus", "--domain", "ux",
            ], environment=search_env, timeout=30)
            self.assertIn("focus", search.stdout.lower())
            self.assertTrue(list((skill / "scripts/__pycache__").glob("*.pyc")))

            # Deny external npm traffic without replacing any executable.
            offline = env.copy()
            offline.update(NPM_CONFIG_OFFLINE="true", NO_PROXY="", no_proxy="")
            for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
                offline[key] = "http://127.0.0.1:9"
            before_repeat = (inventory(config), inventory(skill.parent))
            run(install, environment=offline)
            self.assertEqual((inventory(config), inventory(skill.parent)), before_repeat)
            self.assertEqual(installed_list.read_text().splitlines(), expected_list)

            installed_config = document.read_bytes()
            self.assertEqual(document.read_text().count('"workflow-planner"'), 1)
            document.write_bytes(installed_config.replace(b'"workflow-planner"', b'"user-agent"', 1))
            changed_config = (inventory(config), inventory(skill.parent))
            run(uninstall, expected=1)
            self.assertEqual((inventory(config), inventory(skill.parent)), changed_config)
            document.write_bytes(installed_config)

            guide = skill / "SKILL.md"
            installed_guide = guide.read_bytes()
            guide.write_bytes(installed_guide + b"\nUser changed the created skill.\n")
            changed_skill = (inventory(config), inventory(skill.parent))
            run(uninstall, expected=1)
            self.assertEqual((inventory(config), inventory(skill.parent)), changed_skill)
            guide.write_bytes(installed_guide)

            # Keep post-install user changes while releasing only owned fields.
            document.write_text(document.read_text().replace(
                '"theme": "original-theme"',
                '"theme": "original-theme",\n  // added after install\n  "username": "local-fixture"',
                1,
            ))
            run(uninstall)
            self.assertEqual(fixture_jsonc(document), {"theme": "original-theme", "username": "local-fixture"})
            self.assertIn("// original user comment", document.read_text())
            self.assertIn("// added after install", document.read_text())
            self.assertEqual(unrelated_asset.read_bytes(), b"not owned by the harness\n")
            self.assertEqual(inventory(sibling), sibling_before)
            for relative in sources:
                self.assertFalse((config / relative).exists(), relative)
            for path in (runtime, skill, installed_list, config / ".agent-harness-workflow-state.json"):
                self.assertFalse(path.exists(), str(path))
            self.assertEqual(
                {path.relative_to(config).as_posix() for path in config.rglob("*") if path.is_file()},
                {"opencode.jsonc", "user-notes.txt"},
            )
            after_uninstall = (inventory(config), inventory(skill.parent))
            run(uninstall)
            self.assertEqual((inventory(config), inventory(skill.parent)), after_uninstall)


if __name__ == "__main__":
    unittest.main()
