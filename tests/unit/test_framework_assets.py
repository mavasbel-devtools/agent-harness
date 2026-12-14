"""In-process installer adapter tests; filesystem boundaries are faked.

Assigned production scope: tools/manage_framework_assets.py, independently for
unit and distribution E2E measurement. These tests do not assert a coverage or
mutation percentage; main owns those reports and the full mutant inventory.
"""

import contextlib
import hashlib
import io
import os
import runpy
import stat
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import call, patch

from tools import manage_framework_assets as assets

ROOT = Path(__file__).resolve().parents[2]
SHA = "a" * 64
NAME = "skills/workflow-planning/SKILL.md"
SOURCE = Path("/source")
TARGET = Path("/target")
WalkRows = list[tuple[str, list[str], list[str]]]


def entries(*rows: tuple[str, str]) -> assets.Entries:
    """Build a typed ownership inventory from (name, digest) rows."""
    result: assets.Entries = {}
    for name, checksum in rows:
        result.setdefault(name, set()).add(checksum)
    return result


def no_admitted() -> assets.Admitted:
    """Return an empty typed admitted-directory map."""
    return {}


def no_paths() -> list[Path]:
    """Return an empty typed path listing."""
    return []


def walk_rows(*rows: tuple[str, list[str], list[str]]) -> WalkRows:
    """Return typed os.walk rows for the fake traversal."""
    return list(rows)


class FailingStream(io.BytesIO):
    """A real stream whose write fails like a full disk."""

    def write(self, _data: object) -> int:
        """Fail every write."""
        message = "disk full"
        raise OSError(message)


class InventoryTests(unittest.TestCase):
    """Exercise inventory ownership and malformed-row handling."""

    def test_valid_rows_retain_multiple_digests_without_duplicates(self) -> None:
        """Retain every recorded digest without duplicate ownership rows."""
        text = f"{SHA}  {NAME}\n{SHA}  {NAME}\n{'b' * 64}  {NAME}\n"
        self.assertEqual(
            assets.parse_inventory(text), entries((NAME, SHA), (NAME, "b" * 64))
        )

    def test_invalid_rows_cannot_grant_ownership(self) -> None:
        """Reject malformed digests and escaping paths."""
        for row in (
            "",
            "no separator",
            f"bad  {NAME}",
            f"{'G' * 64}  {NAME}",
            f"{SHA}  ",
            f"{SHA}  /outside",
            f"{SHA}  ../outside",
        ):
            with self.subTest(row=row):
                self.assertEqual(assets.parse_inventory(row), entries())

    def test_marker_absence_does_not_open_any_file(self) -> None:
        """Treat a missing marker as an empty ownership record."""
        with (
            patch.object(assets, "kind", return_value=None),
            patch.object(Path, "read_text") as read,
        ):
            self.assertEqual(assets.inventory(TARGET), entries())
            read.assert_not_called()

    def test_marker_regular_file_is_read(self) -> None:
        """Read ownership only from a regular marker."""
        with (
            patch.object(assets, "kind", return_value=stat.S_IFREG),
            patch.object(Path, "read_text", return_value=f"{SHA}  {NAME}\n"),
        ):
            self.assertEqual(assets.inventory(TARGET), entries((NAME, SHA)))


class FilesystemPrimitiveTests(unittest.TestCase):
    """Exercise filesystem boundaries without real I/O."""

    def test_walk_error_reraises_the_original_os_error(self) -> None:
        """Preserve the original traversal error."""
        error = PermissionError("unreadable tree")
        with self.assertRaises(PermissionError) as caught:
            assets.walk_error(error)
        self.assertIs(caught.exception, error)

    def test_kind_present_absent_and_permission_failure(self) -> None:
        """Distinguish absence from a permission error."""
        path = Path("/file")
        with patch.object(
            Path, "lstat", return_value=SimpleNamespace(st_mode=stat.S_IFREG)
        ):
            self.assertEqual(assets.kind(path), stat.S_IFREG)
        with patch.object(Path, "lstat", side_effect=FileNotFoundError):
            self.assertIsNone(assets.kind(path))
        with (
            patch.object(Path, "lstat", side_effect=PermissionError),
            self.assertRaises(PermissionError),
        ):
            assets.kind(path)

    def test_regular_rejects_absent_directory_symlink_and_special(self) -> None:
        """Require regular files for digest evidence."""
        for mode in (None, stat.S_IFDIR, stat.S_IFLNK, stat.S_IFIFO):
            with (
                self.subTest(mode=mode),
                patch.object(assets, "kind", return_value=mode),
                self.assertRaisesRegex(ValueError, "owned regular"),
            ):
                assets.regular(Path("/file"))

    def test_digest_hashes_only_regular_bytes(self) -> None:
        """Hash the exact file bytes."""
        with (
            patch.object(assets, "kind", return_value=stat.S_IFREG),
            patch.object(Path, "open", return_value=io.BytesIO(b"data")),
        ):
            self.assertEqual(
                assets.digest(Path("/file")), hashlib.sha256(b"data").hexdigest()
            )

    def test_identity_reads_device_and_inode(self) -> None:
        """Retain both device and inode identity."""
        with patch.object(
            Path, "stat", return_value=SimpleNamespace(st_dev=7, st_ino=9)
        ):
            self.assertEqual(assets.identity(Path("/directory")), (7, 9))

    def test_parent_checks_stop_at_target_and_reject_symlink(self) -> None:
        """Stop at the target and reject redirecting ancestors."""
        modes = {TARGET / "skills": stat.S_IFLNK}
        with (
            patch.object(assets, "kind", side_effect=modes.get),
            self.assertRaisesRegex(ValueError, "unsafe destination parent"),
        ):
            assets.parents(TARGET / NAME, TARGET)
        with patch.object(assets, "kind", return_value=stat.S_IFDIR) as probe:
            assets.parents(TARGET / NAME, TARGET)
            self.assertNotIn(call(TARGET), probe.call_args_list)

    def test_parent_walk_rejects_outside_or_traversal_before_filesystem_access(
        self,
    ) -> None:
        """Reject escaping names before touching the filesystem."""
        with patch.object(assets, "kind") as kind:
            for path in (Path("/outside/file"), TARGET, TARGET / "../outside"):
                with (
                    self.subTest(path=path),
                    self.assertRaisesRegex(ValueError, "outside target"),
                ):
                    assets.parents(path, TARGET)
            kind.assert_not_called()


class PreflightTests(unittest.TestCase):
    """Exercise ownership admission and retirement checks."""

    def setUp(self) -> None:
        """Prepare isolated fake filesystem boundaries."""
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.nodes: dict[Path, int] = {}
        self.stack.enter_context(
            patch.object(assets, "kind", side_effect=self.nodes.get)
        )
        self.stack.enter_context(patch.object(assets, "identity", return_value=(1, 2)))
        self.digest = self.stack.enter_context(
            patch.object(assets, "digest", return_value=SHA)
        )
        self.walk = self.stack.enter_context(
            patch.object(os, "walk", return_value=walk_rows())
        )
        self.is_file = self.stack.enter_context(
            patch.object(Path, "is_file", return_value=False)
        )
        self.stack.enter_context(patch.object(Path, "exists", return_value=False))

    def package(self) -> Path:
        """Register a fake reserved package root."""
        path = TARGET / "skills/workflow-planning"
        self.nodes[TARGET / "skills"] = stat.S_IFDIR
        self.nodes[path] = stat.S_IFDIR
        return path

    def test_empty_install_requires_no_ownership(self) -> None:
        """Admit a completely absent installation."""
        self.assertEqual(assets.preflight(SOURCE, TARGET, entries()), no_admitted())

    def test_unsafe_skills_parent_fails(self) -> None:
        """Reject a redirecting skills parent."""
        self.nodes[TARGET / "skills"] = stat.S_IFLNK
        with self.assertRaisesRegex(ValueError, "unsafe skill parent"):
            assets.preflight(SOURCE, TARGET, entries())

    def test_existing_unowned_package_fails(self) -> None:
        """Reject a reserved root with no ownership evidence."""
        self.package()
        with self.assertRaisesRegex(ValueError, "not owned"):
            assets.preflight(SOURCE, TARGET, entries())

    def test_former_runtime_roots_are_not_reserved(self) -> None:
        """Leave top-level folders outside the skill packages unguarded."""
        for root in ("workflow", "validation"):
            self.nodes[TARGET / root] = stat.S_IFDIR
        self.assertEqual(assets.preflight(SOURCE, TARGET, entries()), no_admitted())

    def test_owned_file_and_directory_are_admitted(self) -> None:
        """Admit matching owned files and their recorded directories."""
        package = self.package()
        self.nodes[package / "assets"] = stat.S_IFDIR
        self.nodes[package / "SKILL.md"] = stat.S_IFREG
        self.walk.return_value = walk_rows((str(package), ["assets"], ["SKILL.md"]))
        owned = entries((NAME, SHA), ("skills/workflow-planning/assets/form.md", SHA))
        admitted = assets.preflight(SOURCE, TARGET, owned)
        self.assertEqual(admitted[package / "assets"], (1, 2))
        self.assertEqual(admitted[package], (1, 2))
        self.walk.assert_called_once_with(
            package, followlinks=False, onerror=assets.walk_error
        )

    def test_unknown_empty_directory_fails(self) -> None:
        """Reject an unrecorded empty directory."""
        package = self.package()
        self.nodes[package / "unknown"] = stat.S_IFDIR
        self.walk.return_value = walk_rows((str(package), ["unknown"], []))
        with self.assertRaisesRegex(ValueError, "unknown reserved framework directory"):
            assets.preflight(SOURCE, TARGET, entries((NAME, SHA)))

    def test_changed_unknown_and_special_package_files_fail(self) -> None:
        """Reject edited, unknown and special package files."""
        package = self.package()
        self.walk.return_value = walk_rows((str(package), [], ["SKILL.md"]))
        path = package / "SKILL.md"
        for mode, owned, checksum in (
            (stat.S_IFREG, entries((NAME, SHA)), "b" * 64),
            (stat.S_IFREG, entries((NAME + ".other", SHA)), SHA),
            (stat.S_IFLNK, entries((NAME, SHA)), SHA),
        ):
            with self.subTest(mode=mode, owned=owned), self.assertRaises(ValueError):
                self.nodes[path] = mode
                self.digest.return_value = checksum
                assets.preflight(SOURCE, TARGET, owned)

    def test_retired_file_accepts_known_digest_and_rejects_edit(self) -> None:
        """Protect edited retired templates."""
        name = "templates/plans/plan.md"
        self.nodes[TARGET / name] = stat.S_IFREG
        self.assertEqual(
            assets.preflight(SOURCE, TARGET, entries((name, SHA))), no_admitted()
        )
        self.digest.return_value = "b" * 64
        with self.assertRaisesRegex(ValueError, "changed retired template"):
            assets.preflight(SOURCE, TARGET, entries((name, SHA)))

    def test_source_still_containing_template_is_not_retirement(self) -> None:
        """Keep active templates outside the retirement check."""
        self.is_file.return_value = True
        assets.preflight(SOURCE, TARGET, entries(("templates/plan.md", SHA)))
        self.digest.assert_not_called()

    def test_retired_root_and_unknown_descendants_fail(self) -> None:
        """Reject redirecting roots and foreign retired descendants."""
        retired = TARGET / "templates"
        self.nodes[retired] = stat.S_IFLNK
        with self.assertRaisesRegex(ValueError, "unsafe retired template root"):
            assets.preflight(SOURCE, TARGET, entries())
        self.nodes[retired] = stat.S_IFDIR
        for mode in (stat.S_IFDIR, stat.S_IFREG, stat.S_IFLNK):
            with self.subTest(mode=mode):
                self.nodes[retired / "foreign"] = mode
                self.walk.return_value = walk_rows((str(retired), [], ["foreign"]))
                with self.assertRaises(ValueError):
                    assets.preflight(SOURCE, TARGET, entries())

    def test_owned_retired_directory_and_file_are_accepted(self) -> None:
        """Accept only recorded retired files and directories."""
        retired = TARGET / "templates"
        self.nodes[retired] = stat.S_IFDIR
        self.nodes[retired / "plans"] = stat.S_IFDIR
        self.nodes[retired / "plans/plan.md"] = stat.S_IFREG
        self.walk.return_value = walk_rows(
            (str(retired), ["plans"], []),
            (str(retired / "plans"), [], ["plan.md"]),
        )
        owned = entries(("templates/plans/plan.md", SHA))
        self.assertEqual(assets.preflight(SOURCE, TARGET, owned), no_admitted())
        self.walk.assert_called_once_with(
            retired, followlinks=False, onerror=assets.walk_error
        )


class PublicationTests(unittest.TestCase):
    """Exercise reservation, publication and interruption handling."""

    def test_copy_rejects_nonrelative_or_traversing_filename_without_io(self) -> None:
        """Reject unsafe names before any write."""
        with (
            patch.object(assets, "parents") as parents,
            patch.object(Path, "mkdir") as mkdir,
        ):
            for name in (
                "",
                ".",
                "/outside",
                "../outside",
                "skills/workflow-planning/../outside",
                "a//b",
            ):
                with (
                    self.subTest(name=name),
                    self.assertRaisesRegex(ValueError, "unsafe relative"),
                ):
                    assets.publish(SOURCE, TARGET, name, entries())
            parents.assert_not_called()
            mkdir.assert_not_called()

    def test_reservation_creates_missing_directories_in_parent_order(self) -> None:
        """Reserve parents before their descendants."""
        source = SOURCE / "skills/workflow-planning"
        # An empty source inventory has no mutation.
        with (
            patch.object(Path, "is_dir", return_value=False),
            patch.object(Path, "mkdir") as mkdir,
        ):
            assets.reserve(SOURCE, TARGET, no_admitted())
            mkdir.assert_not_called()

        def source_directory(path: Path) -> bool:
            return path in (source, source / "assets")

        listing: list[Path] = [source / "assets", source / "SKILL.md"]
        with (
            patch.object(Path, "is_dir", autospec=True, side_effect=source_directory),
            patch.object(Path, "rglob", return_value=listing),
            patch.object(Path, "mkdir", autospec=True) as mkdir,
        ):
            assets.reserve(SOURCE, TARGET, no_admitted())
            expected = [
                call(TARGET / "skills"),
                call(TARGET / "skills/workflow-planning"),
                call(TARGET / "skills/workflow-planning/assets"),
            ]
            self.assertEqual(mkdir.call_args_list, expected)

    def test_reservation_rejects_changed_admitted_identity(self) -> None:
        """Reject directory identity changes after admission."""
        package = SOURCE / "skills/workflow-planning"
        with (
            patch.object(Path, "is_dir", autospec=True, side_effect=package.__eq__),
            patch.object(Path, "rglob", return_value=no_paths()),
            patch.object(assets, "kind", return_value=stat.S_IFDIR),
            patch.object(assets, "identity", return_value=(3, 4)),
            self.assertRaisesRegex(ValueError, "changed before publication"),
        ):
            assets.reserve(SOURCE, TARGET, {TARGET / "skills": (1, 2)})

    def test_reservation_reuses_unchanged_admitted_directories(self) -> None:
        """Reuse unchanged admitted directories without mkdir."""
        package = SOURCE / "skills/workflow-planning"
        admitted: assets.Admitted = {
            TARGET / "skills": (1, 2),
            TARGET / "skills/workflow-planning": (1, 2),
        }
        with (
            patch.object(Path, "is_dir", autospec=True, side_effect=package.__eq__),
            patch.object(Path, "rglob", return_value=no_paths()),
            patch.object(assets, "kind", return_value=stat.S_IFDIR),
            patch.object(assets, "identity", return_value=(1, 2)),
            patch.object(Path, "mkdir") as mkdir,
        ):
            assets.reserve(SOURCE, TARGET, admitted)
            mkdir.assert_not_called()

    def test_reservation_directory_race_propagates_without_adoption(self) -> None:
        """Do not adopt an intervening directory."""
        package = SOURCE / "skills/workflow-planning"
        with (
            patch.object(Path, "is_dir", autospec=True, side_effect=package.__eq__),
            patch.object(Path, "rglob", return_value=no_paths()),
            patch.object(Path, "mkdir", side_effect=FileExistsError),
            self.assertRaises(FileExistsError),
        ):
            assets.reserve(SOURCE, TARGET, no_admitted())

    def test_publish_rejects_changed_file_before_creating_temporary(self) -> None:
        """Check owned bytes before creating a temporary file."""
        with (
            patch.object(assets, "parents"),
            patch.object(Path, "mkdir"),
            patch.object(assets, "kind", return_value=stat.S_IFREG),
            patch.object(assets, "digest", return_value="b" * 64),
            patch.object(os, "open") as open_file,
        ):
            with self.assertRaisesRegex(ValueError, "before publication"):
                assets.publish(SOURCE, TARGET, NAME, entries((NAME, SHA)))
            open_file.assert_not_called()

    def test_publish_new_file_uses_exclusive_link_and_cleans_temporary(self) -> None:
        """Publish new files without replacing an intervening path."""
        stream = io.BytesIO()
        with (
            patch.object(assets, "parents"),
            patch.object(Path, "mkdir"),
            patch.object(assets, "kind", return_value=None),
            patch.object(Path, "read_bytes", return_value=b"new"),
            patch.object(os, "open", return_value=12) as open_file,
            patch.object(os, "fdopen", return_value=stream),
            patch.object(os, "link") as link,
            patch.object(Path, "unlink") as unlink,
            patch.object(Path, "exists", return_value=False),
        ):
            assets.publish(SOURCE, TARGET, NAME, entries((NAME, SHA)))
            open_file.assert_called_once_with(
                Path(str(TARGET / NAME) + ".harness-tmp"),
                os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                0o644,
            )
            link.assert_called_once()
            unlink.assert_called_once()

    def test_publish_link_race_propagates_and_cleans_owned_temporary(self) -> None:
        """Clean only the owned temporary after an exclusive-link race."""
        with (
            patch.object(assets, "parents"),
            patch.object(Path, "mkdir"),
            patch.object(assets, "kind", return_value=None),
            patch.object(Path, "read_bytes", return_value=b"new"),
            patch.object(os, "open", return_value=12),
            patch.object(os, "fdopen", return_value=io.BytesIO()),
            patch.object(os, "link", side_effect=FileExistsError),
            patch.object(Path, "unlink") as unlink,
            patch.object(Path, "exists", return_value=True),
        ):
            with self.assertRaises(FileExistsError):
                assets.publish(SOURCE, TARGET, NAME, entries())
            unlink.assert_called_once()

    def test_publish_existing_file_rechecks_then_replaces_owned_bytes(self) -> None:
        """Recheck ownership before replacing an existing file."""
        with (
            patch.object(assets, "parents"),
            patch.object(Path, "mkdir"),
            patch.object(assets, "kind", return_value=stat.S_IFREG),
            patch.object(assets, "digest", return_value=SHA) as digest,
            patch.object(Path, "read_bytes", return_value=b"new"),
            patch.object(os, "open", return_value=12),
            patch.object(os, "fdopen", return_value=io.BytesIO()),
            patch.object(Path, "replace", autospec=True) as replace,
            patch.object(Path, "exists", return_value=False),
        ):
            assets.publish(SOURCE, TARGET, NAME, entries((NAME, SHA)))
            self.assertEqual(digest.call_count, 2)
            replace.assert_called_once_with(
                Path(str(TARGET / NAME) + ".harness-tmp"), TARGET / NAME
            )

    def test_publish_detects_edit_between_ownership_checks(self) -> None:
        """Preserve edits made during publication."""
        checks: list[str] = [SHA, "b" * 64]
        with (
            patch.object(assets, "parents"),
            patch.object(Path, "mkdir"),
            patch.object(assets, "kind", return_value=stat.S_IFREG),
            patch.object(assets, "digest", side_effect=checks),
            patch.object(Path, "read_bytes", return_value=b"new"),
            patch.object(os, "open", return_value=12),
            patch.object(os, "fdopen", return_value=io.BytesIO()),
            patch.object(Path, "replace", autospec=True) as replace,
            patch.object(Path, "exists", return_value=True),
            patch.object(Path, "unlink") as unlink,
        ):
            with self.assertRaisesRegex(ValueError, "during publication"):
                assets.publish(SOURCE, TARGET, NAME, entries((NAME, SHA)))
            replace.assert_not_called()
            unlink.assert_called_once()

    def test_temporary_collision_is_not_deleted(self) -> None:
        """Leave an unexplained temporary collision untouched."""
        with (
            patch.object(assets, "parents"),
            patch.object(Path, "mkdir"),
            patch.object(assets, "kind", return_value=None),
            patch.object(Path, "read_bytes", return_value=b"new"),
            patch.object(os, "open", side_effect=FileExistsError),
            patch.object(Path, "unlink") as unlink,
        ):
            with self.assertRaises(FileExistsError):
                assets.publish(SOURCE, TARGET, NAME, entries())
            unlink.assert_not_called()

    def test_write_failure_cleans_own_temporary_and_does_not_publish(self) -> None:
        """Clean an owned failed write without publishing."""
        stream = FailingStream()
        with (
            patch.object(assets, "parents"),
            patch.object(Path, "mkdir"),
            patch.object(assets, "kind", return_value=None),
            patch.object(Path, "read_bytes", return_value=b"new"),
            patch.object(os, "open", return_value=12),
            patch.object(os, "fdopen", return_value=stream),
            patch.object(os, "link") as link,
            patch.object(Path, "exists", return_value=True),
            patch.object(Path, "unlink") as unlink,
        ):
            with self.assertRaises(OSError):
                assets.publish(SOURCE, TARGET, NAME, entries())
            link.assert_not_called()
            unlink.assert_called_once()


class CliCompositionTests(unittest.TestCase):
    """Exercise CLI composition with fake filesystem boundaries."""

    def test_invalid_arity_is_usage_error(self) -> None:
        """Return usage status for incomplete arguments."""
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(assets.main([]), 2)

    def test_check_reserve_and_copy_dispatch(self) -> None:
        """Dispatch each supported CLI action."""
        for action in ("check", "reserve", "copy"):
            with (
                self.subTest(action=action),
                patch.object(assets, "inventory", return_value=entries()),
                patch.object(
                    assets, "preflight", return_value=no_admitted()
                ) as preflight,
                patch.object(assets, "reserve") as reserve,
                patch.object(assets, "publish") as publish,
            ):
                self.assertEqual(
                    assets.main([str(SOURCE), str(TARGET), action, NAME]), 0
                )
                self.assertEqual(preflight.called, action != "copy")
                self.assertEqual(reserve.called, action == "reserve")
                self.assertEqual(publish.called, action == "copy")

    def test_failures_produce_nonzero_and_no_publication(self) -> None:
        """Report filesystem and ownership failures without publication."""
        for failure in (OSError("denied"), ValueError("changed")):
            with (
                self.subTest(failure=failure),
                patch.object(assets, "inventory", side_effect=failure),
                patch.object(assets, "publish") as publish,
                contextlib.redirect_stderr(io.StringIO()) as output,
            ):
                self.assertEqual(
                    assets.main([str(SOURCE), str(TARGET), "copy", NAME]), 1
                )
                publish.assert_not_called()
                self.assertIn("failed", output.getvalue())

    def test_unknown_action_is_rejected(self) -> None:
        """Reject unsupported CLI actions."""
        with (
            patch.object(assets, "inventory", return_value=entries()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(assets.main([str(SOURCE), str(TARGET), "unknown", ""]), 1)

    def test_main_uses_process_arguments_when_not_supplied(self) -> None:
        """Read process arguments when none are supplied explicitly."""
        with (
            patch.object(
                sys,
                "argv",
                ["manage_framework_assets.py", str(SOURCE), str(TARGET), "check", ""],
            ),
            patch.object(assets, "inventory", return_value=entries()),
            patch.object(assets, "preflight", return_value=no_admitted()) as preflight,
        ):
            self.assertEqual(assets.main(), 0)
            preflight.assert_called_once_with(SOURCE, TARGET, entries())

    def test_actual_main_entrypoint_with_fake_filesystem_and_controlled_argv(
        self,
    ) -> None:
        """Run the actual entrypoint with controlled arguments and fake I/O."""
        with (
            patch.object(
                sys,
                "argv",
                ["manage_framework_assets.py", str(SOURCE), str(TARGET), "check", ""],
            ),
            patch.object(Path, "lstat", side_effect=FileNotFoundError),
            patch.object(Path, "exists", return_value=False),
            self.assertRaises(SystemExit) as result,
        ):
            runpy.run_path(
                str(ROOT / "tools/manage_framework_assets.py"), run_name="__main__"
            )
        self.assertEqual(result.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
