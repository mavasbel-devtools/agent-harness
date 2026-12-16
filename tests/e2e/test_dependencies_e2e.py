import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


HELPER = Path(__file__).resolve().parents[2] / "tools/manage_dependencies.py"


@unittest.skipUnless(os.environ.get("DEPENDENCIES_LIVE") == "1", "set DEPENDENCIES_LIVE=1 for public npm downloads")
class DependencyCliTest(unittest.TestCase):
    def test_real_cli_provision_repeat_check_command_tamper_and_remove(self):
        """Provision, repeat, use, check, reject a tampered removal, then remove.

        Scenario: dependency-provisioning/provision/e2e/positive
        Scenario: dependency-provisioning/check-removal-safety/e2e/positive
        Scenario: dependency-provisioning/print-drawio-command/e2e/positive
        Scenario: dependency-provisioning/remove/e2e/negative
        """
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary).resolve()
            config = work / "config"
            config.mkdir()
            skill = work / "home/.opencode/skills/ui-ux-pro-max"
            unrelated = config / "opencode.jsonc"
            unrelated.write_text('{"mcp":{"servers":{"drawio":{"type":"local","command":["existing"]}}}}')
            before = unrelated.read_bytes()
            fake_bin = work / "bin"
            fake_bin.mkdir()
            for name in ("drawio", "plannotator"):
                executable = fake_bin / name
                executable.write_text('#!/bin/sh\ncase "$*" in\n'
                                      '"annotate --help") echo "--gate --json --result-file" ;;\n'
                                      '"--version") echo "32.8.0" ;;\n*) exit 99 ;;\nesac\n')
                executable.chmod(0o700)
            env = os.environ.copy()
            env.update(HOME=str(work / "home"), PATH=str(fake_bin) + os.pathsep + env["PATH"],
                       PYTHONDONTWRITEBYTECODE="1", AGENT_HARNESS_SCRATCH_DIR=str(work / "scratch"))

            def invoke(action, success=True):
                command = [sys.executable, "-B", str(HELPER), action, "--config-dir", str(config)]
                if action not in ("command", "doctor"):
                    command += ["--skill-dir", str(skill)]
                result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=180)
                self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
                return json.loads(result.stdout) if success else result

            self.assertEqual(invoke("provision")["result"], "provisioned")
            search_env = env.copy()
            search_env.pop("PYTHONDONTWRITEBYTECODE", None)
            search_env.pop("PYTHONPYCACHEPREFIX", None)
            search = subprocess.run([sys.executable, "-X", "pycache_prefix=", str(skill / "scripts/search.py"), "keyboard focus", "--domain", "ux"],
                                    env=search_env, capture_output=True, text=True, timeout=30)
            self.assertEqual(search.returncode, 0, search.stderr)
            self.assertTrue(list((skill / "scripts/__pycache__").glob("*.pyc")))
            self.assertEqual(invoke("provision")["result"], "already provisioned")
            self.assertEqual(sorted(path.name for path in skill.parent.iterdir()), ["ui-ux-pro-max"])
            guide = (skill / "SKILL.md").read_text()
            self.assertIn("~/.opencode/skills/ui-ux-pro-max/scripts/search.py", guide)
            adoption_source = work / "preexisting-copy"
            shutil.copytree(skill, adoption_source)
            command = invoke("command")
            self.assertEqual(command[0], "node")
            self.assertTrue(Path(command[1]).is_file())
            self.assertEqual(invoke("check")["result"]["ownership"], "safe to remove")
            self.assertTrue(all(value["ok"] for value in invoke("doctor").values()))
            guide_file = skill / "SKILL.md"
            original = guide_file.read_bytes()
            guide_file.write_text("changed by user")
            invoke("check", success=False)
            invoke("remove", success=False)
            self.assertTrue(Path(command[1]).exists())
            self.assertEqual(guide_file.read_text(), "changed by user")
            guide_file.write_bytes(original)
            self.assertEqual(invoke("remove")["result"], "removed")
            self.assertFalse(skill.exists())
            self.assertFalse((config / ".agent-harness-dependencies").exists())
            self.assertEqual(unrelated.read_bytes(), before)
            self.assertEqual(invoke("remove")["result"], "not provisioned")
            shutil.copytree(adoption_source, skill)
            self.assertEqual(invoke("provision")["result"], "provisioned (existing skill adopted)")
            self.assertEqual(invoke("remove")["result"], "removed")
            self.assertEqual((skill / "SKILL.md").read_text(), guide)
            # A missing host executable is a CLI error before publishing a runtime.
            env["PATH"] = str(fake_bin)
            failure = invoke("provision", success=False)
            self.assertIn("node is required", failure.stderr)
            self.assertFalse((config / ".agent-harness-dependencies").exists())
            self.assertEqual((skill / "SKILL.md").read_text(), guide)


if __name__ == "__main__":
    unittest.main()
