# ruff: noqa: CPY001, PT009, S603
# No copyright-header policy exists; PT009 asks for pytest idioms, but this
# project uses unittest; S603: the tests start only the running interpreter
# with fixed argv lists, without a shell.
"""Launchers imported by another program, and the real adapters' rare paths.

Each launcher is a module another program may import (as
`tests/component/test_framework_distribution.py` imports
`tests/test_template_contracts.py`); the child processes here import each one
and call its entry function. The dependency tool also runs a real doctor probe
that times out and a real provision that falls back to the temporary directory.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
IMPORT = """import sys
sys.path.insert(0, sys.argv[1])
module = __import__(sys.argv[2])
sys.argv = [sys.argv[2] + ".py", *sys.argv[3:]]
"""
CALL_MAIN = IMPORT + "sys.exit(module.main(sys.argv[1:]))\n"
CALL_RUN = IMPORT + "sys.exit(module.run(sys.argv[1:]))\n"
CALL_BARE_MAIN = IMPORT + "sys.exit(module.main())\n"


class LauncherTests(unittest.TestCase):
    """Import each launcher in a child process and call its entry function."""

    def setUp(self) -> None:
        """Create a run-owned directory with an empty config directory."""
        self.work = Path(tempfile.mkdtemp(prefix="agent-harness-launchers-"))
        self.addCleanup(self.cleanup)
        self.config = self.work / "config"
        self.config.mkdir()
        self.environment = {
            **os.environ,
            "HOME": str(self.work / "home"),
            "TMPDIR": str(self.work),
            "XDG_CONFIG_HOME": str(self.work / "xdg"),
        }

    def cleanup(self) -> None:
        """Remove the run-owned directory and prove it is gone."""
        shutil.rmtree(self.work)
        self.assertFalse(self.work.exists())

    def child(
        self, program: str, directory: str, module: str, *argv: str
    ) -> subprocess.CompletedProcess[str]:
        """Run `program` with the module's directory, its name and argv."""
        return subprocess.run(
            [sys.executable, "-B", "-c", program, str(REPO / directory), module, *argv],
            env=self.environment,
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
        )

    def test_imported_installer_rejects_wrong_arguments(self) -> None:
        """The imported installer root gives the wrapper's usage error, exit 2.

        Scenario: installation/install-assets-only/e2e/negative
        """
        result = self.child(CALL_RUN, "tools/installer", "cli", "install", "--all")
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertEqual(result.stderr, "usage: install.sh [--assets-only]\n")

    def test_imported_dependency_launcher_rejects_unknown_action(self) -> None:
        """The imported dependency launcher exits 2 on an unknown action.

        Scenario: dependency-provisioning/doctor/e2e/negative
        """
        result = self.child(CALL_MAIN, "tools", "manage_dependencies", "unknown")
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("invalid choice: 'unknown'", result.stderr)

    def test_imported_workflow_launcher_rejects_unknown_action(self) -> None:
        """The imported workflow launcher exits 2 on an unknown action.

        Scenario: workflow-configuration/apply/e2e/negative
        """
        result = self.child(
            CALL_BARE_MAIN, "tools", "manage_workflow_agents", "unknown"
        )
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("invalid choice: 'unknown'", result.stderr)

    def test_imported_consistency_launcher_reads_process_arguments(self) -> None:
        """The imported checker reads sys.argv: an absent register exits 2.

        Scenario: consistency-checker/report-granularity/e2e/negative
        """
        result = self.child(
            CALL_BARE_MAIN,
            "tests",
            "test_consistency",
            "--granularity",
            "tests/absent.tsv",
        )
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertRegex(result.stderr, r"^consistency: .*absent\.tsv")

    def test_imported_template_launcher_maps_and_checks(self) -> None:
        """The imported template launcher maps the library and runs main.

        Scenario: template-contracts/validate-library/e2e/positive
        Scenario: template-contracts/self-test-controls/e2e/negative
        """
        program = IMPORT + (
            "from pathlib import Path\n"
            "templates, diagrams = module.package_resources(Path(sys.argv[1]))\n"
            "print(len(templates), diagrams.name)\n"
            "sys.exit(module.main(['--self-test']))\n"
        )
        framework = str(REPO / "opencode")
        result = self.child(program, "tests", "test_template_contracts", framework)
        rows = (REPO / "tests/template-schemas.tsv").read_text(encoding="utf-8")
        expected = f"{len(rows.splitlines()) - 1} diagrams\n"
        self.assertEqual((result.returncode, result.stdout), (2, expected))
        self.assertIn("--self-test requires --scratch", result.stderr)


class DependencyAdapterTests(unittest.TestCase):
    """The dependency tool's real process runner and host on rare paths."""

    def setUp(self) -> None:
        """Create a run-owned directory, an empty config and a fake-tool PATH."""
        self.work = Path(tempfile.mkdtemp(prefix="agent-harness-adapters-"))
        self.addCleanup(self.cleanup)
        self.config = self.work / "config"
        self.config.mkdir()
        self.bin = self.work / "bin"
        self.bin.mkdir()
        self.environment = {
            key: value
            for key, value in os.environ.items()
            if key not in {"AGENT_HARNESS_SCRATCH_DIR", "OPENCODE_SESSION_ID"}
        }
        self.environment.update(
            HOME=str(self.work / "home"),
            TMPDIR=str(self.work / "tmp"),
            PATH=f"{self.bin}{os.pathsep}{os.environ['PATH']}",
        )

    def cleanup(self) -> None:
        """Remove the run-owned directory and prove it is gone."""
        shutil.rmtree(self.work)
        self.assertFalse(self.work.exists())

    def helper(self, *argv: str) -> subprocess.CompletedProcess[str]:
        """Run the dependency launcher with the run-owned environment."""
        return subprocess.run(
            [sys.executable, "-B", str(REPO / "tools/manage_dependencies.py"), *argv],
            env=self.environment,
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
        )

    def test_doctor_probe_timeout_is_reported(self) -> None:
        """A tool whose version probe outlives the timeout fails its check.

        Scenario: dependency-provisioning/doctor/e2e/negative
        """
        slow = self.bin / "drawio"
        slow.write_text("#!/bin/sh\nexec sleep 60\n", encoding="utf-8")
        slow.chmod(0o700)
        start = time.monotonic()
        result = self.helper("doctor", "--config-dir", str(self.config))
        self.assertLess(time.monotonic() - start, 60)
        self.assertEqual(result.returncode, 1, result.stderr)
        report: dict[str, object] = json.loads(result.stdout)
        drawio = report["drawio"]
        failed = {"ok": False, "reason": "version/help capability check failed"}
        self.assertEqual(drawio, failed)

    def test_provision_scratch_defaults_to_temporary_directory(self) -> None:
        """Without a scratch setting, provision uses TMPDIR/opencode/dependencies.

        A held operation lock then stops it before any download.

        Scenario: dependency-provisioning/provision/e2e/negative
        """
        (self.work / "tmp").mkdir()
        (self.config / ".agent-harness-dependencies.lock").mkdir()
        skill = self.work / "skill"
        result = self.helper(
            "provision", "--config-dir", str(self.config), "--skill-dir", str(skill)
        )
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertIn("dependency operation is locked", result.stderr)
        self.assertTrue((self.work / "tmp/opencode/dependencies").is_dir())
        self.assertFalse(skill.exists())


if __name__ == "__main__":
    unittest.main()
