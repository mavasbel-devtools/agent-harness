"""Real dependency CLI failures and recovery; no mocks or replacement executables."""

from __future__ import annotations

import hashlib
import json
import os
import py_compile
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Callable, cast

if TYPE_CHECKING:
    from collections.abc import Iterator

REPO = Path(__file__).resolve().parents[2]
LIVE = os.environ.get("DEPENDENCIES_LIVE") == "1"
LIVE_ONLY: Callable[[type[unittest.TestCase]], type[unittest.TestCase]] = (
    unittest.skipUnless(
        LIVE, "set DEPENDENCIES_LIVE=1 for real host tools and locked npm downloads"
    )
)


def digest(data: bytes) -> str:
    """Return the SHA-256 hex digest of the bytes."""
    return hashlib.sha256(data).hexdigest()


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


def child(value: object, *keys: str) -> dict[str, object]:
    """Return the nested JSON object as a mutable mapping."""
    current = mapping(value)
    for key in keys:
        current = mapping(current[key])
    return current


# The launcher and the two packages it imports; each file's digest is compared.
SOURCES: tuple[str, ...] = (
    "tools/manage_dependencies.py",
    "tools/dependencies",
    "tools/common",
)


def source_digests(repo: Path) -> str:
    """Return one digest over every launcher and imported-package file."""
    files: list[Path] = []
    for name in SOURCES:
        path = repo / name
        files.extend(sorted(path.rglob("*.py")) if path.is_dir() else [path])
    lines = [
        str(path.relative_to(repo))
        + " "
        + hashlib.sha256(path.read_bytes()).hexdigest()
        + "\n"
        for path in files
    ]
    return hashlib.sha256("".join(lines).encode()).hexdigest()


@dataclass(frozen=True)
class Target:
    """The config directory, skill directory and skill expectation of one run."""

    config: Path | None = None
    skill: Path | None = None
    expected_skill: bool = True


@LIVE_ONLY
class DependencyFailuresEndToEndTest(unittest.TestCase):
    """Exercise real dependency CLI failures and their recovery paths."""

    temporary: tempfile.TemporaryDirectory[str]
    base: Path
    repo: Path
    helper: Path
    helper_hash: str
    config: Path
    skill: Path
    runtime: Path
    environment: dict[str, str]
    initial_manifest: bytes
    initial_state: object
    saved_skill: Path

    @classmethod
    def setUpClass(cls) -> None:
        """Build a byte-identical fixture copy and provision it once."""
        cls.temporary = tempfile.TemporaryDirectory(prefix="dependency-cli-failures-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.base = Path(cls.temporary.name).resolve()
        cls.repo = cls.base / "repo"
        (cls.repo / "tools").mkdir(parents=True)
        shutil.copytree(REPO / "dependencies", cls.repo / "dependencies")
        cls.helper = cls.repo / "tools/manage_dependencies.py"
        cls.helper.write_bytes((REPO / "tools/manage_dependencies.py").read_bytes())
        for package in SOURCES[1:]:
            shutil.copytree(
                REPO / package,
                cls.repo / package,
                ignore=cast(
                    "Callable[[str, list[str]], set[str]]",
                    shutil.ignore_patterns("__pycache__"),
                ),
            )
        cls.helper_hash = source_digests(cls.repo)
        if cls.helper_hash != source_digests(REPO):
            message = "fixture helper differs from the actual composition root"
            raise AssertionError(message)
        cls.config = cls.base / "config"
        cls.config.mkdir()
        cls.skill = cls.base / "skills/ui-ux-pro-max"
        cls.runtime = cls.config / ".agent-harness-dependencies"
        for path in (cls.base / "home", cls.base / "tmp", cls.base / "cache"):
            path.mkdir()
        cls.environment = {
            key: value
            for key, value in os.environ.items()
            if not key.lower().startswith("npm_config_")
            and key
            not in (
                "NODE_OPTIONS",
                "NODE_PATH",
                "NODE_COMPILE_CACHE",
                "PYTHONPYCACHEPREFIX",
                "COVERAGE_FILE",
            )
        }
        cls.environment.update(
            HOME=str(cls.base / "home"),
            TMPDIR=str(cls.base / "tmp"),
            XDG_CONFIG_HOME=str(cls.base / "xdg"),
            XDG_CACHE_HOME=str(cls.base / "cache"),
            XDG_DATA_HOME=str(cls.base / "data"),
            PYTHONDONTWRITEBYTECODE="1",
            AGENT_HARNESS_SCRATCH_DIR=str(cls.base / "provision-scratch"),
            PLANNOTATOR_UPDATE_CHECK="0",
            NO_UPDATE_NOTIFIER="1",
        )
        # Coverage's source filter must include the fixture copy at trace time;
        # [paths] then maps only this byte-identical copy back to the real source.
        startup = cls.environment.get("COVERAGE_PROCESS_START")
        if startup:
            fixture_config = cls.base / "coverage-fixture.ini"
            fixture_config.write_text(
                Path(startup)
                .read_text()
                .replace(
                    "source = " + str(REPO / "tools"),
                    "source =\n    "
                    + str(REPO / "tools")
                    + "\n    "
                    + str(cls.repo / "tools"),
                )
            )
            cls.environment["COVERAGE_PROCESS_START"] = str(fixture_config)
        result = cls.process("provision")
        if result.returncode:
            message = "real fixture provisioning failed: " + result.stderr
            raise AssertionError(message)
        cls.initial_manifest = (cls.runtime / "manifest.json").read_bytes()
        cls.initial_state = loads(cls.initial_manifest)
        cls.saved_skill = cls.base / "generated-skill-backup"
        shutil.copytree(cls.skill, cls.saved_skill, symlinks=True)

    @classmethod
    def tearDownClass(cls) -> None:
        """Prove the production source stayed byte-identical."""
        if source_digests(REPO) != cls.helper_hash:
            message = (
                "production source changed during E2E execution; "
                "coverage must not be aliased"
            )
            raise AssertionError(message)

    @classmethod
    def process(
        cls,
        action: str,
        *,
        target: Target = Target(),
        environment: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        """Run the real launcher under the fixture environment."""
        if source_digests(cls.repo) != cls.helper_hash:
            message = "fixture helper source changed"
            raise AssertionError(message)
        if source_digests(REPO) != cls.helper_hash:
            message = (
                "production source changed during E2E execution; "
                "coverage must not be aliased"
            )
            raise AssertionError(message)
        command = [
            sys.executable,
            "-B",
            str(cls.helper),
            action,
            "--config-dir",
            str(target.config or cls.config),
        ]
        if target.expected_skill and action not in ("command", "doctor"):
            command += ["--skill-dir", str(target.skill or cls.skill)]
        return subprocess.run(
            command,
            cwd=cls.repo,
            env=environment or cls.environment,
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
        )

    def invoke(
        self,
        action: str,
        *,
        expected: int = 0,
        fragment: str | None = None,
        target: Target = Target(),
        environment: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        """Run the launcher, require its exit status and optional message."""
        result = self.process(
            action,
            target=target,
            environment=environment,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        if fragment:
            self.assertIn(fragment, result.stderr)
        return result

    def report(self, action: str) -> object:
        """Run the launcher successfully and return its parsed JSON report."""
        return loads(self.invoke(action).stdout)

    @contextmanager
    def changed(self, path: Path, data: bytes) -> Iterator[None]:
        """Temporarily replace the file and restore its bytes afterwards."""
        original = path.read_bytes()
        path.write_bytes(data)
        try:
            yield
        finally:
            path.write_bytes(original)

    @contextmanager
    def changed_json(self, path: Path, value: object) -> Iterator[None]:
        """Temporarily replace the file with the JSON text of the value."""
        with self.changed(path, json.dumps(value).encode()):
            yield

    @contextmanager
    def absent(self, path: Path) -> Iterator[Path]:
        """Move the path away and restore it afterwards."""
        saved = self.base / ("saved-" + uuid.uuid4().hex)
        path.rename(saved)
        try:
            yield saved
        finally:
            if path.is_symlink() or path.is_file():
                path.unlink()
            elif path.exists():
                shutil.rmtree(path)
            saved.rename(path)

    @contextmanager
    def pending_root(
        self,
    ) -> Iterator[tuple[Path, Path, Path, dict[str, object], dict[str, object]]]:
        """Stage a candidate root and its publication journal, then clean both."""
        candidate = self.runtime.parent / (".agent-harness-stage-" + uuid.uuid4().hex)
        shutil.copytree(self.runtime, candidate, symlinks=True)
        expected = dict(
            mapping(
                field(loads((self.runtime / "manifest.json").read_bytes()), "files")
            )
        )
        expected["manifest.json"] = {
            "sha256": digest((self.runtime / "manifest.json").read_bytes())
        }
        record: dict[str, object] = {
            "version": 1,
            "destination": str(self.runtime),
            "token": candidate.name,
            "expected": expected,
        }
        stage_marker = candidate / ".agent-harness-stage.json"
        stage_marker.write_text(json.dumps(record))
        identity = candidate.stat()
        journal = dict(
            record,
            candidate=str(candidate),
            candidate_id=[identity.st_dev, identity.st_ino],
        )
        marker = self.runtime / ".agent-harness-publication.json"
        marker.write_text(json.dumps(journal))
        try:
            yield marker, candidate, stage_marker, record, journal
        finally:
            if marker.exists() or marker.is_symlink():
                marker.unlink()
            if candidate.exists():
                shutil.rmtree(candidate)

    def test_cli_inputs_missing_executables_and_real_doctor(self) -> None:
        """Invalid inputs and missing executables fail; the real doctor passes.

        Scenario: dependency-provisioning/print-drawio-command/e2e/negative
        Scenario: dependency-provisioning/doctor/e2e/positive
        Scenario: dependency-provisioning/doctor/e2e/negative
        """
        self.assertEqual(field(self.report("command"), 0), "node")
        report = self.report("doctor")
        self.assertTrue(all(field(item, "ok") for item in mapping(report).values()))
        self.invoke(
            "check",
            target=Target(expected_skill=False),
            expected=1,
            fragment="--skill-dir is required",
        )
        self.invoke(
            "check",
            target=Target(config=Path("relative")),
            expected=1,
            fragment="canonical",
        )
        self.invoke(
            "check",
            target=Target(config=self.base / "missing"),
            expected=1,
            fragment="does not exist",
        )
        for target in (
            self.config,
            self.runtime,
            self.runtime / "nested",
            self.config.parent,
        ):
            with self.subTest(target=target):
                self.invoke(
                    "check",
                    target=Target(skill=target),
                    expected=1,
                    fragment="separate",
                )
        with self.absent(self.runtime) as saved:
            self.runtime.symlink_to(saved, target_is_directory=True)
            self.invoke("check", expected=1, fragment="destination is a symlink")
        skill_alias = self.base / "skill-alias"
        skill_alias.symlink_to(self.skill, target_is_directory=True)
        self.invoke(
            "check",
            target=Target(skill=skill_alias),
            expected=1,
            fragment="canonical",
        )
        empty_path = self.base / "empty-path"
        empty_path.mkdir()
        missing = dict(self.environment, PATH=str(empty_path))
        result = self.process("doctor", environment=missing)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(field(loads(result.stdout), "node", "ok"))
        self.invoke(
            "provision", environment=missing, expected=1, fragment="node is required"
        )
        node_only = self.base / "node-only"
        node_only.mkdir()
        node_only.joinpath("node").symlink_to(
            cast("str", shutil.which("node", path=self.environment.get("PATH")))
        )
        self.invoke(
            "provision",
            environment=dict(self.environment, PATH=str(node_only)),
            expected=1,
            fragment="npm is required",
        )
        failing_node = dict(self.environment, NODE_OPTIONS="--not-a-real-option")
        result = self.process("doctor", environment=failing_node)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(
            field(loads(result.stdout), "node", "reason"),
            "version/help capability check failed",
        )
        lock = self.config / ".agent-harness-dependencies.lock"
        lock.mkdir()
        try:
            self.invoke("check", expected=1, fragment="locked")
        finally:
            lock.rmdir()

    def test_metadata_conflicts_and_real_npm_failure(self) -> None:
        """Metadata conflicts and a real npm failure publish nothing.

        Scenario: dependency-provisioning/provision/e2e/negative
        """
        package_path = self.repo / "dependencies/package.json"
        lock_path = self.repo / "dependencies/package-lock.json"
        package = loads(package_path.read_text())
        lock = loads(lock_path.read_text())
        extra = loads(package_path.read_text())
        child(extra, "dependencies")["unexpected"] = "1.0.0"
        with self.changed_json(package_path, extra):
            self.invoke("provision", expected=1, fragment="two exact version pins")
        ranged = loads(package_path.read_text())
        child(ranged, "dependencies")["@drawio/mcp"] = "^1.5.0"
        with self.changed_json(package_path, ranged):
            self.invoke("provision", expected=1, fragment="two exact version pins")
        drift = loads(lock_path.read_text())
        child(drift, "packages", "")["dependencies"] = {}
        with self.changed_json(lock_path, drift):
            self.invoke("provision", expected=1, fragment="disagree")
        for change in ({"version": "0.0.0"}, {"integrity": ""}):
            broken = loads(lock_path.read_text())
            child(broken, "packages", "node_modules/@drawio/mcp").update(
                mapping(change)
            )
            with self.subTest(change=change), self.changed_json(lock_path, broken):
                self.invoke(
                    "provision", expected=1, fragment="pinned package integrity"
                )
        with self.changed(package_path, b"not-json: fixture-private-value"):
            failure = self.invoke(
                "provision", expected=1, fragment="metadata operation failed"
            )
            self.assertNotIn("fixture-private-value", failure.stderr)
        with self.changed(package_path, package_path.read_bytes() + b"\n"):
            self.invoke("provision", expected=1, fragment="pins or source changed")
        failed_lock = loads(lock_path.read_text())
        child(failed_lock, "packages", "node_modules/@drawio/mcp")["resolved"] = (
            self.base / "absent-package.tgz"
        ).as_uri()
        failed_config = self.base / "failed-npm-config"
        failed_config.mkdir()
        offline = self.environment.copy()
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
        with self.changed_json(lock_path, failed_lock):
            self.invoke(
                "provision",
                target=Target(
                    config=failed_config, skill=self.base / "failed-npm-skill"
                ),
                environment=offline,
                expected=1,
                fragment="dependency command failed",
            )
        self.assertFalse((failed_config / ".agent-harness-dependencies").exists())
        # Keep the actual pinned tarball and integrity, but lie about its version
        # in fixture metadata. The real npm extraction must be rejected by the
        # helper's post-install version check.
        wrong_package = loads(package_path.read_text())
        wrong_lock = loads(lock_path.read_text())
        child(wrong_package, "dependencies")["@drawio/mcp"] = "0.0.0"
        mapping(child(wrong_lock, "packages", "")["dependencies"])["@drawio/mcp"] = (
            "0.0.0"
        )
        child(wrong_lock, "packages", "node_modules/@drawio/mcp")["version"] = "0.0.0"
        mismatch_config = self.base / "mismatch-config"
        mismatch_config.mkdir()
        with (
            self.changed_json(package_path, wrong_package),
            self.changed_json(lock_path, wrong_lock),
        ):
            self.invoke(
                "provision",
                target=Target(
                    config=mismatch_config, skill=self.base / "mismatch-skill"
                ),
                expected=1,
                fragment="does not match its version pin",
            )
        self.assertFalse((mismatch_config / ".agent-harness-dependencies").exists())
        self.assertEqual(loads(package_path.read_text()), package)
        self.assertEqual(loads(lock_path.read_text()), lock)

    def test_owned_state_and_filesystem_rejections(self) -> None:
        """Invalid ownership state and unsafe entries block every action.

        Scenario: dependency-provisioning/check-removal-safety/e2e/negative
        """
        manifest = self.runtime / "manifest.json"
        updates: list[dict[str, object]] = [
            {"version": 2},
            {"skill_dir": "/wrong-fixture-skill"},
            {"skill_created": 1},
            {"files": []},
            {"skill_files": []},
        ]
        for update in updates:
            with (
                self.subTest(update=update),
                self.changed_json(
                    manifest, dict(mapping(self.initial_state), **update)
                ),
            ):
                self.invoke(
                    "check", expected=1, fragment="ownership manifest is invalid"
                )
        with self.absent(manifest):
            self.invoke("check", expected=1, fragment="no valid ownership manifest")
        other_manifest = self.base / "other-manifest.json"
        other_manifest.write_bytes(self.initial_manifest)
        with self.absent(manifest):
            manifest.symlink_to(other_manifest)
            self.invoke("check", expected=1, fragment="no valid ownership manifest")
        changed_state = dict(mapping(self.initial_state), files={})
        with self.changed_json(manifest, changed_state):
            self.invoke("remove", expected=1, fragment="owned dependency files changed")
        with self.changed(manifest, b"malformed fixture-private-state"):
            result = self.invoke(
                "check", expected=1, fragment="metadata operation failed"
            )
            self.assertNotIn("fixture-private-state", result.stderr)
        outside = self.base / "outside.txt"
        outside.write_text("fixture only")
        external = self.skill / "external"
        external.symlink_to(outside)
        try:
            self.invoke("remove", expected=1, fragment="symlink outside")
        finally:
            external.unlink()
        fifo = self.skill / "named-pipe"
        os.mkfifo(fifo)
        try:
            self.invoke("check", expected=1, fragment="non-regular")
        finally:
            fifo.unlink()
        with self.absent(self.skill):
            self.skill.write_bytes(b"not a directory")
            self.invoke(
                "check", expected=1, fragment="physical dependency or skill directory"
            )
        with (
            self.absent(self.skill),
            self.changed_json(
                manifest, dict(mapping(self.initial_state), skill_created=False)
            ),
        ):
            self.invoke("provision", expected=1, fragment="adopted skill is missing")
        with self.absent(self.skill):
            self.assertEqual(
                field(self.report("provision"), "result"), "already provisioned"
            )
            self.assertTrue((self.skill / "scripts/search.py").is_file())
        self.assertEqual(
            field(self.report("check"), "result", "ownership"), "safe to remove"
        )

    def test_skill_bytecode_and_unknown_cache_preservation(self) -> None:
        """Generated bytecode is accepted; altered or unknown cache content is kept.

        Scenario: dependency-provisioning/verify-generated-bytecode/e2e/positive
        Scenario: dependency-provisioning/verify-generated-bytecode/e2e/negative
        """
        source = self.skill / "scripts/core.py"
        cache = self.skill / "scripts/__pycache__"
        cache.mkdir()
        self.addCleanup(lambda: shutil.rmtree(cache) if cache.exists() else None)
        cache_file = cache / ("core." + sys.implementation.cache_tag + ".pyc")
        for mode in (
            py_compile.PycInvalidationMode.TIMESTAMP,
            py_compile.PycInvalidationMode.CHECKED_HASH,
            py_compile.PycInvalidationMode.UNCHECKED_HASH,
        ):
            with self.subTest(mode=mode):
                py_compile.compile(
                    str(source),
                    cfile=str(cache_file),
                    doraise=True,
                    invalidation_mode=mode,
                )
                self.invoke("check")
        py_compile.compile(str(source), cfile=str(cache_file), doraise=True)
        valid = cache_file.read_bytes()
        bad_cases = [
            b"short",
            b"xxxx" + valid[4:],
            valid[:4] + (255).to_bytes(4, "little") + valid[8:],
            valid[:8] + bytes(8) + valid[16:],
            valid + b"user-notes",
            valid[:16] + bytes(2_000_000),
        ]
        for data in bad_cases:
            with self.subTest(case=(len(data), data[:8])):
                cache_file.write_bytes(data)
                self.invoke("remove", expected=1, fragment="differs or is incomplete")
                self.assertEqual(cache_file.read_bytes(), data)
        cache_file.unlink()
        cache_file.symlink_to(source)
        self.invoke("check", expected=1, fragment="differs or is incomplete")
        cache_file.unlink()
        missing = cache / ("missing." + sys.implementation.cache_tag + ".pyc")
        missing.write_bytes(valid)
        self.invoke("check", expected=1, fragment="differs or is incomplete")
        missing.unlink()
        py_compile.compile(str(source), cfile=str(cache_file), doraise=True)
        with self.changed(source, source.read_bytes() + b"\n# fixture user edit\n"):
            self.invoke("check", expected=1, fragment="differs or is incomplete")
        cache_file.unlink()
        self.invoke("check", expected=1, fragment="differs or is incomplete")
        note = cache / "personal-note.txt"
        note.write_text("preserve this fixture note")
        py_compile.compile(str(source), cfile=str(cache_file), doraise=True)
        self.invoke("remove", expected=1, fragment="differs or is incomplete")
        self.assertEqual(note.read_text(), "preserve this fixture note")
        shutil.rmtree(cache)
        search_environment = self.environment.copy()
        search_environment.pop("PYTHONDONTWRITEBYTECODE", None)
        result = subprocess.run(
            [
                sys.executable,
                "-X",
                "pycache_prefix=",
                str(self.skill / "scripts/search.py"),
                "keyboard focus",
                "--domain",
                "ux",
            ],
            cwd=self.base,
            env=search_environment,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("focus", result.stdout.lower())
        self.invoke("provision")
        compiled = list(cache.glob("*.pyc"))
        self.assertTrue(compiled)

    def reject_invalid_journal_updates(
        self, marker: Path, journal: dict[str, object]
    ) -> None:
        """Require every invalid journal field to be refused."""
        updates: list[dict[str, object]] = [
            {"version": 2},
            {"destination": str(self.base / "wrong")},
            {"expected": []},
            {"candidate": str(self.base / "outside-candidate")},
            {"candidate": str(self.config / "unowned")},
            {"candidate_id": [0, 0]},
        ]
        for update in updates:
            with (
                self.subTest(update=update),
                self.changed_json(marker, dict(journal, **update)),
            ):
                self.invoke("check", expected=1)

    def reject_changed_marker_and_candidate(
        self,
        candidate: Path,
        stage_marker: Path,
        record: dict[str, object],
    ) -> None:
        """Require a changed marker, candidate or provenance to be refused."""
        foreign = self.runtime / "foreign-user-file"
        foreign.write_text("preserve")
        try:
            self.invoke("remove", expected=1, fragment="unknown or changed content")
            self.assertEqual(foreign.read_text(), "preserve")
        finally:
            foreign.unlink()
        owner = "wrong-owner"
        with self.changed_json(stage_marker, dict(record, token=owner)):
            self.invoke("check", expected=1, fragment="ownership differs")
        with self.absent(stage_marker):
            self.invoke("check")
            stage_marker.symlink_to(self.runtime / "manifest.json")
            self.invoke("check", expected=1, fragment="no ownership provenance")
        unknown = candidate / "foreign"
        unknown.write_text("preserve")
        try:
            self.invoke("remove", expected=1, fragment="candidate changed")
            self.assertTrue(unknown.exists())
        finally:
            unknown.unlink()
        with (
            self.absent(candidate / "package.json"),
            self.absent(self.runtime / "package.json"),
        ):
            self.invoke("check", expected=1, fragment="candidate changed")
        with self.absent(stage_marker), self.absent(self.runtime / "package.json"):
            self.invoke("check", expected=1, fragment="no ownership provenance")

    def validate_transaction_journal(self) -> None:
        """Validate and recover a staged publication journal."""
        with self.pending_root() as (marker, candidate, stage_marker, record, journal):
            self.invoke("check")
            self.reject_invalid_journal_updates(marker, journal)
            saved_marker = marker.read_bytes()
            marker.unlink()

            marker.symlink_to(stage_marker)
            try:
                self.invoke("check", expected=1, fragment="marker is a symlink")
            finally:
                marker.unlink()
                marker.write_bytes(saved_marker)
            self.reject_changed_marker_and_candidate(candidate, stage_marker, record)
            missing_candidate = self.config / (
                ".agent-harness-stage-absent-" + uuid.uuid4().hex
            )
            with self.changed_json(
                marker, dict(journal, candidate=str(missing_candidate))
            ):
                with self.absent(self.runtime / "package.json"):
                    self.invoke("check", expected=1, fragment="candidate is missing")
                self.invoke("check")
            with self.absent(self.runtime / "manifest.json"):
                self.invoke("check")
            manifest = self.runtime / "manifest.json"
            saved_manifest = manifest.read_bytes()
            manifest.unlink()
            self.assertEqual(
                field(self.report("provision"), "result"), "already provisioned"
            )
            self.assertEqual(manifest.read_bytes(), saved_manifest)
            self.assertFalse(candidate.exists())
            self.assertFalse(marker.exists())

    def recover_with_absent_candidate(self) -> None:
        """Provision again when the journal names an absent candidate."""
        with self.pending_root() as (
            marker,
            _candidate,
            _stage_marker,
            _record,
            journal,
        ):
            absent = self.config / (".agent-harness-stage-absent-" + uuid.uuid4().hex)
            with self.changed_json(marker, dict(journal, candidate=str(absent))):
                self.invoke("provision")
            # changed_json restores this test's marker; remove it before the next
            # real invocation.
            marker.unlink()

    def test_transaction_journals_validate_provenance_and_recover(self) -> None:
        """Valid journals recover; invalid provenance is refused.

        Scenario: dependency-provisioning/resume-publication/e2e/positive
        """
        self.validate_transaction_journal()
        self.recover_with_absent_candidate()

    def test_transaction_skill_and_dangling_link_recovery(self) -> None:
        """Skill and dangling-link publications recover.

        Scenario: dependency-provisioning/resume-publication/e2e/negative
        """
        candidate = self.skill.parent / (".agent-harness-stage-" + uuid.uuid4().hex)
        shutil.copytree(self.runtime / "skill-source", candidate, symlinks=True)
        expected = field(self.initial_state, "skill_files")
        record: dict[str, object] = {
            "version": 1,
            "destination": str(self.skill),
            "token": candidate.name,
            "expected": expected,
        }
        (candidate / ".agent-harness-stage.json").write_text(json.dumps(record))
        identity = candidate.stat()
        journal = dict(
            record,
            candidate=str(candidate),
            candidate_id=[identity.st_dev, identity.st_ino],
        )
        try:
            with self.absent(self.skill):
                self.skill.mkdir()
                (self.skill / ".agent-harness-publication.json").write_text(
                    json.dumps(journal)
                )
                self.invoke("check")
                self.invoke("provision")
                self.assertTrue((self.skill / "SKILL.md").is_file())
                self.assertFalse(candidate.exists())
        finally:
            if candidate.exists():
                shutil.rmtree(candidate)
        dangling = self.runtime / "fixture-dangling"
        dangling.symlink_to("fixture-missing")
        manifest = self.runtime / "manifest.json"
        state = loads(manifest.read_text())
        child(state, "files")["fixture-dangling"] = {"link": "fixture-missing"}
        try:
            with self.changed_json(manifest, state), self.pending_root():
                self.invoke("provision")
                self.assertTrue(dangling.is_symlink())
                self.assertFalse(dangling.exists())
        finally:
            dangling.unlink()

    def test_uninstall_and_adopt_existing_generated_skill(self) -> None:
        """Remove a pending installation, then adopt and keep an existing skill.

        Scenario: dependency-provisioning/remove/e2e/positive
        """
        with self.pending_root() as (
            _marker,
            candidate,
            _stage_marker,
            _record,
            _journal,
        ):
            self.assertEqual(field(self.report("remove"), "result"), "removed")
            self.assertFalse(candidate.exists())
        self.assertFalse(self.runtime.exists())
        self.assertFalse(self.skill.exists())
        self.assertEqual(field(self.report("remove"), "result"), "not provisioned")
        self.assertEqual(
            field(self.report("check"), "result", "ownership"), "not provisioned"
        )
        shutil.copytree(self.saved_skill, self.skill, symlinks=True)
        self.assertEqual(
            field(self.report("provision"), "result"),
            "provisioned (existing skill adopted)",
        )
        guide = self.skill / "SKILL.md"
        guide.write_bytes(
            guide.read_bytes() + b"\nUser edit to an adopted fixture skill.\n"
        )
        self.assertEqual(field(self.report("remove"), "result"), "removed")
        self.assertTrue(
            guide.read_bytes().endswith(b"User edit to an adopted fixture skill.\n")
        )


if __name__ == "__main__":
    unittest.main()
