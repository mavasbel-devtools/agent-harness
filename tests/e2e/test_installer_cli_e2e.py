# ruff: noqa: CPY001, PT009, S603
# No copyright-header policy exists; PT009 asks for pytest idioms, but this
# project uses unittest; S603: the tests start only the repository's fixed
# wrappers through sh, without a shell string (pyproject.toml notes).
"""The installer wrappers' usage error and empty uninstall, end to end."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


class InstallerCliTests(unittest.TestCase):
    """install.sh and uninstall.sh against a run-owned XDG_CONFIG_HOME."""

    def setUp(self) -> None:
        """Create a run-owned directory holding no config directory."""
        self.work = Path(tempfile.mkdtemp(prefix="agent-harness-installer-cli-"))
        self.addCleanup(self.cleanup)
        self.xdg = self.work / "config"
        self.xdg.mkdir()
        self.environment = {
            **os.environ,
            "XDG_CONFIG_HOME": str(self.xdg),
            "HOME": str(self.work / "home"),
            "TMPDIR": str(self.work),
        }

    def cleanup(self) -> None:
        """Remove the run-owned directory and prove it is gone."""
        for parent, directories, files in os.walk(self.work, topdown=False):
            for name in files:
                (Path(parent) / name).unlink()
            for name in directories:
                (Path(parent) / name).rmdir()
        self.work.rmdir()
        self.assertFalse(self.work.exists())

    def run_script(self, *argv: str) -> subprocess.CompletedProcess[bytes]:
        """Run one wrapper with sh and the run-owned environment."""
        command = ["sh", str(REPO / argv[0]), *argv[1:]]
        return subprocess.run(
            command,
            env=self.environment,
            capture_output=True,
            timeout=120,
            check=False,
        )

    def test_install_usage_error_exits_2_without_reading_config(self) -> None:
        """A wrong argument exits 2 before the missing config is even noticed.

        Scenario: installation/install-assets-only/e2e/negative
        """
        for argv in (("--all",), ("--assets-only", "extra")):
            with self.subTest(argv=argv):
                result = self.run_script("install.sh", *argv)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(result.stderr, b"usage: install.sh [--assets-only]\n")
        self.assertFalse(any(self.xdg.iterdir()))

    def test_uninstall_without_config_directory_creates_nothing(self) -> None:
        """No config directory: nothing to remove, exit 0, nothing created.

        Scenario: uninstallation/nothing-to-remove/e2e/negative
        """
        result = self.run_script("uninstall.sh")
        self.assertEqual(result.returncode, 0)
        listed = self.xdg / "opencode/.agent-harness-installed"
        expected = f"uninstall: {listed} is missing; nothing to remove\n"
        self.assertEqual(result.stdout.decode(), expected)
        self.assertEqual(result.stderr, b"")
        self.assertFalse(any(self.xdg.iterdir()))

    def test_install_by_relative_path_ignores_exported_cdpath(self) -> None:
        """A relative wrapper path resolves from the working directory.

        CDPATH names a decoy holding a directory of the repository's name; the
        wrapper's own `cd` must not follow it.

        Scenario: installation/install-assets-only/e2e/positive
        """
        decoy = self.work / "decoy" / REPO.name
        decoy.mkdir(parents=True)
        (self.xdg / "opencode").mkdir()
        command = ["sh", f"{REPO.name}/install.sh", "--assets-only"]
        result = subprocess.run(
            command,
            cwd=REPO.parent,
            env={**self.environment, "CDPATH": str(decoy.parent)},
            capture_output=True,
            timeout=120,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.xdg / "opencode/AGENTS.md").is_file())
        self.assertFalse(any(decoy.iterdir()))


if __name__ == "__main__":
    unittest.main()
