"""Independent filesystem ownership cases for the installer publication guard."""

import contextlib
import hashlib
import io
import os
import subprocess
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Optional

from tests.test_template_contracts import package_resources
from tools.common.local_filesystem import LocalFileSystem
from tools.common.standard_console import StandardConsole
from tools.framework_assets.commands import main
from tools.framework_assets.service import GuardService

ROOT = Path(__file__).resolve().parents[2]
NAMES = (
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
# A fault hook runs before the guard's mkdir or link on a path; it replaces
# the source-text fault prelude of the single-file guard.
Prelude = Optional[Callable[[str, Path], None]]


class HookedFileSystem(LocalFileSystem):
    """The real filesystem adapter with a fault hook before mkdir and link."""

    def __init__(self, hook: Prelude) -> None:
        """Keep the hook, or None for no fault."""
        self.hook = hook

    def mkdir(
        self,
        path: Path,
        mode: int = 0o777,
        *,
        parents: bool = False,
        exist_ok: bool = False,
    ) -> None:
        """Run the hook, then create the directory."""
        if self.hook is not None:
            self.hook("mkdir", path)
        super().mkdir(path, mode, parents=parents, exist_ok=exist_ok)

    def link(self, source: Path, target: Path) -> None:
        """Run the hook, then create the hard link."""
        if self.hook is not None:
            self.hook("link", target)
        super().link(source, target)


class FrameworkOwnershipTests(unittest.TestCase):
    """Exercise reserved-root ownership with isolated real files."""

    def setUp(self) -> None:
        """Prepare an isolated source, target and ownership marker."""
        self.temporary = tempfile.TemporaryDirectory(prefix="framework-ownership-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "source"
        self.target = self.root / "target"
        self.source.mkdir()
        self.target.mkdir()
        self.marker = self.target / ".agent-harness-installed"

    def put(self, name: str, data: bytes = b"original") -> Path:
        """Create one target fixture file."""
        path = self.target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def own(self, name: str, data: bytes = b"original") -> None:
        """Record the fixture's exact owned digest."""
        with self.marker.open("a") as stream:
            stream.write(hashlib.sha256(data).hexdigest() + "  " + name + "\n")

    def guard(
        self, action: str = "check", name: str = "", prelude: Prelude = None
    ) -> subprocess.CompletedProcess[bytes]:
        """Run the guard's command line in process with an optional fault hook."""
        arguments = [str(self.source), str(self.target), action, name]
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = main(
                arguments, GuardService(HookedFileSystem(prelude)), StandardConsole()
            )
        return subprocess.CompletedProcess(
            arguments, status, stdout.getvalue().encode(), stderr.getvalue().encode()
        )

    def test_all_fourteen_unowned_empty_destinations_fail_without_mutation(
        self,
    ) -> None:
        """Reject every unowned reserved skill root.

        Scenario: skill-asset-guard/check-ownership/component/negative
        """
        for name in NAMES:
            with self.subTest(name=name):
                path = self.target / "skills" / ("workflow-" + name)
                path.mkdir(parents=True)
                self.assertEqual(self.guard().returncode, 1)
                self.assertFalse(any(path.iterdir()))
                self.assertFalse(self.marker.exists())
                path.rmdir()

    def test_file_and_symlink_destinations_fail(self) -> None:
        """Reject non-directory reserved roots."""
        path = self.put("skills/workflow-planning")
        self.assertEqual(self.guard().returncode, 1)
        path.unlink()
        path.symlink_to(self.source, target_is_directory=True)
        self.assertEqual(self.guard().returncode, 1)
        self.assertTrue(path.is_symlink())

    def test_unreadable_owned_and_retired_roots_fail_before_reservation(self) -> None:
        """Reject unreadable trees before reservation.

        Scenario: skill-asset-guard/check-ownership/component/negative
        """
        for root in ("skills/workflow-planning", "templates"):
            with self.subTest(root=root):
                path = self.put(root + "/owned.txt")
                foreign = self.put(root + "/foreign.txt", b"preserve")
                if root != "templates":
                    self.own(root + "/owned.txt")
                before = self.marker.read_bytes() if self.marker.exists() else None
                directory = path.parent
                directory.chmod(0)
                try:
                    with self.assertRaises(PermissionError):
                        list(directory.iterdir())
                    result = self.guard("reserve")
                    self.assertEqual(result.returncode, 1, result.stderr.decode())
                    self.assertIn(b"Permission denied", result.stderr)
                finally:
                    directory.chmod(0o700)
                self.assertEqual(path.read_bytes(), b"original")
                self.assertEqual(foreign.read_bytes(), b"preserve")
                self.assertEqual(
                    self.marker.read_bytes() if self.marker.exists() else None, before
                )
                path.unlink()
                foreign.unlink()
                directory.rmdir()

    def test_outside_copy_inputs_fail_without_creating_or_overwriting_paths(
        self,
    ) -> None:
        """Reject escaping filenames without touching outside paths."""
        outside = self.put("outside", b"preserve")
        for name in (
            "",
            ".",
            "../outside",
            "skills/../../outside",
            str(outside),
            "skills/workflow-planning//file",
            "skills/workflow-planning/./file",
        ):
            with self.subTest(name=name):
                result = self.guard("copy", name)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(outside.read_bytes(), b"preserve")
                self.assertFalse((self.target / "skills").exists())

    def test_owned_original_or_interrupted_new_digest_is_accepted(self) -> None:
        """Accept either recorded interrupted-install digest.

        Scenario: skill-asset-guard/check-ownership/component/positive
        """
        name = "skills/workflow-planning/SKILL.md"
        path = self.put(name)
        self.own(name)
        self.own(name, b"new")
        self.assertEqual(self.guard().returncode, 0)
        path.write_bytes(b"new")
        self.assertEqual(self.guard().returncode, 0)

    def test_changed_owned_file_fails(self) -> None:
        """Reject edited owned bytes."""
        name = "skills/workflow-planning/SKILL.md"
        self.put(name, b"foreign edit")
        self.own(name)
        self.assertEqual(self.guard().returncode, 1)

    def test_unknown_file_and_empty_directory_fail(self) -> None:
        """Reject foreign files and empty directories."""
        name = "skills/workflow-planning/SKILL.md"
        self.put(name)
        self.own(name)
        foreign = self.put("skills/workflow-planning/user-note")
        self.assertEqual(self.guard().returncode, 1)
        foreign.unlink()
        foreign.mkdir()
        self.assertEqual(self.guard().returncode, 1)

    def test_symlink_special_file_and_parent_fail(self) -> None:
        """Reject special files and redirecting ancestors."""
        name = "skills/workflow-planning/SKILL.md"
        path = self.put(name)
        self.own(name)
        path.unlink()
        path.symlink_to(self.source)
        self.assertEqual(self.guard().returncode, 1)
        path.unlink()
        os.mkfifo(path)
        self.assertEqual(self.guard().returncode, 1)
        path.unlink()
        path.parent.rmdir()
        path.parent.parent.rmdir()
        (self.target / "skills").symlink_to(self.source, target_is_directory=True)
        self.assertEqual(self.guard().returncode, 1)

    def test_changed_retired_template_fails_but_unrelated_stale_edit_does_not(
        self,
    ) -> None:
        """Keep strict retirement separate from legacy stale-file cleanup.

        Scenario: skill-asset-guard/retire-legacy-templates/component/positive
        """
        name = "templates/plans/delivery-plan.md"
        path = self.put(name)
        self.own(name)
        self.assertEqual(self.guard().returncode, 0)
        path.write_bytes(b"user edit")
        self.assertEqual(self.guard().returncode, 1)
        path.unlink()
        self.put("skills/ordinary/SKILL.md", b"user edit")
        self.own("skills/ordinary/SKILL.md")
        self.assertEqual(self.guard().returncode, 0)

    def test_retired_template_symlink_and_parent_fail(self) -> None:
        """Reject redirecting retired paths."""
        name = "templates/plans/delivery-plan.md"
        path = self.put(name)
        self.own(name)
        path.unlink()
        path.symlink_to(self.marker)
        self.assertEqual(self.guard().returncode, 1)
        path.unlink()
        path.parent.rmdir()
        path.parent.symlink_to(self.source, target_is_directory=True)
        self.assertEqual(self.guard().returncode, 1)

    def test_unknown_retired_template_is_preserved_and_blocks(self) -> None:
        """Preserve foreign retired-template contents.

        Scenario: skill-asset-guard/retire-legacy-templates/component/negative
        """
        name = "templates/plans/delivery-plan.md"
        self.put(name)
        self.own(name)
        foreign = self.put("templates/user-template.md", b"user template")
        self.assertEqual(self.guard().returncode, 1)
        self.assertEqual(foreign.read_bytes(), b"user template")

    def test_reservation_rechecks_foreign_directory_before_publication(self) -> None:
        """Reject a foreign directory introduced after preflight."""
        package = self.source / "skills/workflow-planning"
        package.mkdir(parents=True)
        self.assertEqual(self.guard().returncode, 0)
        foreign = self.target / "skills/workflow-planning"
        foreign.mkdir(parents=True)
        self.assertEqual(self.guard("reserve").returncode, 1)
        self.assertFalse(any(foreign.iterdir()))

    def test_missing_owned_files_allow_interrupted_install_retry(self) -> None:
        """Allow explicitly owned missing files during recovery.

        Scenario: skill-asset-guard/reserve-directories/component/positive
        """
        self.own("skills/workflow-planning/SKILL.md")
        package = self.source / "skills/workflow-planning"
        package.mkdir(parents=True)
        self.assertEqual(self.guard("reserve").returncode, 0)
        self.assertEqual(self.guard().returncode, 0)

    def test_intervening_mkdir_is_not_adopted(self) -> None:
        """Reject an intervening directory at exclusive mkdir.

        Scenario: skill-asset-guard/reserve-directories/component/negative
        """
        source = self.source / "skills/workflow-planning"
        source.mkdir(parents=True)
        raced = self.target / "skills/workflow-planning"

        def prelude(method: str, path: Path) -> None:
            if method == "mkdir" and path == raced:
                raced.mkdir()

        result = self.guard("reserve", prelude=prelude)
        self.assertEqual(result.returncode, 1, result.stderr.decode())
        self.assertTrue(raced.is_dir(), result.stderr.decode())
        self.assertFalse(any(raced.iterdir()))
        self.assertFalse(self.marker.exists())

    def test_intervening_file_at_publication_is_not_replaced(self) -> None:
        """Preserve an intervening publication destination."""
        name = "skills/workflow-planning/SKILL.md"
        source = self.source / name
        source.parent.mkdir(parents=True)
        source.write_bytes(b"new")
        self.own(name, b"new")

        def prelude(method: str, path: Path) -> None:
            if method == "link":
                with path.open("xb") as stream:
                    stream.write(b"foreign race")

        self.assertEqual(self.guard("copy", name, prelude).returncode, 1)
        self.assertEqual((self.target / name).read_bytes(), b"foreign race")
        self.assertFalse((self.target / (name + ".harness-tmp")).exists())

    def test_copy_preserves_intervening_foreign_file_and_temporary_file(self) -> None:
        """Protect foreign destination and temporary bytes.

        Scenario: skill-asset-guard/publish-skill-file/component/negative
        """
        name = "skills/workflow-planning/SKILL.md"
        source = self.source / name
        source.parent.mkdir(parents=True)
        source.write_bytes(b"new")
        self.put(name, b"foreign")
        self.own(name, b"new")
        self.assertEqual(self.guard("copy", name).returncode, 1)
        self.assertEqual((self.target / name).read_bytes(), b"foreign")
        (self.target / name).unlink()
        temporary = self.put(name + ".harness-tmp", b"foreign temporary")
        self.assertEqual(self.guard("copy", name).returncode, 1)
        self.assertEqual(temporary.read_bytes(), b"foreign temporary")

    def test_copy_publishes_then_replaces_owned_bytes(self) -> None:
        """Publish new bytes, then replace only owned bytes.

        Scenario: skill-asset-guard/publish-skill-file/component/positive
        """
        name = "skills/workflow-planning/SKILL.md"
        source = self.source / name
        source.parent.mkdir(parents=True)
        source.write_bytes(b"new")
        self.own(name, b"new")
        self.assertEqual(self.guard("copy", name).returncode, 0)
        self.assertEqual((self.target / name).read_bytes(), b"new")
        source.write_bytes(b"next")
        self.own(name, b"next")
        self.assertEqual(self.guard("copy", name).returncode, 0)
        self.assertEqual((self.target / name).read_bytes(), b"next")


class PackageResourceTests(unittest.TestCase):
    """Template keys come from the skill packages themselves."""

    def setUp(self) -> None:
        """Prepare two skills, each owning one README template."""
        self.temporary = tempfile.TemporaryDirectory(prefix="framework-resources-")
        self.addCleanup(self.temporary.cleanup)
        self.framework = Path(self.temporary.name)
        self.paths: dict[str, Path] = {}
        for key, owner in (
            ("designs/diagrams/README.md", "workflow-diagrams"),
            ("designs/documents/knowledge/readme.md", "workflow-knowledge"),
        ):
            path = self.framework / "skills" / owner / "assets/templates" / key
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("Native template " + key)
            self.paths[key] = path

    def test_distinct_readmes_resolve_without_template_mirror(self) -> None:
        """Resolve each README from its own package, with no flat mirror."""
        resources, diagrams = package_resources(self.framework)
        self.assertEqual(resources, self.paths)
        self.assertEqual(diagrams, self.paths["designs/diagrams/README.md"].parent)
        self.assertFalse((self.framework / "templates").exists())

    def test_diagram_pairs_are_not_templates(self) -> None:
        """Leave diagram source/export pairs to the diagram gate."""
        folder = self.paths["designs/diagrams/README.md"].parent
        (folder / "context.drawio").write_text("<mxfile/>")
        (folder / "context.drawio.svg").write_text("<svg/>")
        resources, _ = package_resources(self.framework)
        self.assertEqual(resources, self.paths)

    def test_same_key_in_two_skills_fails(self) -> None:
        """Reject a template that two skills claim."""
        twin = self.framework / "skills/workflow-data/assets/templates"
        twin = twin / "designs/documents/knowledge/readme.md"
        twin.parent.mkdir(parents=True)
        twin.write_text("duplicate")
        with self.assertRaisesRegex(ValueError, "two skills"):
            package_resources(self.framework)

    def test_symlink_and_misplaced_diagram_library_fail(self) -> None:
        """Reject a redirected template and a diagram library outside its skill."""
        readme = self.paths["designs/documents/knowledge/readme.md"]
        link = readme.with_name("link.md")
        link.symlink_to(readme)
        with self.assertRaisesRegex(ValueError, "symlink"):
            package_resources(self.framework)
        link.unlink()
        self.paths["designs/diagrams/README.md"].unlink()
        with self.assertRaisesRegex(ValueError, "workflow-diagrams"):
            package_resources(self.framework)


if __name__ == "__main__":
    unittest.main()
