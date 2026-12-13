"""Dependency policy and transaction tests; every external I/O boundary is mocked."""

from contextlib import contextmanager, nullcontext
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import manage_dependencies as dependencies


class DependencyPolicyTestCase(unittest.TestCase):
    def setUp(self):
        self.files = {}
        self.directories = {Path("/config"), Path("/home"), Path("/work")}
        self.links = {}
        self.resolutions = {}
        self.identities = {}
        self.mock(Path, "resolve", autospec=True, side_effect=lambda path: self.resolutions.get(path, path))
        self.mock(Path, "exists", autospec=True, side_effect=lambda path: path in self.files or path in self.directories)
        self.mock(Path, "is_file", autospec=True, side_effect=lambda path: path in self.files)
        self.mock(Path, "is_dir", autospec=True, side_effect=lambda path: path in self.directories)
        self.mock(Path, "is_symlink", autospec=True, side_effect=lambda path: path in self.links)
        self.mock(Path, "read_bytes", autospec=True, side_effect=lambda path: self.files[path])
        self.mock(Path, "read_text", autospec=True, side_effect=lambda path: self.files[path].decode())
        self.mock(Path, "write_text", autospec=True, side_effect=self.write_text)
        self.mkdir = self.mock(Path, "mkdir", autospec=True, side_effect=lambda path, **kwargs: self.directories.add(path))
        self.mock(Path, "chmod", autospec=True)
        self.mock(Path, "unlink", autospec=True)
        self.mock(Path, "rmdir", autospec=True)
        self.mock(Path, "symlink_to", autospec=True)
        self.mock(Path, "stat", autospec=True, side_effect=lambda path: self.identities.get(path, SimpleNamespace(st_dev=1, st_ino=2, st_mtime=123)))
        self.mock(Path, "home", return_value=Path("/home"))
        self.mock(Path, "cwd", return_value=Path("/cwd"))
        self.mock(Path, "open", autospec=True, side_effect=self.open_text)
        self.walk = self.mock(dependencies.os, "walk", return_value=[])
        self.mock(dependencies.os, "readlink", side_effect=lambda path: self.links[path])
        self.link = self.mock(dependencies.os, "link")
        self.rmtree = self.mock(dependencies.shutil, "rmtree")
        self.copytree = self.mock(dependencies.shutil, "copytree")
        self.mock(dependencies.shutil, "copyfile")
        self.which = self.mock(dependencies.shutil, "which", side_effect=lambda name: "/bin/" + name)
        self.process = self.mock(dependencies.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "v26.13.1", ""))
        self.mock(dependencies.tempfile, "mkdtemp", return_value="/config/.agent-harness-stage-one")
        temporary = self.mock(dependencies.tempfile, "TemporaryDirectory")
        temporary.return_value.__enter__.return_value = "/work"
        self.mock(dependencies.tempfile, "gettempdir", return_value="/temporary")
        environment = patch.dict(dependencies.os.environ, {"PATH": "/bin", "HOME": "/home"}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def mock(self, target, name, **kwargs):
        patcher = patch.object(target, name, **kwargs)
        result = patcher.start()
        self.addCleanup(patcher.stop)
        return result

    def write_text(self, path, text, **kwargs):
        self.files[path] = text.encode()
        return len(text)

    @contextmanager
    def open_text(self, path, mode):
        handle = io.StringIO()
        yield handle
        self.files[path] = handle.getvalue().encode()

    def put_json(self, path, data):
        self.files[path] = json.dumps(data).encode()


class SourceAndPrerequisiteTest(DependencyPolicyTestCase):
    def metadata_documents(self):
        pins = {"@drawio/mcp": "1.5.0", "ui-ux-pro-max-cli": "2.15.0"}
        package = {"dependencies": pins}
        lock = {"packages": {"": {"dependencies": dict(pins)},
                "node_modules/@drawio/mcp": {"version": "1.5.0", "integrity": "sha512-test"},
                "node_modules/ui-ux-pro-max-cli": {"version": "2.15.0", "integrity": "sha512-test"}}}
        return package, lock

    def source(self, package, lock):
        self.put_json(dependencies.SOURCE / "package.json", package)
        self.put_json(dependencies.SOURCE / "package-lock.json", lock)

    def test_metadata_records_exact_pins_hashes_and_upstream(self):
        package, lock = self.metadata_documents()
        self.source(package, lock)
        result = dependencies.source_metadata()
        self.assertEqual(result["pins"], package["dependencies"])
        self.assertEqual(result["sha256"]["package.json"], dependencies.sha(self.files[dependencies.SOURCE / "package.json"]))
        self.assertIn("github.com/jgraph/drawio-mcp", result["upstream"]["@drawio/mcp"])

    def test_metadata_rejects_unknown_package_range_lock_drift_and_integrity_loss(self):
        package, lock = self.metadata_documents()
        package["dependencies"]["extra"] = "1.0.0"
        self.source(package, lock)
        with self.assertRaisesRegex(dependencies.DependencyError, "two exact"):
            dependencies.source_metadata()
        package, lock = self.metadata_documents()
        package["dependencies"]["@drawio/mcp"] = "^1.5.0"
        self.source(package, lock)
        with self.assertRaisesRegex(dependencies.DependencyError, "two exact"):
            dependencies.source_metadata()
        package, lock = self.metadata_documents()
        lock["packages"][""]["dependencies"] = {}
        self.source(package, lock)
        with self.assertRaisesRegex(dependencies.DependencyError, "disagree"):
            dependencies.source_metadata()
        package, lock = self.metadata_documents()
        lock["packages"]["node_modules/@drawio/mcp"]["version"] = "1.0.0"
        self.source(package, lock)
        with self.assertRaisesRegex(dependencies.DependencyError, "integrity"):
            dependencies.source_metadata()
        package, lock = self.metadata_documents()
        lock["packages"]["node_modules/@drawio/mcp"].pop("integrity")
        self.source(package, lock)
        with self.assertRaisesRegex(dependencies.DependencyError, "integrity"):
            dependencies.source_metadata()

    def test_prerequisites_success_old_python_and_malformed_node(self):
        self.assertEqual(dependencies.provisioning_prerequisites(), ("/bin/node", "/bin/npm"))
        with patch.object(dependencies.sys, "version_info", (3, 8, 0)):
            with self.assertRaisesRegex(dependencies.DependencyError, "Python 3.9"):
                dependencies.provisioning_prerequisites()
        self.process.return_value.stdout = "unknown"
        with self.assertRaisesRegex(dependencies.DependencyError, "Node.js 20"):
            dependencies.provisioning_prerequisites()

    def test_subprocess_success_and_start_failure(self):
        self.assertEqual(dependencies.run(["node"], cwd=Path("/cwd"), env={}), "v26.13.1")
        self.process.side_effect = OSError("private data")
        with self.assertRaisesRegex(dependencies.DependencyError, "could not be started"):
            dependencies.run(["node"], cwd=Path("/cwd"), env={})

    def test_doctor_unknown_versions_old_node_and_failing_probe(self):
        self.process.return_value.stdout = "unknown"
        result = dependencies.doctor()
        self.assertFalse(result["node"]["ok"])
        self.assertEqual(result["npm"]["version"], "unknown")
        self.process.return_value.stdout = "v18.20.0"
        self.assertFalse(dependencies.doctor()["node"]["ok"])
        self.process.side_effect = OSError("private")
        self.assertEqual(dependencies.doctor()["drawio"]["reason"], "version/help capability check failed")

    def test_sandbox_strips_user_configuration_and_keeps_path(self):
        with patch.dict(dependencies.os.environ, {"npm_config_token": "secret", "NODE_OPTIONS": "private", "CUSTOM": "retained"}):
            env = dependencies.sandbox_environment(Path("/work"))
        self.assertEqual(env["HOME"], "/work/home")
        self.assertEqual(env["CUSTOM"], "retained")
        self.assertNotIn("npm_config_token", env)
        self.assertNotIn("NODE_OPTIONS", env)
        self.assertEqual(self.files[Path("/work/user.npmrc")], b"")


class PathsAndSnapshotTest(DependencyPolicyTestCase):
    def test_canonical_paths_and_separate_destinations(self):
        self.assertEqual(dependencies.locations("/config", "/skill"), (Path("/config"), Path("/config") / dependencies.ROOT_NAME, Path("/skill")))
        self.resolutions[Path("/alias")] = Path("/config")
        with self.assertRaisesRegex(dependencies.DependencyError, "canonical"):
            dependencies.absolute_path("/alias")
        with self.assertRaisesRegex(dependencies.DependencyError, "does not exist"):
            dependencies.locations("/missing", "/skill")
        for skill in ("/config", "/", "/config/" + dependencies.ROOT_NAME, "/config/" + dependencies.ROOT_NAME + "/nested"):
            with self.subTest(skill=skill), self.assertRaisesRegex(dependencies.DependencyError, "separate"):
                dependencies.locations("/config", skill)
        self.links[Path("/config") / dependencies.ROOT_NAME] = "/elsewhere"
        with self.assertRaisesRegex(dependencies.DependencyError, "symlink"):
            dependencies.locations("/config", "/skill")

    def test_snapshot_files_directories_and_internal_links(self):
        base = Path("/tree")
        self.directories.update({base, base / "folder"})
        self.files[base / "file"] = b"contents"
        self.links[base / "link"] = "file"
        self.resolutions[base / "link"] = base / "file"
        self.walk.return_value = [(str(base), ["folder"], ["file", "link"])]
        self.assertEqual(dependencies.snapshot(base), {"folder": {"directory": True}, "file": {"sha256": dependencies.sha(b"contents")}, "link": {"link": "file"}})
        self.resolutions[base / "link"] = Path("/outside")
        with self.assertRaisesRegex(dependencies.DependencyError, "outside"):
            dependencies.snapshot(base)
        self.walk.return_value = [(str(base), [], ["pipe"])]
        with self.assertRaisesRegex(dependencies.DependencyError, "non-regular"):
            dependencies.snapshot(base)
        with self.assertRaisesRegex(dependencies.DependencyError, "physical"):
            dependencies.snapshot(Path("/absent"))
        self.links[base] = "/other"
        with self.assertRaisesRegex(dependencies.DependencyError, "physical"):
            dependencies.snapshot(base)

    def test_lock_cleanup_and_conflict(self):
        with dependencies.locked(Path("/config")):
            self.mkdir.assert_called_with(Path("/config") / (dependencies.ROOT_NAME + ".lock"), mode=0o700)
        self.mkdir.side_effect = FileExistsError()
        with self.assertRaisesRegex(dependencies.DependencyError, "locked"):
            with dependencies.locked(Path("/config")):
                self.fail("locked operation entered")


class BytecodePolicyTest(DependencyPolicyTestCase):
    def test_isolated_parser_success_rejection_limit_and_failure(self):
        self.assertTrue(dependencies.bytecode_matches(b"body", b"compiled"))
        self.assertEqual(self.process.call_args.kwargs["env"], {})
        self.assertEqual(self.process.call_args.args[0][1:3], ["-I", "-B"])
        self.assertFalse(dependencies.bytecode_matches(bytes(4097), b"small"))
        self.process.return_value.returncode = 1
        self.assertFalse(dependencies.bytecode_matches(b"body", b"compiled"))
        self.process.side_effect = subprocess.TimeoutExpired("python", 5)
        self.assertFalse(dependencies.bytecode_matches(b"body", b"compiled"))
        self.process.side_effect = OSError()
        self.assertFalse(dependencies.bytecode_matches(b"body", b"compiled"))

    def cache_case(self, flags=0, optimization=""):
        directory = Path("/skill")
        source = directory / "scripts/core.py"
        source_bytes = b"answer = 42\n"
        expected = {"scripts": {"directory": True}, "scripts/core.py": {"sha256": dependencies.sha(source_bytes)}}
        cache = "scripts/__pycache__"
        relative = cache + "/core." + sys.implementation.cache_tag + optimization + ".pyc"
        actual = dict(expected, **{cache: {"directory": True}, relative: {"sha256": "bytecode"}})
        header = (123).to_bytes(4, "little") + len(source_bytes).to_bytes(4, "little") if flags == 0 else dependencies.importlib.util.source_hash(source_bytes)
        self.files[source] = source_bytes
        self.files[directory / relative] = dependencies.importlib.util.MAGIC_NUMBER + flags.to_bytes(4, "little") + header + b"body"
        return directory, expected, actual, relative

    def test_timestamp_hash_and_optimized_bytecode_are_classified(self):
        for flags, optimization in ((0, ""), (1, ".opt-1"), (3, ".opt-2")):
            with self.subTest(flags=flags):
                directory, expected, actual, relative = self.cache_case(flags, optimization)
                with patch.object(dependencies, "snapshot", return_value=actual.copy()), patch.object(dependencies, "bytecode_matches", return_value=True):
                    self.assertEqual(dependencies.skill_snapshot(directory, expected), expected)

    def test_unknown_cache_and_empty_directory_are_retained(self):
        directory, expected, actual, relative = self.cache_case()
        actual["scripts/__pycache__/notes"] = {"sha256": "unknown"}
        with patch.object(dependencies, "snapshot", return_value=actual.copy()), patch.object(dependencies, "bytecode_matches", return_value=True):
            result = dependencies.skill_snapshot(directory, expected)
        self.assertIn("scripts/__pycache__/notes", result)
        self.assertIn("scripts/__pycache__", result)
        actual.pop(relative)
        actual.pop("scripts/__pycache__/notes")
        with patch.object(dependencies, "snapshot", return_value=actual):
            self.assertIn("scripts/__pycache__", dependencies.skill_snapshot(directory, expected))

    def test_mismatched_absent_source_and_symlink_cache_are_retained(self):
        directory, expected, actual, relative = self.cache_case()
        actual["scripts/core.py"] = {"sha256": "changed"}
        with patch.object(dependencies, "snapshot", return_value=actual.copy()):
            self.assertIn(relative, dependencies.skill_snapshot(directory, expected))
        actual.pop("scripts/core.py")
        expected.pop("scripts/core.py")
        with patch.object(dependencies, "snapshot", return_value=actual.copy()):
            self.assertIn(relative, dependencies.skill_snapshot(directory, expected))
        directory, expected, actual, relative = self.cache_case()
        self.links[directory / relative] = "core.py"
        with patch.object(dependencies, "snapshot", return_value=actual.copy()):
            self.assertIn(relative, dependencies.skill_snapshot(directory, expected))

    def test_bad_magic_short_flags_header_and_code_are_retained(self):
        directory, expected, actual, relative = self.cache_case()
        path = directory / relative
        valid = self.files[path]
        cases = [b"short", b"xxxx" + valid[4:], valid[:4] + (2).to_bytes(4, "little") + valid[8:], valid[:8] + bytes(8) + valid[16:], valid]
        for data in cases:
            with self.subTest(data=data):
                self.files[path] = data
                with patch.object(dependencies, "snapshot", return_value=actual.copy()), patch.object(dependencies, "bytecode_matches", return_value=False):
                    self.assertIn(relative, dependencies.skill_snapshot(directory, expected))

    def test_unsupported_bytecode_flags_never_reach_the_parser(self):
        directory, expected, actual, relative = self.cache_case(flags=255)
        with patch.object(dependencies, "snapshot", return_value=actual.copy()), patch.object(dependencies, "bytecode_matches") as parser:
            self.assertIn(relative, dependencies.skill_snapshot(directory, expected))
            parser.assert_not_called()


class PublicationValidationTest(DependencyPolicyTestCase):
    def journal(self):
        self.destination = Path("/config/runtime")
        self.candidate = Path("/config/.agent-harness-stage-one")
        self.expected = {"file": {"sha256": "known"}}
        self.record = {"version": 1, "destination": str(self.destination), "token": self.candidate.name, "expected": self.expected}
        self.journal_value = dict(self.record, candidate=str(self.candidate), candidate_id=[1, 2])
        self.directories.update({self.destination, self.candidate})
        self.put_json(self.destination / dependencies.PUBLICATION_NAME, self.journal_value)
        self.put_json(self.candidate / dependencies.STAGE_NAME, self.record)
        self.destination_files = {dependencies.PUBLICATION_NAME: {"sha256": "journal"}}
        self.candidate_files = dict(self.expected, **{dependencies.STAGE_NAME: {"sha256": "stage"}})
        self.snapshots = {self.destination: self.destination_files, self.candidate: self.candidate_files}
        self.mock(dependencies, "snapshot", side_effect=lambda path: self.snapshots[path].copy())

    def test_missing_or_symlink_marker(self):
        self.assertIsNone(dependencies.publication(Path("/missing")))
        self.links[Path("/missing") / dependencies.PUBLICATION_NAME] = "/other"
        with self.assertRaisesRegex(dependencies.DependencyError, "marker is a symlink"):
            dependencies.publication(Path("/missing"))

    def test_valid_partial_and_complete_candidate_cleanup_states(self):
        self.journal()
        self.assertEqual(dependencies.publication(self.destination), self.journal_value)
        self.destination_files.update(self.expected)
        self.files.pop(self.candidate / dependencies.STAGE_NAME)
        self.candidate_files.pop(dependencies.STAGE_NAME)
        self.candidate_files.clear()
        self.assertEqual(dependencies.publication(self.destination), self.journal_value)
        self.directories.remove(self.candidate)
        self.assertEqual(dependencies.publication(self.destination), self.journal_value)

    def test_invalid_journal_fields(self):
        self.journal()
        for changes in ({"version": 2}, {"destination": "/other"}, {"candidate": "/elsewhere/.agent-harness-stage-one"}, {"candidate": "/config/unowned"}, {"expected": []}):
            with self.subTest(changes=changes):
                self.put_json(self.destination / dependencies.PUBLICATION_NAME, dict(self.journal_value, **changes))
                with self.assertRaisesRegex(dependencies.DependencyError, "provenance is invalid"):
                    dependencies.publication(self.destination)

    def test_destination_changes_and_candidate_identity_are_rejected(self):
        self.journal()
        self.destination_files["foreign"] = {"sha256": "private"}
        with self.assertRaisesRegex(dependencies.DependencyError, "unknown or changed"):
            dependencies.publication(self.destination)
        self.destination_files.pop("foreign")
        self.identities[self.candidate] = SimpleNamespace(st_dev=1, st_ino=3)
        with self.assertRaisesRegex(dependencies.DependencyError, "identity changed"):
            dependencies.publication(self.destination)

    def test_candidate_marker_and_inventory_validation(self):
        self.journal()
        marker = self.candidate / dependencies.STAGE_NAME
        original = self.files.pop(marker)
        with self.assertRaisesRegex(dependencies.DependencyError, "no ownership"):
            dependencies.publication(self.destination)
        self.files[marker] = original
        self.links[marker] = "elsewhere"
        with self.assertRaisesRegex(dependencies.DependencyError, "no ownership"):
            dependencies.publication(self.destination)
        self.links.pop(marker)
        self.put_json(marker, dict(self.record, token="different"))
        with self.assertRaisesRegex(dependencies.DependencyError, "ownership differs"):
            dependencies.publication(self.destination)
        self.files[marker] = original
        self.candidate_files["foreign"] = {"sha256": "unknown"}
        with self.assertRaisesRegex(dependencies.DependencyError, "candidate changed"):
            dependencies.publication(self.destination)
        self.candidate_files.pop("foreign")
        self.candidate_files.pop("file")
        with self.assertRaisesRegex(dependencies.DependencyError, "candidate changed"):
            dependencies.publication(self.destination)
        self.directories.remove(self.candidate)
        with self.assertRaisesRegex(dependencies.DependencyError, "candidate is missing"):
            dependencies.publication(self.destination)


class PublicationExecutionTest(DependencyPolicyTestCase):
    def test_resume_no_pending_and_all_entry_types(self):
        destination = Path("/config/runtime")
        candidate = Path("/config/.agent-harness-stage-one")
        with patch.object(dependencies, "publication", return_value=None):
            dependencies.resume_publication(destination)
        journal = {"candidate": str(candidate), "expected": {"folder": {"directory": True}, "folder/file": {"sha256": "known"}, "link": {"link": "folder/file"}, "present": {"sha256": "known"}, "dangling": {"link": "missing"}}}
        self.files[destination / "present"] = b"known"
        self.links[destination / "dangling"] = "missing"
        self.directories.add(candidate)
        with patch.object(dependencies, "publication", return_value=journal):
            dependencies.resume_publication(destination)
        self.link.assert_called_once_with(candidate / "folder/file", destination / "folder/file")
        self.rmtree.assert_called_once_with(candidate)
        self.directories.remove(candidate)
        with patch.object(dependencies, "publication", return_value=journal):
            dependencies.resume_publication(destination)

    def publication_setup(self):
        source = Path("/source")
        destination = Path("/config/runtime")
        candidate = Path("/config/.agent-harness-stage-one")
        self.directories.add(candidate)
        expected = {"file": {"sha256": "known"}}
        snapshot = self.mock(dependencies, "snapshot", side_effect=lambda path: expected.copy() if path == source else dict(expected, **{dependencies.STAGE_NAME: {"sha256": "marker"}}))
        self.resume = self.mock(dependencies, "resume_publication")
        return source, destination, candidate, expected, snapshot

    def test_publish_records_inventory_and_retains_pending_candidate(self):
        source, destination, candidate, expected, snapshot = self.publication_setup()
        dependencies.publish_tree(source, destination)
        self.resume.assert_called_once_with(destination)
        journal = json.loads(self.files[destination / dependencies.PUBLICATION_NAME])
        self.assertEqual(journal["expected"], expected)
        self.assertEqual(journal["candidate_id"], [1, 2])
        self.rmtree.assert_not_called()

    def test_reserved_filename_and_copy_inventory_drift_are_rejected(self):
        source, destination, candidate, expected, snapshot = self.publication_setup()
        self.files[source / dependencies.STAGE_NAME] = b"reserved"
        with self.assertRaisesRegex(dependencies.DependencyError, "reserved"):
            dependencies.publish_tree(source, destination)
        self.files.pop(source / dependencies.STAGE_NAME)
        snapshot.side_effect = [expected.copy(), {dependencies.STAGE_NAME: {}}, {}]
        with self.assertRaisesRegex(dependencies.DependencyError, "differs from its source"):
            dependencies.publish_tree(source, destination)
        self.rmtree.assert_called_once_with(candidate)

    def test_intervening_destination_never_replaced_and_clean_candidate_removed(self):
        source, destination, candidate, expected, snapshot = self.publication_setup()
        self.mkdir.side_effect = [None, FileExistsError()]
        with self.assertRaises(FileExistsError):
            dependencies.publish_tree(source, destination)
        self.rmtree.assert_called_once_with(candidate)

    def test_candidate_cleanup_rejects_changed_marker_and_foreign_files(self):
        source, destination, candidate, expected, snapshot = self.publication_setup()
        self.mkdir.side_effect = [None, FileExistsError()]
        snapshot.side_effect = [expected.copy(), dict(expected, **{dependencies.STAGE_NAME: {}}), {"foreign": {"sha256": "unknown"}}]
        with self.assertRaisesRegex(dependencies.DependencyError, "staging content changed"):
            dependencies.publish_tree(source, destination)
        self.rmtree.assert_not_called()

    def test_failed_publication_with_missing_or_symlink_stage_marker_is_preserved(self):
        source, destination, candidate, expected, snapshot = self.publication_setup()

        def copy_then_fail(*args, **kwargs):
            self.files.pop(candidate / dependencies.STAGE_NAME)
            raise OSError("copy failed")

        self.copytree.side_effect = copy_then_fail
        with self.assertRaisesRegex(dependencies.DependencyError, "staging content changed"):
            dependencies.publish_tree(source, destination)
        self.rmtree.assert_not_called()

    def test_discard_with_and_without_candidate(self):
        destination = Path("/config/runtime")
        candidate = Path("/config/.agent-harness-stage-one")
        with patch.object(dependencies, "publication", return_value=None):
            dependencies.discard_tree(destination)
        self.directories.add(candidate)
        with patch.object(dependencies, "publication", return_value={"candidate": str(candidate)}):
            dependencies.discard_tree(destination)
        self.assertEqual(self.rmtree.call_args.args, (str(candidate),))
        self.directories.remove(candidate)
        with patch.object(dependencies, "publication", return_value={"candidate": str(candidate)}):
            dependencies.discard_tree(destination)


class OwnershipPolicyTest(DependencyPolicyTestCase):
    def state(self):
        return {"version": 1, "skill_dir": "/skill", "skill_created": True, "files": {"runtime": {"sha256": "known"}}, "skill_files": {"SKILL.md": {"sha256": "skill"}}}

    def test_complete_and_pending_state_are_validated(self):
        root = Path("/config/runtime")
        state = self.state()
        self.put_json(root / dependencies.STATE_NAME, state)
        expected = dict(state["files"], **{dependencies.STATE_NAME: {"sha256": "manifest"}})
        with patch.object(dependencies, "publication", return_value=None), patch.object(dependencies, "snapshot", return_value=expected):
            self.assertEqual(dependencies.read_state(root, Path("/skill")), state)
        self.files.pop(root / dependencies.STATE_NAME)
        candidate = Path("/config/.agent-harness-stage-one")
        self.put_json(candidate / dependencies.STATE_NAME, state)
        with patch.object(dependencies, "publication", return_value={"candidate": str(candidate), "expected": dict(expected, **{dependencies.STATE_NAME: {}})}):
            self.assertEqual(dependencies.read_state(root, Path("/skill")), state)

    def test_missing_symlink_invalid_and_changed_ownership(self):
        root = Path("/config/runtime")
        with patch.object(dependencies, "publication", return_value=None):
            with self.assertRaisesRegex(dependencies.DependencyError, "no valid ownership"):
                dependencies.read_state(root, Path("/skill"))
            self.links[root / dependencies.STATE_NAME] = "other"
            with self.assertRaisesRegex(dependencies.DependencyError, "no valid ownership"):
                dependencies.read_state(root, Path("/skill"))
            self.links.clear()
            for changes in ({"version": 2}, {"skill_dir": "/other"}, {"skill_created": 1}, {"files": []}, {"skill_files": []}):
                with self.subTest(changes=changes):
                    self.put_json(root / dependencies.STATE_NAME, dict(self.state(), **changes))
                    with self.assertRaisesRegex(dependencies.DependencyError, "invalid or targets"):
                        dependencies.read_state(root, Path("/skill"))
            self.put_json(root / dependencies.STATE_NAME, self.state())
            with patch.object(dependencies, "snapshot", return_value={dependencies.STATE_NAME: {}, "unknown": {}}):
                with self.assertRaisesRegex(dependencies.DependencyError, "files changed"):
                    dependencies.read_state(root, Path("/skill"))

    def test_matching_missing_complete_pending_and_changed_skills(self):
        skill = Path("/skill")
        expected = self.state()["skill_files"]
        self.assertFalse(dependencies.matching_skill(skill, expected))
        self.directories.add(skill)
        with patch.object(dependencies, "publication", return_value={"expected": expected}):
            self.assertTrue(dependencies.matching_skill(skill, expected))
        with patch.object(dependencies, "publication", return_value=None), patch.object(dependencies, "skill_snapshot", return_value=expected):
            self.assertTrue(dependencies.matching_skill(skill, expected))
        self.directories.remove(skill)
        self.links[skill] = "other"
        with patch.object(dependencies, "publication", return_value=None), patch.object(dependencies, "skill_snapshot", return_value={}):
            with self.assertRaisesRegex(dependencies.DependencyError, "differs or is incomplete"):
                dependencies.matching_skill(skill, expected)

    def test_ownership_check_missing_created_and_adopted(self):
        root = Path("/config/runtime")
        self.assertIsNone(dependencies.ownership_check(root, Path("/skill")))
        self.directories.add(root)
        state = self.state()
        with patch.object(dependencies, "read_state", return_value=state), patch.object(dependencies, "matching_skill") as matching:
            self.assertEqual(dependencies.ownership_check(root, Path("/skill")), state)
            matching.assert_called_once()
            state["skill_created"] = False
            matching.reset_mock()
            dependencies.ownership_check(root, Path("/skill"))
            matching.assert_not_called()


class PackageStagingTest(DependencyPolicyTestCase):
    def stage(self, skill=Path("/skill")):
        return dependencies.stage_packages(Path("/work"), skill, "node", "npm")

    def setup_packages(self):
        pins = {"@drawio/mcp": "1.5.0", "ui-ux-pro-max-cli": "2.15.0"}
        self.mock(dependencies, "source_metadata", return_value={"pins": pins})
        self.mock(dependencies, "sandbox_environment", return_value={"HOME": "/work/home"})
        self.runner = self.mock(dependencies, "run", return_value="")
        for name, version in pins.items():
            self.put_json(Path("/work/installation/node_modules") / name / "package.json", {"version": version})
        generated = Path("/work/home/.opencode/skills/ui-ux-pro-max")
        self.files[generated / "SKILL.md"] = b"guide"
        self.files[generated / "scripts/search.py"] = b"search"
        self.files[Path("/work/installation/skill-source/SKILL.md")] = (dependencies.SCRIPT_PREFIX + "/scripts/search.py").encode()
        return generated

    def test_real_entrypoint_arguments_and_custom_or_home_references(self):
        self.setup_packages()
        stage, metadata = self.stage()
        self.assertEqual(stage, Path("/work/installation"))
        self.assertEqual(self.files[stage / "skill-source/SKILL.md"], b"/skill/scripts/search.py")
        self.assertEqual(self.runner.call_args.args[0][-5:], ["init", "--ai", "opencode", "--global", "--offline"])
        self.files[stage / "skill-source/SKILL.md"] = dependencies.SCRIPT_PREFIX.encode()
        self.stage(Path("/home/.opencode/skills/ui-ux-pro-max"))
        self.assertEqual(self.files[stage / "skill-source/SKILL.md"], dependencies.SCRIPT_PREFIX.encode())

    def test_wrong_package_version_and_missing_generated_files(self):
        generated = self.setup_packages()
        package = Path("/work/installation/node_modules/@drawio/mcp/package.json")
        self.put_json(package, {"version": "0.0.0"})
        with self.assertRaisesRegex(dependencies.DependencyError, "version pin"):
            self.stage()
        self.put_json(package, {"version": "1.5.0"})
        guide = self.files.pop(generated / "SKILL.md")
        with self.assertRaisesRegex(dependencies.DependencyError, "did not produce"):
            self.stage()
        self.files[generated / "SKILL.md"] = guide
        self.files.pop(generated / "scripts/search.py")
        with self.assertRaisesRegex(dependencies.DependencyError, "did not produce"):
            self.stage()


class ProvisionAndCliTest(DependencyPolicyTestCase):
    def setup_provision(self):
        self.config = Path("/config")
        self.root = self.config / dependencies.ROOT_NAME
        self.skill = Path("/skill")
        self.metadata = {"pins": {"@drawio/mcp": "1.5.0"}}
        self.state_value = {"source": self.metadata, "skill_files": {"SKILL.md": {}}, "skill_created": True}
        self.mock(dependencies, "locations", return_value=(self.config, self.root, self.skill))
        self.mock(dependencies, "provisioning_prerequisites", return_value=("node", "npm"))
        self.mock(dependencies, "source_metadata", return_value=self.metadata)
        self.mock(dependencies, "locked", side_effect=lambda config: nullcontext())
        self.mock(dependencies, "read_state", return_value=self.state_value)
        self.pending = self.mock(dependencies, "publication", return_value=None)
        self.resume = self.mock(dependencies, "resume_publication")
        self.matching = self.mock(dependencies, "matching_skill", return_value=True)
        self.publish = self.mock(dependencies, "publish_skill")
        self.mock(dependencies, "stage_packages", return_value=(Path("/work/installation"), self.metadata))
        self.mock(dependencies, "snapshot", return_value={"SKILL.md": {}})
        self.publish_tree = self.mock(dependencies, "publish_tree")

    def test_provision_existing_repeat_resume_missing_created_and_adopted(self):
        self.setup_provision()
        self.directories.add(self.root)
        self.assertEqual(dependencies.provision("/config", "/skill", "/scratch"), "already provisioned")
        self.pending.return_value = {"expected": {}}
        self.matching.return_value = False
        dependencies.provision("/config", "/skill", "/scratch")
        self.publish.assert_called_once()
        self.state_value["skill_created"] = False
        with self.assertRaisesRegex(dependencies.DependencyError, "adopted skill is missing"):
            dependencies.provision("/config", "/skill", "/scratch")
        self.state_value["source"] = {"different": True}
        with self.assertRaisesRegex(dependencies.DependencyError, "pins or source changed"):
            dependencies.provision("/config", "/skill", "/scratch")

    def test_fresh_created_adopted_and_scratch_selection(self):
        self.setup_provision()
        self.matching.return_value = False
        self.assertEqual(dependencies.provision("/config", "/skill"), "provisioned")
        self.publish_tree.assert_called_once_with(Path("/work/installation"), self.root)
        self.matching.return_value = True
        with patch.dict(dependencies.os.environ, {"AGENT_HARNESS_SCRATCH_DIR": "/environment-scratch"}):
            self.assertEqual(dependencies.provision("/config", "/skill"), "provisioned (existing skill adopted)")
        with patch.dict(dependencies.os.environ, {"OPENCODE_SESSION_ID": "test-session"}):
            dependencies.provision("/config", "/skill")

    def test_publish_skill_pending_existing_and_new(self):
        source, skill = Path("/source"), Path("/skill")
        with patch.object(dependencies, "publication", return_value={"expected": {}}), patch.object(dependencies, "resume_publication") as resume, patch.object(dependencies, "matching_skill") as matching, patch.object(dependencies, "snapshot", return_value={}), patch.object(dependencies, "publish_tree") as publish:
            self.directories.add(skill)
            dependencies.publish_skill(source, skill, Path("/work"))
            resume.assert_called_once_with(skill)
            matching.assert_called_once()
            self.directories.remove(skill)
            dependencies.publish_skill(source, skill, Path("/work"))
            publish.assert_called_once_with(source, skill)
            self.links[skill] = "elsewhere"
            dependencies.publish_skill(source, skill, Path("/work"))

    def test_publish_new_skill_without_pending_journal(self):
        source, skill = Path("/source"), Path("/new-skill")
        with patch.object(dependencies, "publication", return_value=None), patch.object(dependencies, "publish_tree") as publish:
            dependencies.publish_skill(source, skill, Path("/work"))
        publish.assert_called_once_with(source, skill)

    def test_check_and_remove_missing_created_adopted_and_missing_skill(self):
        self.setup_provision()
        ownership = self.mock(dependencies, "ownership_check", return_value=None)
        self.mock(dependencies, "doctor", return_value={"drawio": {"ok": False}})
        discard = self.mock(dependencies, "discard_tree")
        self.assertEqual(dependencies.check("/config", "/skill")["ownership"], "not provisioned")
        self.assertEqual(dependencies.remove("/config", "/skill"), "not provisioned")
        ownership.return_value = self.state_value
        self.directories.add(self.skill)
        self.assertEqual(dependencies.check("/config", "/skill")["ownership"], "safe to remove")
        self.assertEqual(dependencies.remove("/config", "/skill"), "removed")
        self.assertEqual(discard.call_count, 2)
        self.state_value["skill_created"] = False
        dependencies.remove("/config", "/skill")
        self.state_value["skill_created"] = True
        self.directories.remove(self.skill)
        dependencies.remove("/config", "/skill")
        self.assertEqual(discard.call_count, 4)

    def test_cli_command_doctor_and_lifecycle_dispatch(self):
        with patch("sys.stdout", new_callable=io.StringIO) as output:
            self.assertEqual(dependencies.main(["command", "--config-dir", "/config"]), 0)
            self.assertEqual(json.loads(output.getvalue())[0], "node")
        with patch.object(dependencies, "doctor", return_value={"node": {"ok": True}}), patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(dependencies.main(["doctor", "--config-dir", "/config"]), 0)
        with patch.object(dependencies, "doctor", return_value={"node": {"ok": False}}), patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(dependencies.main(["doctor", "--config-dir", "/config"]), 1)
        with patch.object(dependencies, "provision", return_value="provisioned") as provision, patch.object(dependencies, "check", return_value={}), patch.object(dependencies, "remove", return_value="removed"), patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(dependencies.main(["provision", "--config-dir", "/config", "--skill-dir", "/skill", "--scratch-dir", "/scratch"]), 0)
            provision.assert_called_once_with("/config", "/skill", "/scratch")
            self.assertEqual(dependencies.main(["check", "--config-dir", "/config", "--skill-dir", "/skill"]), 0)
            self.assertEqual(dependencies.main(["remove", "--config-dir", "/config", "--skill-dir", "/skill"]), 0)

    def test_cli_errors_hide_private_data_and_missing_skill(self):
        with patch("sys.stderr", new_callable=io.StringIO) as error:
            self.assertEqual(dependencies.main(["provision", "--config-dir", "/config"]), 1)
            self.assertIn("--skill-dir is required", error.getvalue())
        with patch.object(dependencies, "remove", side_effect=OSError("private token")), patch("sys.stderr", new_callable=io.StringIO) as error:
            self.assertEqual(dependencies.main(["remove", "--config-dir", "/config", "--skill-dir", "/skill"]), 1)
            self.assertNotIn("private token", error.getvalue())

    def test_actual_module_entrypoint_dispatches_without_external_io(self):
        source = Path(dependencies.__file__)
        with patch.object(sys, "argv", [str(source), "command", "--config-dir", "/config"]), patch("sys.stdout", new_callable=io.StringIO) as output:
            with self.assertRaises(SystemExit) as raised:
                runpy.run_path(str(source), run_name="__main__")
        self.assertEqual(raised.exception.code, 0)
        self.assertEqual(json.loads(output.getvalue())[0], "node")
