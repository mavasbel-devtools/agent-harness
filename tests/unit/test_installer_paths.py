# ruff: noqa: CPY001, PT009
# No copyright-header policy exists; PT009 asks for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Path rules the installer kept from install.sh and uninstall.sh."""

from __future__ import annotations

import unittest
from pathlib import Path

from tests.fakes.installer_fixture import same
from tools.installer import paths

HOME = {"HOME": "/home/user"}


class PathRuleTests(unittest.TestCase):
    """Safe entries, config and skill directories, removable folders."""

    def test_removable_parents_stop_at_skills_and_agents(self) -> None:
        """Folders are tried deepest first, up to but not including the stops.

        Scenario: installation/retire-dropped-files/unit/positive
        """
        same(
            self,
            paths.removable_parents("skills/a/b/c/x.md"),
            ["skills/a/b/c", "skills/a/b", "skills/a"],
        )
        same(self, paths.removable_parents("agents/q/y.md"), ["agents/q"])
        same(self, paths.removable_parents("other/deep/z.md"), ["other/deep", "other"])
        same(self, paths.removable_parents("skills/top.md"), [])
        same(self, paths.removable_parents("AGENTS.md"), [])
        same(self, paths.removable_parents("a//b"), ["a"])
        same(self, paths.removable_parents("a/b/"), ["a"])

    def test_unsafe_entries_are_rejected(self) -> None:
        """Empty, absolute and parent-escaping entries are unsafe.

        Scenario: installation/retire-dropped-files/unit/negative
        """
        for name in ("", "..", "/etc/passwd", "../x", "a/..", "a/../b", "/"):
            with self.subTest(name=name):
                self.assertFalse(paths.safe_entry(name))
        for name in ("AGENTS.md", "a/b", "..a", "a..", "a/..b/c", "a/b..", "."):
            with self.subTest(name=name):
                self.assertTrue(paths.safe_entry(name))

    def test_config_directory_follows_xdg_or_home(self) -> None:
        """XDG_CONFIG_HOME wins when set and non-empty; relative is below cwd."""
        cwd = Path("/work")
        same(
            self,
            paths.config_directory({"XDG_CONFIG_HOME": "/x", **HOME}, cwd),
            Path("/x/opencode"),
        )
        same(
            self,
            paths.config_directory({"XDG_CONFIG_HOME": "cfg", **HOME}, cwd),
            Path("/work/cfg/opencode"),
        )
        same(
            self,
            paths.config_text({"XDG_CONFIG_HOME": "", **HOME}),
            "/home/user/.config/opencode",
        )
        same(self, paths.config_text(HOME), "/home/user/.config/opencode")

    def test_skill_directory_follows_override_or_home(self) -> None:
        """AGENT_HARNESS_UI_SKILL_DIR wins when set and non-empty."""
        same(
            self,
            paths.skill_directory({"AGENT_HARNESS_UI_SKILL_DIR": "/s", **HOME}),
            "/s",
        )
        expected = "/home/user/.opencode/skills/ui-ux-pro-max"
        same(
            self,
            paths.skill_directory({"AGENT_HARNESS_UI_SKILL_DIR": "", **HOME}),
            expected,
        )
        same(self, paths.skill_directory(HOME), expected)

    def test_shell_status_maps_signals_like_sh(self) -> None:
        """A child killed by signal n gives 128 + n; other statuses stay."""
        same(
            self,
            [paths.shell_status(code) for code in (0, 1, 255, -9, -1)],
            [
                0,
                1,
                255,
                137,
                129,
            ],
        )

    def test_names_and_kept_folders(self) -> None:
        """The fixed file names the shell scripts used."""
        same(self, paths.LIST_NAME, ".agent-harness-installed")
        same(self, paths.STATE_NAME, ".agent-harness-workflow-state.json")
        same(self, paths.DEPENDENCIES_NAME, ".agent-harness-dependencies")
        same(self, paths.TEMPORARY_SUFFIX, ".harness-tmp")
        same(self, paths.KEPT_FOLDERS, (".", "skills", "agents"))


if __name__ == "__main__":
    unittest.main()
