"""Exercise the entire installer helper through real child-process entrypoints.

Set FRAMEWORK_ASSETS_COVERAGE_DIR to collect parallel child coverage. Unit and
component data must never be combined with this E2E-only scope. The caller owns
TMPDIR and all reports. No helper functions or operating-system calls are faked.
"""

from __future__ import annotations

import errno
import hashlib
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

HELPER = Path(__file__).resolve().parents[2] / "tools/manage_framework_assets.py"
ENTRY = """import resource
import signal
import sys

sys.path.insert(0, sys.argv.pop(1))
import manage_framework_assets

mode = sys.argv.pop(1)
limited = mode == "limited"
if mode == "pause":
    watched = sys.argv.pop(1)
    gate = sys.argv.pop(1)
    paused = []

    def pause_at_watched_open(event, arguments):
        # Observe only; the helper and its real open call are unchanged.
        if event == "open" and not paused and str(arguments[0]) == watched:
            paused.append(watched)
            with open(gate, "rb") as stream:
                stream.read(1)

    sys.addaudithook(pause_at_watched_open)
original = resource.getrlimit(resource.RLIMIT_FSIZE)
if limited:
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    resource.setrlimit(resource.RLIMIT_FSIZE, (1, original[1]))
try:
    result = manage_framework_assets.main(sys.argv[1:])
finally:
    if limited:
        resource.setrlimit(resource.RLIMIT_FSIZE, original)
raise SystemExit(result)
"""


class FrameworkAssetsCliTests(unittest.TestCase):
    """Use disposable files and observable status/content preservation oracles."""

    def setUp(self) -> None:
        """Create isolated source, destination and composition-root launcher."""
        temporary = tempfile.TemporaryDirectory(prefix="framework-assets-cli-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "source"
        self.target = self.root / "target"
        self.source.mkdir()
        self.target.mkdir()
        self.launcher = self.root / "entry.py"
        self.launcher.write_text(ENTRY, encoding="utf-8")
        self.marker = self.target / ".agent-harness-installed"

    def command(
        self,
        arguments: Sequence[str],
        *,
        imported: bool = False,
        limited: bool = False,
        pause: Sequence[str] = (),
    ) -> list[str]:
        """Build a command targeting only the real helper/composition root."""
        command = [sys.executable, "-B"]
        coverage = os.environ.get("FRAMEWORK_ASSETS_COVERAGE_DIR")
        if coverage is not None:
            command.extend(
                [
                    "-m",
                    "coverage",
                    "run",
                    "--branch",
                    "--parallel-mode",
                    "--rcfile=" + os.devnull,
                    "--include=" + str(HELPER),
                    "--data-file=" + str(Path(coverage) / ".coverage"),
                ]
            )
        if pause:
            command.extend([str(self.launcher), str(HELPER.parent), "pause", *pause])
        elif imported or limited:
            command.extend(
                [
                    str(self.launcher),
                    str(HELPER.parent),
                    "limited" if limited else "normal",
                ]
            )
        else:
            command.append(str(HELPER))
        command.extend(arguments)
        return command

    def environment(self) -> dict[str, str]:
        """Confine each child's bytecode and temporary/cache locations."""
        return dict(
            os.environ,
            PYTHONDONTWRITEBYTECODE="1",
            PYTHONPATH="",
            PYTHONPYCACHEPREFIX=str(self.root / "bytecode"),
            TMPDIR=str(self.root),
        )

    def invoke(
        self,
        arguments: Sequence[str],
        *,
        imported: bool = False,
        limited: bool = False,
    ) -> subprocess.CompletedProcess[bytes]:
        """Run the unmodified script or its imported main in a real process."""
        command = self.command(arguments, imported=imported, limited=limited)
        return subprocess.run(
            command,
            cwd=self.root,
            env=self.environment(),
            capture_output=True,
            check=False,
            timeout=30,
        )

    def run_helper(
        self,
        action: str = "check",
        filename: str = "",
        *,
        imported: bool = False,
        limited: bool = False,
    ) -> subprocess.CompletedProcess[bytes]:
        """Supply the helper's actual four-argument contract."""
        return self.invoke(
            [str(self.source), str(self.target), action, filename],
            imported=imported,
            limited=limited,
        )

    def put(self, root: Path, name: str, data: bytes = b"original") -> Path:
        """Create one owned fixture file with exact content."""
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def own(self, name: str, data: bytes = b"original") -> None:
        """Record an exact installed digest without invoking any fake core."""
        with self.marker.open("a", encoding="utf-8") as stream:
            stream.write(hashlib.sha256(data).hexdigest() + "  " + name + "\n")

    def assert_failure(self, result: subprocess.CompletedProcess[bytes]) -> None:
        """Require a controlled ownership/publication rejection."""
        self.assertEqual(result.returncode, 1, result.stderr.decode())
        self.assertIn(
            b"framework ownership preflight/publication failed",
            result.stderr,
        )

    def test_usage_unknown_action_and_empty_check(self) -> None:
        """Usage and action failures preserve state; both real entries work.

        Scenario: skill-asset-guard/check-ownership/e2e/positive
        """
        for arguments in ([], ["--help"], ["one", "two", "three"]):
            with self.subTest(arguments=arguments):
                result = self.invoke(arguments)
                self.assertEqual(result.returncode, 2)
                self.assertIn(b"usage: manage_framework_assets.py", result.stderr)
                self.assertFalse(self.marker.exists())
        self.assert_failure(self.run_helper("unknown"))
        self.assertEqual(self.run_helper().returncode, 0)
        self.assertEqual(self.run_helper(imported=True).returncode, 0)

    def test_unsafe_copy_names_and_relative_target_are_rejected(self) -> None:
        """Lexical path rejection never touches an outside or existing file."""
        outside = self.put(self.root, "outside", b"preserve")
        for name in (
            "",
            ".",
            "../outside",
            "skills/workflow-data/../outside",
            "a//b",
            str(outside),
        ):
            with self.subTest(name=name):
                self.assert_failure(self.run_helper("copy", name))
                self.assertEqual(outside.read_bytes(), b"preserve")
        result = self.invoke([str(self.source), "../target", "check", ""])
        self.assert_failure(result)
        self.assertFalse(self.marker.exists())

    def test_invalid_marker_rows_do_not_grant_ownership(self) -> None:
        """Malformed legacy rows are ignored and cannot adopt foreign roots."""
        checksum = hashlib.sha256(b"original").hexdigest()
        self.marker.write_text(
            "no separator\nshort  skills/workflow-data/file\n"
            + "G" * 64
            + "  skills/workflow-data/file\n"
            + checksum
            + "  \n"
            + checksum
            + "  /outside\n"
            + checksum
            + "  ../outside\n",
            encoding="utf-8",
        )
        before = self.marker.read_bytes()
        self.assertEqual(self.run_helper().returncode, 0)
        (self.target / "skills/workflow-data").mkdir(parents=True)
        self.assert_failure(self.run_helper())
        self.assertEqual(self.marker.read_bytes(), before)

    def test_marker_symlink_and_nonregular_marker_fail(self) -> None:
        """Ownership evidence cannot be a symlink or a special file.

        Scenario: skill-asset-guard/check-ownership/e2e/negative
        """
        foreign = self.put(self.root, "foreign", b"preserve")
        self.marker.symlink_to(foreign)
        self.assert_failure(self.run_helper())
        self.assertEqual(foreign.read_bytes(), b"preserve")
        self.marker.unlink()
        os.mkfifo(self.marker)
        self.assert_failure(self.run_helper())

    def test_unreadable_reserved_and_retired_trees_fail_before_mutation(self) -> None:
        """Real traversal denial must not turn hidden foreign files into emptiness."""
        self.put(self.source, "skills/workflow-data/assets/form.md")
        for root in (
            "skills/workflow-quality",
            "skills/workflow-planning",
            "templates",
        ):
            with self.subTest(root=root):
                owned = self.put(self.target, root + "/owned.txt")
                foreign = self.put(self.target, root + "/foreign.txt", b"preserve")
                if root != "templates":
                    self.own(root + "/owned.txt")
                marker = self.marker.read_bytes()
                directory = owned.parent
                directory.chmod(0)
                try:
                    with self.assertRaises(PermissionError):
                        list(directory.iterdir())
                    self.assert_failure(self.run_helper())
                    self.assert_failure(self.run_helper("reserve"))
                    self.assertFalse((self.target / "skills/workflow-data").exists())
                finally:
                    directory.chmod(0o700)
                self.assertEqual(owned.read_bytes(), b"original")
                self.assertEqual(foreign.read_bytes(), b"preserve")
                self.assertEqual(self.marker.read_bytes(), marker)
                owned.unlink()
                foreign.unlink()
                directory.rmdir()

    def test_unowned_roots_and_unsafe_skills_parent_are_preserved(self) -> None:
        """Skill roots reject foreign directories/files/symlinks."""
        for name in ("skills/workflow-data", "skills/workflow-planning"):
            with self.subTest(name=name):
                root = self.target / name
                root.parent.mkdir(exist_ok=True)
                root.mkdir()
                self.assert_failure(self.run_helper())
                root.rmdir()
                root.write_bytes(b"foreign")
                self.assert_failure(self.run_helper())
                self.assertEqual(root.read_bytes(), b"foreign")
                root.unlink()
                root.symlink_to(self.source, target_is_directory=True)
                self.assert_failure(self.run_helper())
                self.assertTrue(root.is_symlink())
                root.unlink()
        (self.target / "skills").rmdir()
        (self.target / "skills").symlink_to(self.source, target_is_directory=True)
        self.assert_failure(self.run_helper())

    def test_owned_tree_unknown_edits_symlinks_and_specials(self) -> None:
        """Exact marker ownership admits known bytes but never foreign paths.

        Scenario: skill-asset-guard/check-ownership/e2e/negative
        """
        name = "skills/workflow-data/nested/module.py"
        path = self.put(self.target, name)
        self.own(name)
        self.own(name, b"new")
        self.assertEqual(self.run_helper().returncode, 0)
        path.write_bytes(b"new")
        self.assertEqual(self.run_helper().returncode, 0)
        path.write_bytes(b"edited")
        self.assert_failure(self.run_helper())
        path.write_bytes(b"original")
        unknown = self.put(self.target, "skills/workflow-data/unknown", b"foreign")
        self.assert_failure(self.run_helper())
        unknown.unlink()
        unknown.mkdir()
        self.assert_failure(self.run_helper())
        unknown.rmdir()
        unknown.symlink_to(self.source)
        self.assert_failure(self.run_helper())
        unknown.unlink()
        os.mkfifo(unknown)
        self.assert_failure(self.run_helper())
        self.assertEqual(path.read_bytes(), b"original")

    def test_retired_templates_and_unsafe_parent(self) -> None:
        """Retirement checks known/missing/edited and foreign legacy paths."""
        name = "templates/plans/plan.md"
        path = self.put(self.target, name)
        self.own(name)
        self.own("templates/missing.md")
        self.assertEqual(self.run_helper().returncode, 0)
        path.write_bytes(b"edit")
        self.assert_failure(self.run_helper())
        self.put(self.source, name)
        self.assertEqual(self.run_helper().returncode, 0)
        (self.source / name).unlink()
        (self.source / name).parent.rmdir()
        (self.source / "templates").rmdir()
        path.write_bytes(b"original")
        unknown = self.put(self.target, "templates/unknown", b"foreign")
        self.assert_failure(self.run_helper())
        unknown.unlink()
        unknown.mkdir()
        self.assert_failure(self.run_helper())
        unknown.rmdir()
        unknown.symlink_to(self.source)
        self.assert_failure(self.run_helper())
        unknown.unlink()
        path.unlink()
        path.parent.rmdir()
        path.parent.symlink_to(self.source, target_is_directory=True)
        self.assert_failure(self.run_helper())

    def test_retired_root_symlink_and_owned_leaf_symlink_fail(self) -> None:
        """Retired roots and digest inputs may not redirect to foreign files."""
        foreign = self.put(self.root, "foreign", b"preserve")
        retired = self.target / "templates"
        retired.symlink_to(self.source, target_is_directory=True)
        self.assert_failure(self.run_helper())
        retired.unlink()
        path = self.put(self.target, "templates/plan.md")
        self.own("templates/plan.md")
        path.unlink()
        path.symlink_to(foreign)
        self.assert_failure(self.run_helper())
        self.assertEqual(foreign.read_bytes(), b"preserve")

    def test_reserve_publish_replace_and_missing_file_recovery(self) -> None:
        """Real reservation and copy preserve both recorded release digests.

        Scenario: skill-asset-guard/reserve-directories/e2e/positive
        Scenario: skill-asset-guard/publish-skill-file/e2e/positive
        """
        name = "skills/workflow-planning/assets/form.md"
        source = self.put(self.source, name)
        self.assertEqual(self.run_helper("reserve").returncode, 0)
        self.assertTrue((self.target / "skills/workflow-planning/assets").is_dir())
        self.own(name)
        self.assertEqual(self.run_helper("reserve").returncode, 0)
        self.assertEqual(self.run_helper("copy", name).returncode, 0)
        destination = self.target / name
        self.assertEqual(destination.read_bytes(), b"original")
        source.write_bytes(b"new")
        self.own(name, b"new")
        self.assertEqual(self.run_helper("copy", name).returncode, 0)
        self.assertEqual(destination.read_bytes(), b"new")
        destination.unlink()
        self.assertEqual(self.run_helper("copy", name).returncode, 0)
        self.assertEqual(destination.read_bytes(), b"new")
        self.assertFalse(Path(str(destination) + ".harness-tmp").exists())

    def test_copy_rejects_edit_temporary_collision_and_permission_failure(self) -> None:
        """Publication failures preserve foreign bytes and recover explicitly.

        Scenario: skill-asset-guard/publish-skill-file/e2e/negative
        """
        name = "skills/workflow-data/module.py"
        self.put(self.source, name)
        destination = self.put(self.target, name, b"user edit")
        self.own(name)
        self.assert_failure(self.run_helper("copy", name))
        self.assertEqual(destination.read_bytes(), b"user edit")
        destination.unlink()
        temporary = self.put(self.target, name + ".harness-tmp", b"foreign temporary")
        self.assert_failure(self.run_helper("copy", name))
        self.assertEqual(temporary.read_bytes(), b"foreign temporary")
        temporary.unlink()
        destination.parent.chmod(0o500)
        try:
            self.assert_failure(self.run_helper("copy", name))
            self.assertFalse(destination.exists())
        finally:
            destination.parent.chmod(0o700)
        self.assertEqual(self.run_helper("copy", name).returncode, 0)
        self.assertEqual(destination.read_bytes(), b"original")

    def test_os_file_size_limit_cleans_owned_temporary_before_recovery(self) -> None:
        """A real child-only file-size limit fails writes without disk filling.

        Scenario: skill-asset-guard/publish-skill-file/e2e/negative
        """
        name = "skills/workflow-data/module.py"
        self.put(self.source, name, b"more than one byte")
        result = self.run_helper("copy", name, limited=True)
        self.assert_failure(result)
        self.assertFalse((self.target / name).exists())
        self.assertFalse((self.target / (name + ".harness-tmp")).exists())
        self.assertEqual(self.run_helper("copy", name).returncode, 0)
        self.assertEqual((self.target / name).read_bytes(), b"more than one byte")

    def test_mid_publication_edit_is_preserved_using_real_fifo_handshake(self) -> None:
        """Block the source read at the OS boundary, then edit owned bytes.

        Scenario: skill-asset-guard/publish-skill-file/e2e/negative
        """
        name = "skills/workflow-data/module.py"
        source = self.source / name
        source.parent.mkdir(parents=True)
        os.mkfifo(source)
        destination = self.put(self.target, name)
        self.own(name)
        arguments = [str(self.source), str(self.target), "copy", name]
        with subprocess.Popen(
            self.command(arguments),
            cwd=self.root,
            env=self.environment(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as child:
            try:
                # Opening the FIFO writer completes only when the real helper
                # has passed its first ownership check and opened its reader.
                # A bounded writer-side watchdog avoids hanging if an
                # unexpected early failure prevents that reader.
                watchdog = self.root / "fifo-writer.py"
                watchdog.write_text(
                    "import os,signal,sys\n"
                    "from pathlib import Path\n"
                    "signal.alarm(20)\n"
                    "with open(sys.argv[1], 'wb', buffering=0) as stream:\n"
                    "    Path(sys.argv[2]).write_bytes(b'user edit during copy')\n"
                    "    stream.write(b'new source bytes')\n",
                    encoding="utf-8",
                )
                writer = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        str(watchdog),
                        str(source),
                        str(destination),
                    ],
                    cwd=self.root,
                    env=self.environment(),
                    capture_output=True,
                    check=False,
                    timeout=25,
                )
                self.assertEqual(writer.returncode, 0, writer.stderr.decode())
                stdout, stderr = child.communicate(timeout=30)
                self.assertEqual(stdout, b"")
                self.assertEqual(child.returncode, 1, stderr.decode())
                self.assertIn(b"changed during publication", stderr)
            finally:
                if child.poll() is None:
                    child.kill()
                    child.communicate(timeout=30)
        self.assertEqual(destination.read_bytes(), b"user edit during copy")
        self.assertFalse(Path(str(destination) + ".harness-tmp").exists())

    def open_gate_writer(self, gate: Path, child: subprocess.Popen[bytes]) -> int:
        """Open the pause FIFO once the paused child has opened its reader."""
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if child.poll() is not None:
                self.fail("helper exited before reaching the pause point")
            try:
                return os.open(gate, os.O_WRONLY | os.O_NONBLOCK)
            except OSError as error:
                if error.errno != errno.ENXIO:
                    raise
            time.sleep(0.01)
        message = "helper did not reach the pause point within 20 seconds"
        raise self.failureException(message)

    def test_reservation_rejects_replaced_directory_after_admission(self) -> None:
        """Replace an admitted folder while the real helper is paused mid-check.

        Scenario: skill-asset-guard/reserve-directories/e2e/negative
        """
        self.put(self.source, "skills/workflow-data/module.py", b"new release")
        owned = self.put(self.target, "skills/workflow-data/module.py")
        self.own("skills/workflow-data/module.py")
        retired = self.put(self.target, "templates/retired.md")
        self.own("templates/retired.md")
        admitted = owned.parent
        backup = self.root / "admitted-package"
        gate = self.root / "pause-gate"
        os.mkfifo(gate)
        arguments = [str(self.source), str(self.target), "reserve", ""]
        replaced = False
        with subprocess.Popen(
            self.command(arguments, pause=(str(retired), str(gate))),
            cwd=self.root,
            env=self.environment(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as child:
            try:
                # The helper pauses when it opens the retired file: after it has
                # recorded the folder identities and before it reserves folders.
                writer = self.open_gate_writer(gate, child)
                try:
                    admitted.rename(backup)
                    replaced = True
                    admitted.mkdir()
                    os.write(writer, b"x")
                finally:
                    os.close(writer)
                stdout, stderr = child.communicate(timeout=30)
                self.assertEqual(stdout, b"")
                self.assertEqual(child.returncode, 1, stderr.decode())
                self.assertIn(b"reserved directory changed before publication", stderr)
                self.assertFalse(any(admitted.iterdir()))
            finally:
                if child.poll() is None:
                    child.kill()
                    child.communicate(timeout=30)
                if replaced:
                    admitted.rmdir()
                    backup.rename(admitted)
        self.assertEqual(owned.read_bytes(), b"original")


if __name__ == "__main__":
    unittest.main()
