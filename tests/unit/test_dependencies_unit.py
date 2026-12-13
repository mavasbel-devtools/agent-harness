import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import manage_dependencies as dependencies


class DependencyUnitTest(unittest.TestCase):
    def test_command_is_pinned_local_entrypoint_not_npx(self):
        config = Path.cwd().resolve() / "config"
        self.assertEqual(dependencies.drawio_command(str(config)), [
            "node", str(config / ".agent-harness-dependencies/node_modules/@drawio/mcp/src/index.js")])

    def test_relative_paths_are_rejected(self):
        with self.assertRaises(dependencies.DependencyError):
            dependencies.absolute_path("relative")

    def test_source_pins_and_integrities_are_recorded(self):
        metadata = dependencies.source_metadata()
        self.assertEqual(metadata["pins"], {"@drawio/mcp": "1.5.0", "ui-ux-pro-max-cli": "2.15.0"})
        self.assertEqual(set(metadata["sha256"]), {"package.json", "package-lock.json"})

    def test_subprocess_failures_do_not_disclose_output(self):
        failure = subprocess.CompletedProcess([], 1, "secret-token", "secret-password")
        with patch.object(dependencies.subprocess, "run", return_value=failure):
            with self.assertRaises(dependencies.DependencyError) as raised:
                dependencies.run(["npm"], cwd=Path.cwd(), env={})
        self.assertNotIn("secret", str(raised.exception))

    def test_timeout_and_missing_executable_are_clear_errors(self):
        with patch.object(dependencies.subprocess, "run", side_effect=subprocess.TimeoutExpired("npm", 1)):
            with self.assertRaisesRegex(dependencies.DependencyError, "timed out"):
                dependencies.run(["npm"], cwd=Path.cwd(), env={})
        with patch.object(dependencies.shutil, "which", return_value=None):
            with self.assertRaisesRegex(dependencies.DependencyError, "npm is required"):
                dependencies.executable("npm")

    def test_node_18_is_rejected_for_locked_node_20_dependency(self):
        with patch.object(dependencies, "executable", side_effect=lambda name: name), \
                patch.object(dependencies, "run", return_value="v18.20.0\n"):
            with self.assertRaisesRegex(dependencies.DependencyError, "Node.js 20"):
                dependencies.provisioning_prerequisites()

    def test_doctor_only_probes_version_and_help_and_disables_updates(self):
        calls = []

        def probe(command, **kwargs):
            calls.append(command)
            self.assertEqual(kwargs["env"]["PLANNOTATOR_UPDATE_CHECK"], "0")
            return "--gate --json --result-file" if "annotate" in command else "v26.13.1\n"

        with patch.object(dependencies.shutil, "which", side_effect=lambda name: name), \
                patch.object(dependencies, "run", side_effect=probe):
            self.assertTrue(all(value["ok"] for value in dependencies.doctor().values()))
        self.assertIn(["plannotator", "annotate", "--help"], calls)
        self.assertTrue(all(command[-1] in ("--version", "--help") for command in calls))

    def test_doctor_rejects_missing_plannotator_capability(self):
        with patch.object(dependencies.shutil, "which", side_effect=lambda name: name), \
                patch.object(dependencies, "run", return_value="26.13.1 --gate --json"):
            self.assertFalse(dependencies.doctor()["plannotator"]["ok"])
        with patch.object(dependencies.shutil, "which", return_value=None):
            self.assertFalse(dependencies.doctor()["drawio"]["ok"])


if __name__ == "__main__":
    unittest.main()
