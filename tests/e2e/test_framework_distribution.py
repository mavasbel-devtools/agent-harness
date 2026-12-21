"""Real asset-only distribution lifecycle; no live configuration or network."""

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NAMES = {
    "workflow-" + name
    for name in (
        "planning",
        "foundation",
        "interfaces",
        "data",
        "security",
        "privacy",
        "experience",
        "quality",
        "reliability",
        "operations",
        "upgrades",
        "decisions",
        "retrospective",
        "knowledge",
        "diagrams",
    )
}


class FrameworkDistributionTests(unittest.TestCase):
    """Exercise asset distribution without live configuration or network."""

    def setUp(self) -> None:
        """Copy installer inputs into an isolated fixture."""
        self.temporary = tempfile.TemporaryDirectory(prefix="framework-distribution-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        for name in ("opencode", "tools", "dependencies"):
            shutil.copytree(ROOT / name, self.repo / name)
        for name in ("install.sh", "uninstall.sh"):
            shutil.copyfile(ROOT / name, self.repo / name)
        self.config = self.root / "config/opencode"
        self.config.mkdir(parents=True)
        self.original = b'{"theme":"preserve"}\n'
        (self.config / "opencode.jsonc").write_bytes(self.original)
        self.environment = dict(
            os.environ,
            XDG_CONFIG_HOME=str(self.config.parent),
            PYTHONDONTWRITEBYTECODE="1",
        )

    def run_script(
        self, script: str = "install.sh", *, assets: bool = True
    ) -> subprocess.CompletedProcess[bytes]:
        """Run a fixture-owned script with its isolated configuration."""
        command = ["sh", str(self.repo / script)]
        if script == "install.sh" and assets:
            command.append("--assets-only")
        return subprocess.run(
            command, env=self.environment, capture_output=True, timeout=120, check=False
        )

    def install(self) -> None:
        """Require an asset-only installation to succeed."""
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr.decode())

    def old_template(self, *, edited: bool = False) -> Path:
        """Install independently frozen old-release template bytes."""
        key = "templates/plans/delivery-plan.md"
        fixture = ROOT / "tests/fixtures/framework-distribution"
        metadata: object = json.loads((fixture / "legacy-source.json").read_text())
        expected = {
            "source_commit": "6bda6926be618ec2deb83af7ae59654c78b23789",
            "source_path": "opencode/" + key,
            "sha256": (
                "ab2d1a6d739ab568c8f3871137ff77135283fe941f05f959bf734dbc9c8836aa"
            ),
        }
        self.assertEqual(metadata, expected)
        data = (fixture / "legacy-delivery-plan.md").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), expected["sha256"])
        path = self.config / key
        path.parent.mkdir(parents=True)
        path.write_bytes(data + (b"\nuser edit\n" if edited else b""))
        (self.config / ".agent-harness-installed").write_text(
            hashlib.sha256(data).hexdigest() + "  " + key + "\n"
        )
        return path

    def test_install_reinstall_uninstall_complete_canonical_payload(self) -> None:
        """Preserve the exact canonical payload across its lifecycle.

        Scenario: installation/install-assets-only/e2e/positive
        """
        source = self.repo / "opencode"
        self.assertFalse((source / "templates").exists())
        actual = {p.name for p in (source / "skills").glob("workflow-*")}
        self.assertEqual(actual, NAMES)
        self.install()
        self.install()
        for path in source.rglob("*"):
            if path.is_file() and path.name != ".DS_Store":
                self.assertEqual(
                    path.read_bytes(),
                    (self.config / path.relative_to(source)).read_bytes(),
                )
        self.assertFalse((self.config / "workflow").exists())
        self.assertFalse((self.config / "validation").exists())
        self.assertEqual(self.run_script("uninstall.sh").returncode, 0)
        self.assertFalse(any((self.config / "skills").glob("workflow-*")))
        self.assertEqual((self.config / "opencode.jsonc").read_bytes(), self.original)

    def test_old_main_template_migrates_without_duplicate_store(self) -> None:
        """Retire the old template store after migration.

        Scenario: skill-asset-guard/retire-legacy-templates/e2e/positive
        """
        old = self.old_template()
        self.install()
        self.assertFalse(old.exists())
        self.assertFalse((self.config / "templates").exists())
        copies = sorted(
            (self.config / "skills").glob(
                "workflow-*/assets/templates/plans/delivery-plan.md"
            )
        )
        expected: list[Path] = [
            self.config
            / "skills/workflow-planning/assets/templates/plans/delivery-plan.md"
        ]
        self.assertEqual(copies, expected)

    def test_edited_old_template_blocks_before_any_new_asset_or_dependency(
        self,
    ) -> None:
        """Preserve old-template edits before any new publication.

        Scenario: skill-asset-guard/retire-legacy-templates/e2e/negative
        """
        old = self.old_template(edited=True)
        before = old.read_bytes()
        marker = (self.config / ".agent-harness-installed").read_bytes()
        result = self.run_script(assets=False)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(old.read_bytes(), before)
        self.assertEqual(
            (self.config / ".agent-harness-installed").read_bytes(), marker
        )
        self.assertFalse((self.config / "skills").exists())
        self.assertFalse((self.config / ".agent-harness-dependencies").exists())
        self.assertFalse((self.config / ".agent-harness-workflow-state.json").exists())
        self.assertEqual((self.config / "opencode.jsonc").read_bytes(), self.original)

    def test_foreign_reserved_package_blocks_and_preserves_user_data(self) -> None:
        """Protect a foreign reserved package before installation."""
        foreign = self.config / "skills/workflow-planning/SKILL.md"
        foreign.parent.mkdir(parents=True)
        foreign.write_bytes(b"user skill")
        self.assertEqual(self.run_script(assets=False).returncode, 1)
        self.assertEqual(foreign.read_bytes(), b"user skill")
        self.assertFalse((self.config / "AGENTS.md").exists())
        self.assertFalse((self.config / ".agent-harness-installed").exists())

    def test_former_runtime_roots_are_left_untouched(self) -> None:
        """Leave user folders named like the removed runtime roots alone."""
        for root in ("workflow", "validation"):
            leaf = self.config / root / "user-file"
            leaf.parent.mkdir()
            leaf.write_bytes(b"preserve " + root.encode())
        self.install()
        self.assertEqual(self.run_script("uninstall.sh").returncode, 0)
        for root in ("workflow", "validation"):
            leaf = self.config / root / "user-file"
            self.assertEqual(leaf.read_bytes(), b"preserve " + root.encode())

    def test_marker_owned_edit_blocks_reinstall_before_other_source_update(
        self,
    ) -> None:
        """Keep unrelated installed rules intact when an owned skill changed."""
        self.install()
        foreign = self.config / "skills/workflow-quality/SKILL.md"
        foreign.write_bytes(foreign.read_bytes() + b"\nuser edit\n")
        rules = self.config / "AGENTS.md"
        original_rules = rules.read_bytes()
        source_rules = self.repo / "opencode/AGENTS.md"
        source_rules.write_bytes(b"new prefix\n" + source_rules.read_bytes())
        self.assertEqual(self.run_script().returncode, 1)
        self.assertEqual(rules.read_bytes(), original_rules)
        self.assertTrue(foreign.read_bytes().endswith(b"user edit\n"))

    def test_interrupted_marker_with_missing_owned_file_retries(self) -> None:
        """Recover a missing marker-owned file through reinstall."""
        self.install()
        path = self.config / "skills/workflow-planning/SKILL.md"
        path.unlink()
        self.install()
        self.assertEqual(
            path.read_bytes(),
            (self.repo / "opencode/skills/workflow-planning/SKILL.md").read_bytes(),
        )
        self.assertEqual(self.run_script("uninstall.sh").returncode, 0)


if __name__ == "__main__":
    unittest.main()
