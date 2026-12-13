import json
import errno
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import manage_dependencies as dependencies


class DependencyLifecycleTest(unittest.TestCase):
    def test_source_pins_and_integrities_are_recorded(self):
        metadata = dependencies.source_metadata()
        self.assertEqual(metadata["pins"], {"@drawio/mcp": "1.5.0", "ui-ux-pro-max-cli": "2.15.0"})
        self.assertEqual(set(metadata["sha256"]), {"package.json", "package-lock.json"})

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name).resolve()
        self.config = self.base / "config"
        self.config.mkdir()
        self.skill = self.base / "skills/ui-ux-pro-max"
        self.root = self.config / dependencies.ROOT_NAME
        self.scratch = self.base / "scratch"
        self.prerequisites = patch.object(dependencies, "provisioning_prerequisites", return_value=("node", "npm"))
        self.prerequisites.start()
        self.addCleanup(self.prerequisites.stop)
        self.staging = patch.object(dependencies, "stage_packages", side_effect=self.stage)
        self.mock_stage = self.staging.start()
        self.addCleanup(self.staging.stop)

    def stage(self, work, skill, node, npm):
        stage = work / "installation"
        generated = stage / "skill-source"
        generated.mkdir(parents=True)
        (generated / "SKILL.md").write_text("requested skill\n")
        scripts = generated / "scripts"
        scripts.mkdir()
        (scripts / "search.py").write_text("print('search')\n")
        (stage / "package.json").write_text("{}\n")
        (stage / "alias.json").symlink_to("package.json")
        return stage, dependencies.source_metadata()

    def provision(self):
        return dependencies.provision(str(self.config), str(self.skill), str(self.scratch))

    def test_fresh_idempotent_remove_preserves_unrelated_config(self):
        config = self.config / "opencode.jsonc"
        config.write_text('{ "mcp": { "servers": { "drawio": { "custom": true } } } }')
        before = config.read_bytes()
        self.assertEqual(self.provision(), "provisioned")
        self.assertTrue((self.root / "alias.json").is_symlink())
        self.assertEqual(self.provision(), "already provisioned")
        self.assertEqual(self.mock_stage.call_count, 1)
        self.assertEqual((self.root / "manifest.json").stat().st_mode & 0o777, 0o600)
        self.assertEqual(dependencies.remove(str(self.config), str(self.skill)), "removed")
        self.assertFalse(self.root.exists())
        self.assertFalse(self.skill.exists())
        self.assertEqual(config.read_bytes(), before)
        self.assertEqual(dependencies.remove(str(self.config), str(self.skill)), "not provisioned")

    def test_identical_preexisting_skill_is_adopted_and_never_deleted(self):
        self.skill.mkdir(parents=True)
        (self.skill / "SKILL.md").write_text("requested skill\n")
        (self.skill / "scripts").mkdir()
        (self.skill / "scripts/search.py").write_text("print('search')\n")
        self.assertIn("adopted", self.provision())
        (self.skill / "SKILL.md").write_text("later user edit\n")
        dependencies.remove(str(self.config), str(self.skill))
        self.assertEqual((self.skill / "SKILL.md").read_text(), "later user edit\n")

    def test_incomplete_preexisting_skill_is_preserved(self):
        self.skill.mkdir(parents=True)
        (self.skill / "SKILL.md").write_text("requested skill\n")
        before = dependencies.snapshot(self.skill)
        with self.assertRaisesRegex(dependencies.DependencyError, "differs or is incomplete"):
            self.provision()
        self.assertFalse(self.root.exists())
        self.assertEqual(dependencies.snapshot(self.skill), before)
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_modified_owned_skill_blocks_all_deletion(self):
        self.provision()
        (self.skill / "SKILL.md").write_text("user edit")
        with self.assertRaises(dependencies.DependencyError):
            dependencies.remove(str(self.config), str(self.skill))
        self.assertTrue(self.root.exists())
        self.assertTrue(self.skill.exists())

    def test_modified_runtime_blocks_all_deletion(self):
        self.provision()
        (self.root / "package.json").write_text("changed")
        with self.assertRaisesRegex(dependencies.DependencyError, "owned dependency files changed"):
            dependencies.remove(str(self.config), str(self.skill))
        self.assertTrue(self.skill.exists())

    def test_interrupted_skill_publication_can_resume_without_network(self):
        with patch.object(dependencies, "publish_skill", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                self.provision()
        self.assertTrue((self.root / "manifest.json").exists())
        self.assertFalse(self.skill.exists())
        self.assertEqual(self.provision(), "already provisioned")
        self.assertTrue(self.skill.exists())
        self.assertEqual(self.mock_stage.call_count, 1)

    def test_install_failure_never_publishes(self):
        self.mock_stage.side_effect = dependencies.DependencyError("dependency command failed")
        with self.assertRaises(dependencies.DependencyError):
            self.provision()
        self.assertFalse(self.root.exists())
        self.assertFalse(self.skill.exists())
        self.assertFalse((self.config / (dependencies.ROOT_NAME + ".lock")).exists())

    def test_unowned_directory_lock_and_symlink_are_rejected(self):
        self.root.mkdir()
        with self.assertRaisesRegex(dependencies.DependencyError, "ownership manifest"):
            self.provision()
        self.root.rmdir()
        lock = self.config / (dependencies.ROOT_NAME + ".lock")
        lock.mkdir()
        with self.assertRaisesRegex(dependencies.DependencyError, "locked"):
            self.provision()
        lock.rmdir()
        self.skill.parent.mkdir()
        self.skill.symlink_to(self.config, target_is_directory=True)
        with self.assertRaisesRegex(dependencies.DependencyError, "symlinks"):
            self.provision()

    def test_wrong_skill_path_cannot_remove_another_install(self):
        self.provision()
        with self.assertRaisesRegex(dependencies.DependencyError, "another skill"):
            dependencies.remove(str(self.config), str(self.base / "other-skill"))
        self.assertTrue(self.root.exists())

    def test_check_is_offline_and_reports_prereqs_without_blocking_safe_removal(self):
        self.provision()
        with patch.object(dependencies, "doctor", return_value={"drawio": {"ok": False}}):
            result = dependencies.check(str(self.config), str(self.skill))
        self.assertEqual(result["ownership"], "safe to remove")
        self.assertFalse(result["prerequisites"]["drawio"]["ok"])
        self.assertEqual(self.mock_stage.call_count, 1)

    def test_outside_symlink_is_not_followed(self):
        directory = self.base / "tree"
        directory.mkdir()
        (directory / "escape").symlink_to(self.config)
        with self.assertRaisesRegex(dependencies.DependencyError, "outside"):
            dependencies.snapshot(directory)

    def test_staging_environment_does_not_reuse_user_home_npm_or_node_config(self):
        work = self.base / "environment"
        work.mkdir()
        with patch.dict(os.environ, {"NPM_CONFIG_USERCONFIG": "/private-user-config",
                                     "NODE_OPTIONS": "--require=private-module",
                                     "NODE_COMPILE_CACHE": "/private-node-cache"}):
            env = dependencies.sandbox_environment(work)
        self.assertEqual(env["HOME"], str(work / "home"))
        self.assertNotIn("NODE_COMPILE_CACHE", env)
        self.assertNotIn("NPM_CONFIG_USERCONFIG", env)
        self.assertNotIn("NODE_OPTIONS", env)

    def test_normal_import_bytecode_allows_repeat_and_removal(self):
        self.provision()
        env = os.environ.copy()
        env.pop("PYTHONDONTWRITEBYTECODE", None)
        env.pop("PYTHONPYCACHEPREFIX", None)
        subprocess.run([sys.executable, "-X", "pycache_prefix=", "-c", "import search"], cwd=self.skill / "scripts",
                       env=env, check=True, capture_output=True)
        self.assertTrue(list((self.skill / "scripts/__pycache__").glob("*.pyc")))
        self.assertEqual(self.provision(), "already provisioned")
        self.assertEqual(dependencies.remove(str(self.config), str(self.skill)), "removed")
        self.assertFalse(self.skill.exists())

    def test_unknown_cache_content_is_not_deleted(self):
        self.provision()
        cache = self.skill / "scripts/__pycache__"
        cache.mkdir()
        foreign = cache / "personal-notes.txt"
        foreign.write_text("user content")
        with self.assertRaises(dependencies.DependencyError):
            dependencies.remove(str(self.config), str(self.skill))
        self.assertEqual(foreign.read_text(), "user content")
        self.assertTrue(self.root.exists())

    def test_fake_pyc_header_is_not_enough_to_authorize_deletion(self):
        self.provision()
        cache = self.skill / "scripts/__pycache__"
        cache.mkdir()
        foreign = cache / ("search." + sys.implementation.cache_tag + ".pyc")
        foreign.write_bytes(dependencies.importlib.util.MAGIC_NUMBER + bytes(12) + b"user content")
        with self.assertRaises(dependencies.DependencyError):
            dependencies.remove(str(self.config), str(self.skill))
        self.assertTrue(foreign.exists())

    def test_valid_bytecode_with_appended_user_content_is_preserved(self):
        self.provision()
        env = os.environ.copy()
        env.pop("PYTHONDONTWRITEBYTECODE", None)
        subprocess.run([sys.executable, "-X", "pycache_prefix=", "-c", "import search"],
                       cwd=self.skill / "scripts", env=env, check=True, capture_output=True)
        foreign = next((self.skill / "scripts/__pycache__").glob("*.pyc"))
        foreign.write_bytes(foreign.read_bytes() + b"personal notes")
        with self.assertRaises(dependencies.DependencyError):
            dependencies.remove(str(self.config), str(self.skill))
        self.assertTrue(foreign.read_bytes().endswith(b"personal notes"))

    def test_publication_does_not_rename_across_filesystems(self):
        link = os.link
        parents = set()

        def local_link(source, destination):
            self.assertEqual(Path(source).stat().st_dev, Path(destination).parent.stat().st_dev)
            candidate = next(parent for parent in Path(source).parents if parent.name.startswith(dependencies.STAGE_PREFIX))
            parents.add(candidate.parent)
            return link(source, destination)

        with patch.object(dependencies.os, "rename", side_effect=OSError(errno.EXDEV, "cross-device link")), \
                patch.object(dependencies.os, "link", side_effect=local_link):
            self.assertEqual(self.provision(), "provisioned")
        self.assertEqual(parents, {self.config, self.skill.parent})
        self.assertFalse(list(self.base.rglob(dependencies.STAGE_PREFIX + "*")))

    def test_intervening_empty_root_and_skill_directories_are_never_replaced(self):
        mkdir = Path.mkdir
        for destination in (self.root, self.skill):
            with self.subTest(destination=destination):
                raced = []

                def race(path, *args, **kwargs):
                    if path == destination and not raced:
                        mkdir(path, parents=True)
                        raced.append(path.stat().st_ino)
                    return mkdir(path, *args, **kwargs)

                with patch.object(Path, "mkdir", race):
                    with self.assertRaises(FileExistsError):
                        self.provision()
                self.assertEqual(destination.stat().st_ino, raced[0])
                self.assertEqual(list(destination.iterdir()), [])
                self.assertFalse(list(self.base.rglob(dependencies.STAGE_PREFIX + "*")))
                # Test cleanup removes only the injected fixture, never production cleanup.
                destination.rmdir()
                if self.root.exists():
                    dependencies.remove(str(self.config), str(self.skill))

    def test_interrupted_file_publication_resumes_and_cleans_its_candidate(self):
        with patch.object(dependencies.os, "link", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                self.provision()
        self.assertTrue((self.root / dependencies.PUBLICATION_NAME).is_file())
        self.assertEqual(self.provision(), "already provisioned")
        self.assertTrue(self.skill.is_dir())
        self.assertFalse(list(self.base.rglob(dependencies.STAGE_PREFIX + "*")))

    def test_interrupted_publication_is_safe_to_remove_but_unknown_entries_are_not(self):
        with patch.object(dependencies.os, "link", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                self.provision()
        foreign = self.root / "foreign"
        foreign.write_text("preserve")
        with self.assertRaisesRegex(dependencies.DependencyError, "unknown or changed"):
            dependencies.remove(str(self.config), str(self.skill))
        self.assertEqual(foreign.read_text(), "preserve")
        foreign.unlink()  # Remove only the test's injected fixture.
        self.assertEqual(dependencies.remove(str(self.config), str(self.skill)), "removed")
        self.assertFalse(list(self.base.rglob(dependencies.STAGE_PREFIX + "*")))

    def test_unknown_content_in_candidate_is_preserved_on_failed_publication(self):
        mkdir = Path.mkdir
        foreign_files = []

        def race(path, *args, **kwargs):
            if path == self.root:
                candidate = next(self.config.glob(dependencies.STAGE_PREFIX + "*"))
                foreign = candidate / "foreign-user-file"
                foreign.write_text("preserve")
                foreign_files.append(foreign)
                mkdir(path)
            return mkdir(path, *args, **kwargs)

        with patch.object(Path, "mkdir", race):
            with self.assertRaisesRegex(dependencies.DependencyError, "preserving the inventoried candidate"):
                self.provision()
        self.assertEqual(foreign_files[0].read_text(), "preserve")
        marker = foreign_files[0].parent / dependencies.STAGE_NAME
        self.assertIn("expected", json.loads(marker.read_text()))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_interrupted_skill_file_publication_resumes_without_replacing_directory(self):
        link = os.link

        def interrupt(source, destination):
            if self.skill in Path(destination).parents:
                raise OSError("interrupted skill publication")
            return link(source, destination)

        with patch.object(dependencies.os, "link", side_effect=interrupt):
            with self.assertRaises(OSError):
                self.provision()
        self.assertTrue((self.skill / dependencies.PUBLICATION_NAME).is_file())
        identity = self.skill.stat().st_ino
        self.assertEqual(self.provision(), "already provisioned")
        self.assertEqual(self.skill.stat().st_ino, identity)
        self.assertFalse(list(self.base.rglob(dependencies.STAGE_PREFIX + "*")))


if __name__ == "__main__":
    unittest.main()
