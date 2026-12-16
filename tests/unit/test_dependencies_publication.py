# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""Exclusive publication, its journal, resumption and discarding."""

from __future__ import annotations

import unittest
from pathlib import Path

from tests.fakes.dependencies_filesystem import DependencyFileSystem
from tests.fakes.dependencies_json import dumps, field, loads
from tools.dependencies import publication
from tools.dependencies.inventory import snapshot
from tools.dependencies.model import (
    PUBLICATION_NAME,
    STAGE_NAME,
    DependencyError,
    Document,
)

SOURCE = Path("/source")
DESTINATION = Path("/config/runtime")
CANDIDATE = Path("/config/.agent-harness-stage-one")
NEW_CANDIDATE = Path("/config/.agent-harness-stage-1")
MARKER = DESTINATION / PUBLICATION_NAME
STAGE = CANDIDATE / STAGE_NAME
WRITES = {
    "write_text",
    "create_exclusive",
    "link",
    "symlink",
    "unlink",
    "mkdir",
    "chmod",
    "copytree",
    "rmtree",
    "make_temp_dir",
}


def same(test: unittest.TestCase, actual: object, expected: object) -> None:
    """Compare two values."""
    test.assertEqual(actual, expected)


def encoded(value: object) -> bytes:
    """Return JSON bytes as json.dumps writes them."""
    return dumps(value).encode()


class Fixture(unittest.TestCase):
    """A destination with a pending journal and its candidate."""

    def setUp(self) -> None:
        """Create the configuration directory."""
        self.fs = DependencyFileSystem()
        self.fs.add_dir(Path("/config"))

    def drop(self, path: Path) -> None:
        """Remove a fixture entry and its descendants without recording a call."""
        for name in [
            name for name in self.fs.nodes if name == path or path in name.parents
        ]:
            del self.fs.nodes[name]

    def writes(self) -> list[tuple[object, ...]]:
        """Return the recorded writing calls in order."""
        return [call for call in self.fs.calls if call[0] in WRITES]

    def pending(self, expected: Document | None = None) -> Document:
        """Write a candidate holding the expected file and its journal."""
        self.expected: Document = expected or {"file": {"sha256": self.known()}}
        self.record: Document = {
            "version": 1,
            "destination": str(DESTINATION),
            "token": CANDIDATE.name,
            "expected": self.expected,
        }
        self.fs.add_file(CANDIDATE / "file", b"known")
        self.fs.add_file(STAGE, encoded(self.record))
        inode = self.fs.nodes[CANDIDATE].inode
        self.journal: Document = dict(
            self.record, candidate=str(CANDIDATE), candidate_id=[1, inode]
        )
        self.fs.add_file(MARKER, encoded(self.journal))
        self.fs.calls.clear()
        return self.journal

    def known(self) -> str:
        """Return the digest of the bytes b"known"."""
        self.fs.add_file(Path("/digest"), b"known")
        value = snapshot(self.fs, Path("/"))["digest"]["sha256"]
        self.drop(Path("/digest"))
        return str(value)

    def check(self) -> Document | None:
        """Validate the destination's publication."""
        return publication.publication(self.fs, DESTINATION)


class PublicationValidationTest(Fixture):
    """publication() validates a journal and its candidate."""

    def test_missing_or_symlink_marker(self) -> None:
        """No marker means no publication; a linked marker is refused."""
        self.fs.add_dir(DESTINATION)
        self.assertIsNone(self.check())
        self.fs.add_link(MARKER, "/elsewhere")
        with self.assertRaisesRegex(
            DependencyError,
            "^publication marker is a symlink; preserving the installation$",
        ):
            self.check()
        self.fs.add_file(Path("/elsewhere"), b"{}")
        with self.assertRaisesRegex(DependencyError, "marker is a symlink"):
            self.check()

    def test_valid_partial_and_complete_candidate_cleanup_states(self) -> None:
        """Partial, complete-with-candidate and complete-without-candidate pass."""
        journal = self.pending()
        same(self, self.check(), journal)
        self.fs.add_file(DESTINATION / "file", b"known")
        same(self, self.check(), journal)
        self.drop(STAGE)
        self.drop(CANDIDATE / "file")
        same(self, self.check(), journal)
        self.drop(CANDIDATE)
        same(self, self.check(), journal)
        same(self, self.writes(), [])

    def test_version_true_equals_one_as_json_comparison_does(self) -> None:
        """JSON true compares equal to version 1, as before the refactor."""
        self.pending()
        self.fs.add_file(MARKER, encoded(dict(self.journal, version=True)))
        self.assertIsNotNone(self.check())

    def test_invalid_journal_fields(self) -> None:
        """Every provenance field must match the destination.

        Scenario: dependency-provisioning/resume-publication/unit/negative
        """
        self.pending()
        invalid = "^publication provenance is invalid; preserving the installation$"
        cases: tuple[dict[str, object], ...] = (
            {"version": 2},
            {"version": 0},
            {"destination": "/other"},
            {"destination": "/a"},
            {"candidate": "/elsewhere/.agent-harness-stage-one"},
            {"candidate": "/a/.agent-harness-stage-one"},
            {"candidate": "/config/unowned"},
            {"expected": []},
        )
        for changes in cases:
            with self.subTest(changes=changes):
                self.fs.add_file(MARKER, encoded(dict(self.journal, **changes)))
                with self.assertRaisesRegex(DependencyError, invalid):
                    self.check()
        self.fs.add_file(MARKER, encoded(dict(self.journal, candidate="relative")))
        with self.assertRaisesRegex(DependencyError, "canonical"):
            self.check()
        same(self, self.writes(), [])

    def test_destination_changes_and_candidate_identity_are_rejected(self) -> None:
        """Foreign or changed destination content and a replaced candidate fail.

        Scenario: dependency-provisioning/resume-publication/unit/negative
        """
        self.pending()
        unknown = "^interrupted publication contains unknown or changed content$"
        foreign = self.fs.add_file(DESTINATION / "foreign", b"private")
        with self.assertRaisesRegex(DependencyError, unknown):
            self.check()
        self.drop(foreign)
        self.fs.add_file(DESTINATION / "file", b"changed")
        with self.assertRaisesRegex(DependencyError, unknown):
            self.check()
        self.drop(DESTINATION / "file")
        inode = self.fs.nodes[CANDIDATE].inode
        for identity in ([2, inode], [0, inode], [1, inode + 1], [1, inode - 1]):
            self.fs.add_file(MARKER, encoded(dict(self.journal, candidate_id=identity)))
            with (
                self.subTest(identity=identity),
                self.assertRaisesRegex(
                    DependencyError, "^publication candidate identity changed$"
                ),
            ):
                self.check()
        same(self, self.writes(), [])

    def test_candidate_marker_and_inventory_validation(self) -> None:
        """The candidate's marker and files must still be the recorded ones."""
        self.pending()
        provenance = "^publication candidate has no ownership provenance$"
        changed = "^publication candidate changed; preserving it$"
        original = self.fs.data(STAGE)
        self.drop(STAGE)
        with self.assertRaisesRegex(DependencyError, provenance):
            self.check()
        self.fs.add_link(STAGE, "../elsewhere")
        with self.assertRaisesRegex(DependencyError, provenance):
            self.check()
        self.fs.add_file(Path("/config/elsewhere"), original)
        with self.assertRaisesRegex(DependencyError, provenance):
            self.check()
        self.drop(STAGE)
        for key, value in (
            ("version", 2),
            ("destination", "/other"),
            ("token", "different"),
            ("expected", {}),
        ):
            self.fs.add_file(STAGE, encoded(dict(self.record, **{key: value})))
            with (
                self.subTest(key=key),
                self.assertRaisesRegex(
                    DependencyError, "^publication candidate ownership differs$"
                ),
            ):
                self.check()
        self.fs.add_file(STAGE, original)
        self.fs.add_file(CANDIDATE / "foreign", b"unknown")
        with self.assertRaisesRegex(DependencyError, changed):
            self.check()
        self.drop(CANDIDATE / "foreign")
        self.drop(CANDIDATE / "file")
        with self.assertRaisesRegex(DependencyError, changed):
            self.check()
        self.drop(CANDIDATE)
        with self.assertRaisesRegex(
            DependencyError,
            "^interrupted publication is incomplete and its candidate is missing$",
        ):
            self.check()

    def test_complete_destination_needs_no_candidate_marker(self) -> None:
        """A complete destination accepts a candidate without its marker."""
        self.pending()
        self.fs.add_file(DESTINATION / "file", b"known")
        self.drop(STAGE)
        self.assertIsNotNone(self.check())
        self.fs.add_file(CANDIDATE / "file", b"changed")
        with self.assertRaisesRegex(DependencyError, "candidate changed"):
            self.check()


class PublicationExecutionTest(Fixture):
    """Resumption, publication and discarding."""

    def test_resume_no_pending_and_all_entry_types(self) -> None:
        """Folders, files and links are created parents first; present ones kept.

        Scenario: dependency-provisioning/resume-publication/unit/positive
        """
        self.fs.add_dir(DESTINATION)
        publication.resume_publication(self.fs, DESTINATION)
        same(self, self.writes(), [])
        self.fs.add_file(CANDIDATE / "folder/file", b"known")
        self.fs.add_link(CANDIDATE / "link", "folder/file")
        self.pending(
            {
                "dangling": {"link": "missing"},
                "folder": {"directory": True},
                "folder/file": {"sha256": self.known()},
                "link": {"link": "folder/file"},
                "present": {"sha256": self.known()},
            }
        )
        self.drop(CANDIDATE / "file")
        self.fs.add_file(CANDIDATE / "present", b"known")
        self.fs.add_file(DESTINATION / "present", b"known")
        self.fs.add_link(DESTINATION / "dangling", "missing")
        self.fs.add_link(CANDIDATE / "dangling", "missing")
        self.fs.calls.clear()
        publication.resume_publication(self.fs, DESTINATION)
        same(
            self,
            self.writes(),
            [
                ("mkdir", DESTINATION / "folder", 0o777, False, False),
                ("symlink", DESTINATION / "link", "folder/file"),
                ("link", CANDIDATE / "folder/file", DESTINATION / "folder/file"),
                ("rmtree", CANDIDATE),
                ("unlink", MARKER),
            ],
        )
        self.assertEqual(self.fs.data(DESTINATION / "folder/file"), b"known")

    def test_resume_after_candidate_cleanup_only_removes_the_journal(self) -> None:
        """A complete destination without candidate loses only its journal."""
        self.pending()
        self.fs.add_file(DESTINATION / "file", b"known")
        self.drop(CANDIDATE)
        self.fs.calls.clear()
        publication.resume_publication(self.fs, DESTINATION)
        same(self, self.writes(), [("unlink", MARKER)])

    def test_resume_revalidates_after_publishing(self) -> None:
        """Content changed during resumption is detected before cleanup."""
        self.pending()

        def change() -> None:
            self.fs.add_file(DESTINATION / "foreign", b"race")

        self.fs.before("link", CANDIDATE / "file", change)
        with self.assertRaisesRegex(DependencyError, "unknown or changed"):
            publication.resume_publication(self.fs, DESTINATION)
        self.assertTrue(self.fs.exists(CANDIDATE))
        self.assertTrue(self.fs.exists(MARKER))

    def source(self) -> None:
        """Create a source tree holding one file."""
        self.fs.add_file(SOURCE / "file", b"known")
        self.fs.calls.clear()

    def publish(self) -> None:
        """Publish the source into the destination."""
        publication.publish_tree(self.fs, SOURCE, DESTINATION)

    def test_publish_records_inventory_and_retains_pending_candidate(self) -> None:
        """Every write in order; the journal and marker texts are exact."""
        self.source()
        texts: dict[str, bytes] = {}
        self.fs.before(
            "unlink", MARKER, lambda: texts.update(marker=self.fs.data(MARKER))
        )
        self.fs.before(
            "copytree",
            SOURCE,
            lambda: texts.update(stage=self.fs.data(NEW_CANDIDATE / STAGE_NAME)),
        )
        self.publish()
        expected = {"file": {"sha256": self.known()}}
        inode = self.fs.nodes[DESTINATION / "file"].inode
        record = {
            "destination": str(DESTINATION),
            "expected": expected,
            "token": NEW_CANDIDATE.name,
            "version": 1,
        }
        same(self, texts["stage"], dumps(record, sort_keys=True).encode())
        candidate_inode = field(loads(texts["marker"]), "candidate_id", 1)
        journal = dict(
            record, candidate=str(NEW_CANDIDATE), candidate_id=[1, candidate_inode]
        )
        same(self, texts["marker"], dumps(journal, sort_keys=True).encode())
        same(
            self,
            self.writes(),
            [
                ("mkdir", Path("/config"), 0o777, True, True),
                ("make_temp_dir", Path("/config"), ".agent-harness-stage-"),
                ("write_text", NEW_CANDIDATE / STAGE_NAME),
                ("chmod", NEW_CANDIDATE / STAGE_NAME, 0o600),
                ("copytree", SOURCE, NEW_CANDIDATE, True, True),
                ("mkdir", DESTINATION, 0o700, False, False),
                ("create_exclusive", MARKER, 0o666, False),
                ("chmod", MARKER, 0o600),
                ("link", NEW_CANDIDATE / "file", DESTINATION / "file"),
                ("rmtree", NEW_CANDIDATE),
                ("unlink", MARKER),
            ],
        )
        self.assertEqual(self.fs.nodes[DESTINATION / "file"].inode, inode)
        self.assertFalse(self.fs.exists(NEW_CANDIDATE))

    def test_interrupted_publication_keeps_candidate_and_journal(self) -> None:
        """A failure after the journal is written leaves both for recovery."""
        self.source()
        self.fs.before("link", NEW_CANDIDATE / "file", OSError("interrupted"))
        with self.assertRaisesRegex(OSError, "interrupted"):
            self.publish()
        self.assertTrue(self.fs.exists(NEW_CANDIDATE / "file"))
        self.assertTrue(self.fs.exists(MARKER))

    def test_failed_journal_creation_removes_the_clean_candidate(self) -> None:
        """A reserved destination without journal discards the candidate."""
        self.source()
        self.fs.before("create_exclusive", MARKER, OSError("full"))
        with self.assertRaisesRegex(OSError, "full"):
            self.publish()
        self.assertFalse(self.fs.exists(NEW_CANDIDATE))
        same(
            self,
            [
                name
                for name in self.fs.names()
                if name.startswith(str(DESTINATION) + "/")
            ],
            [],
        )

    def test_reserved_filename_and_copy_inventory_drift_are_rejected(self) -> None:
        """A reserved name in the source, or a copy missing a file, fails."""
        for name in (STAGE_NAME, PUBLICATION_NAME):
            self.source()
            reserved = self.fs.add_file(SOURCE / name, b"reserved")
            with (
                self.subTest(name=name),
                self.assertRaisesRegex(
                    DependencyError, "^source uses a reserved publication filename$"
                ),
            ):
                self.publish()
            self.drop(reserved)
            same(self, self.writes(), [])
        self.fs.add_file(SOURCE / "second", b"known")
        self.fs.before("copytree", SOURCE, lambda: self.drop(SOURCE / "second"))
        with self.assertRaisesRegex(
            DependencyError,
            "^destination-local candidate differs from its source inventory$",
        ):
            self.publish()
        self.assertFalse(self.fs.exists(NEW_CANDIDATE))
        self.assertFalse(self.fs.exists(DESTINATION))

    def test_intervening_destination_never_replaced_and_clean_candidate_removed(
        self,
    ) -> None:
        """An empty directory appearing at the destination is never adopted."""
        self.source()
        self.fs.before("mkdir", DESTINATION, lambda: self.fs.add_dir(DESTINATION))
        with self.assertRaises(FileExistsError):
            self.publish()
        self.assertFalse(self.fs.exists(NEW_CANDIDATE))
        same(self, self.fs.nodes[DESTINATION].kind, "dir")
        same(
            self,
            [n for n in self.fs.names() if n.startswith(str(DESTINATION) + "/")],
            [],
        )

    def test_foreign_journal_at_an_intervening_destination_is_not_ours(self) -> None:
        """A destination raced in with a journal still discards our candidate."""
        self.source()
        self.fs.before("mkdir", DESTINATION, lambda: self.fs.add_file(MARKER, b"{}"))
        with self.assertRaises(FileExistsError):
            self.publish()
        self.assertFalse(self.fs.exists(NEW_CANDIDATE))
        same(self, self.fs.data(MARKER), b"{}")

    def race(self, hook: object) -> None:
        """Make the destination appear and run hook just before its mkdir."""

        def both() -> None:
            self.fs.add_dir(DESTINATION)
            if callable(hook):
                hook()

        self.fs.before("mkdir", DESTINATION, both)

    def test_candidate_cleanup_rejects_changed_marker_and_foreign_files(self) -> None:
        """A changed, missing or linked marker, or a foreign file, is preserved."""
        stage = NEW_CANDIDATE / STAGE_NAME
        changes = (
            lambda: self.fs.add_file(NEW_CANDIDATE / "foreign", b"unknown"),
            lambda: self.fs.add_file(NEW_CANDIDATE / "file", b"changed"),
            lambda: self.fs.add_file(stage, b'{"token": "other"}'),
            lambda: self.drop(stage),
            lambda: self.fs.add_link(stage, "file"),
        )
        for index, change in enumerate(changes):
            with self.subTest(index=index):
                self.setUp()
                self.source()
                self.race(change)
                with self.assertRaisesRegex(
                    DependencyError,
                    "^staging content changed; preserving the inventoried candidate at "
                    + str(NEW_CANDIDATE)
                    + "$",
                ):
                    self.publish()
                self.assertTrue(self.fs.exists(NEW_CANDIDATE))

    def test_failed_publication_with_missing_or_symlink_stage_marker_is_preserved(
        self,
    ) -> None:
        """A copy failure after the marker vanished preserves the candidate."""
        self.source()

        def copy_then_fail() -> None:
            self.drop(NEW_CANDIDATE / STAGE_NAME)
            message = "copy failed"
            raise OSError(message)

        self.fs.before("copytree", SOURCE, copy_then_fail)
        with self.assertRaisesRegex(DependencyError, "staging content changed"):
            self.publish()
        self.assertTrue(self.fs.exists(NEW_CANDIDATE))

    def test_discard_with_and_without_candidate(self) -> None:
        """Discard removes the tree, and the pending candidate when present."""
        self.fs.add_file(DESTINATION / "file", b"known")
        publication.discard_tree(self.fs, DESTINATION)
        same(self, self.writes(), [("rmtree", DESTINATION)])
        self.pending()
        self.fs.add_file(DESTINATION / "file", b"known")
        self.fs.calls.clear()
        publication.discard_tree(self.fs, DESTINATION)
        same(self, self.writes(), [("rmtree", DESTINATION), ("rmtree", CANDIDATE)])
        self.pending()
        self.fs.add_file(DESTINATION / "file", b"known")
        self.drop(CANDIDATE)
        self.fs.calls.clear()
        publication.discard_tree(self.fs, DESTINATION)
        same(self, self.writes(), [("rmtree", DESTINATION)])

    def test_load_reads_locale_default_text(self) -> None:
        """Documents are read with the locale default encoding and newlines."""
        self.fs.add_file(Path("/doc.json"), b'{"a": 1}')
        same(self, publication.load(self.fs, Path("/doc.json")), {"a": 1})
        same(self, self.fs.encodings, [(None, None)])


if __name__ == "__main__":
    unittest.main()
