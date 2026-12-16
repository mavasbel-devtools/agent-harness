# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The operation lock, the ownership manifest and matching of the skill."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from typing import cast

from tests.fakes.dependencies_filesystem import DependencyFileSystem
from tests.fakes.dependencies_process import FakeHost, FakeProcessRunner
from tools.dependencies import ownership
from tools.dependencies.inventory import snapshot
from tools.dependencies.model import (
    PUBLICATION_NAME,
    STAGE_NAME,
    DependencyError,
    Document,
    Snapshot,
)

CONFIG = Path("/config")
LOCK = CONFIG / ".agent-harness-dependencies.lock"
ROOT = CONFIG / ".agent-harness-dependencies"
MANIFEST = ROOT / "manifest.json"
SKILL = Path("/skill")
CANDIDATE = CONFIG / ".agent-harness-stage-one"


def same(test: unittest.TestCase, actual: object, expected: object) -> None:
    """Compare two values."""
    test.assertEqual(actual, expected)


def dumps(value: object) -> bytes:
    """Return JSON bytes."""
    return json.dumps(value).encode()


class Fixture(unittest.TestCase):
    """A provisioned root and its created skill."""

    def setUp(self) -> None:
        """Create the root, its manifest and the skill."""
        self.fs = DependencyFileSystem()
        self.runner = FakeProcessRunner()
        self.host = FakeHost()
        self.fs.add_file(ROOT / "runtime", b"known")
        self.fs.add_file(SKILL / "SKILL.md", b"skill")
        self.state: Document = {
            "version": 1,
            "skill_dir": str(SKILL),
            "skill_created": True,
            "files": snapshot(self.fs, ROOT),
            "skill_files": snapshot(self.fs, SKILL),
        }
        self.fs.add_file(MANIFEST, dumps(self.state))
        self.fs.calls.clear()

    def read(self) -> Document:
        """Read the root's state."""
        return ownership.read_state(self.fs, ROOT, SKILL)

    def matching(self, expected: Snapshot | None = None) -> bool:
        """Match the skill against its recorded files."""
        files = (
            cast("Snapshot", self.state["skill_files"])
            if expected is None
            else expected
        )
        return ownership.matching_skill(self.fs, self.runner, self.host, SKILL, files)


class LockTest(Fixture):
    """The exclusive lock directory."""

    def test_lock_cleanup_and_conflict(self) -> None:
        """The lock is created private, released after errors, and exclusive."""
        with ownership.locked(self.fs, CONFIG):
            self.assertTrue(self.fs.is_dir(LOCK))
        message = "body failed"
        with (
            self.assertRaisesRegex(RuntimeError, message),
            ownership.locked(self.fs, CONFIG),
        ):
            raise RuntimeError(message)
        same(
            self,
            [call for call in self.fs.calls if call[0] in {"mkdir", "rmdir"}],
            [("mkdir", LOCK, 0o700, False, False), ("rmdir", LOCK)] * 2,
        )
        self.fs.add_dir(LOCK)
        self.fs.calls.clear()
        with (
            self.assertRaisesRegex(
                DependencyError,
                "^dependency operation is locked; "
                "inspect the interrupted operation first$",
            ),
            ownership.locked(self.fs, CONFIG),
        ):
            self.fail("locked operation entered")
        self.assertTrue(self.fs.is_dir(LOCK))
        same(self, [call[0] for call in self.fs.calls], ["mkdir", "is_dir"])

    def test_other_lock_errors_propagate(self) -> None:
        """A permission error creating the lock is not reported as locked."""
        self.fs.nodes[CONFIG].perm = 0o500
        with self.assertRaises(PermissionError), ownership.locked(self.fs, CONFIG):
            self.fail("locked operation entered")


class StateTest(Fixture):
    """The ownership manifest proves every owned file."""

    def test_complete_and_pending_state_are_validated(self) -> None:
        """A complete root, and a pending one whose manifest is in the candidate."""
        same(self, self.read(), self.state)
        expected = dict(snapshot(self.fs, ROOT))
        self.fs.add_file(CANDIDATE / "manifest.json", self.fs.data(MANIFEST))
        self.fs.add_file(CANDIDATE / "runtime", b"known")
        record = {
            "version": 1,
            "destination": str(ROOT),
            "token": CANDIDATE.name,
            "expected": expected,
        }
        self.fs.add_file(CANDIDATE / STAGE_NAME, dumps(record))
        journal = dict(
            record,
            candidate=str(CANDIDATE),
            candidate_id=[1, self.fs.nodes[CANDIDATE].inode],
        )
        self.fs.add_file(ROOT / PUBLICATION_NAME, dumps(journal))
        same(self, self.read(), self.state)
        del self.fs.nodes[MANIFEST]
        same(self, self.read(), self.state)

    def test_version_true_equals_one_as_json_comparison_does(self) -> None:
        """JSON true compares equal to version 1, as before the refactor."""
        self.fs.add_file(MANIFEST, dumps(dict(self.state, version=True)))
        self.assertIs(self.read()["version"], True)  # noqa: FBT003 - identity

    def test_missing_symlink_invalid_and_changed_ownership(self) -> None:
        """A missing, linked, invalid or contradicted manifest is refused.

        Scenario: dependency-provisioning/check-removal-safety/unit/negative
        """
        valid = self.fs.data(MANIFEST)
        no_manifest = (
            "^dependency directory has no valid ownership manifest; "
            "refusing to adopt it$"
        )
        del self.fs.nodes[MANIFEST]
        with self.assertRaisesRegex(DependencyError, no_manifest):
            self.read()
        self.fs.add_file(CONFIG / "other.json", valid)
        self.fs.add_link(MANIFEST, "../other.json")
        with self.assertRaisesRegex(DependencyError, no_manifest):
            self.read()
        del self.fs.nodes[MANIFEST]
        self.fs.add_dir(MANIFEST)
        with self.assertRaisesRegex(DependencyError, no_manifest):
            self.read()
        del self.fs.nodes[MANIFEST]
        invalid = "^dependency ownership manifest is invalid or targets another skill$"
        cases: tuple[dict[str, object], ...] = (
            {"version": 2},
            {"version": 0},
            {"skill_dir": "/other"},
            {"skill_dir": "/a"},
            {"skill_dir": "/zzz"},
            {"skill_created": 1},
            {"files": []},
            {"skill_files": []},
        )
        for changes in cases:
            with self.subTest(changes=changes):
                self.fs.add_file(MANIFEST, dumps(dict(self.state, **changes)))
                with self.assertRaisesRegex(DependencyError, invalid):
                    self.read()
        self.fs.add_file(MANIFEST, valid)
        self.fs.add_file(ROOT / "unknown", b"x")
        with self.assertRaisesRegex(
            DependencyError,
            "^owned dependency files changed; preserving the entire installation$",
        ):
            self.read()

    def test_adopted_flag_false_is_valid(self) -> None:
        """skill_created false is a valid boolean."""
        self.fs.add_file(MANIFEST, dumps(dict(self.state, skill_created=False)))
        self.assertIs(self.read()["skill_created"], False)  # noqa: FBT003 - identity


class SkillTest(Fixture):
    """The skill matches its recorded files or is refused."""

    def test_matching_missing_complete_pending_and_changed_skills(self) -> None:
        """Absent: False; equal or pending-equal: True; different: refused.

        Scenario: dependency-provisioning/remove/unit/negative
        """
        self.assertTrue(self.matching())
        self.fs.add_file(SKILL / "SKILL.md", b"edited")
        with self.assertRaisesRegex(
            DependencyError,
            "^existing skill differs or is incomplete; preserving it unchanged$",
        ):
            self.matching()
        del self.fs.nodes[SKILL / "SKILL.md"]
        del self.fs.nodes[SKILL]
        self.assertFalse(self.matching())
        same(self, self.runner.calls, [])
        self.fs.add_dir(Path("/real"))
        self.fs.add_link(SKILL, "/real")
        with self.assertRaisesRegex(DependencyError, "physical"):
            self.matching()

    def test_pending_skill_publication_uses_its_journal(self) -> None:
        """A pending skill is compared by its journal's expected files."""
        expected = self.state["skill_files"]
        candidate = Path("/.agent-harness-stage-two")
        self.fs.add_file(candidate / "SKILL.md", b"skill")
        record = {
            "version": 1,
            "destination": str(SKILL),
            "token": candidate.name,
            "expected": expected,
        }
        self.fs.add_file(candidate / STAGE_NAME, dumps(record))
        del self.fs.nodes[SKILL / "SKILL.md"]
        journal = dict(
            record,
            candidate=str(candidate),
            candidate_id=[1, self.fs.nodes[candidate].inode],
        )
        self.fs.add_file(SKILL / PUBLICATION_NAME, dumps(journal))
        self.assertTrue(self.matching())
        with self.assertRaisesRegex(DependencyError, "differs or is incomplete"):
            self.matching({"SKILL.md": {"sha256": "other"}})

    def test_ownership_check_missing_created_and_adopted(self) -> None:
        """No root: None; a created skill is matched; an adopted one is not.

        Scenario: dependency-provisioning/check-removal-safety/unit/positive
        """
        check = ownership.ownership_check
        self.assertIsNone(
            check(self.fs, self.runner, self.host, CONFIG / "absent", SKILL)
        )
        same(self, check(self.fs, self.runner, self.host, ROOT, SKILL), self.state)
        self.fs.add_file(SKILL / "SKILL.md", b"edited")
        with self.assertRaisesRegex(DependencyError, "differs or is incomplete"):
            check(self.fs, self.runner, self.host, ROOT, SKILL)
        adopted = dict(self.state, skill_created=False)
        self.fs.add_file(MANIFEST, dumps(adopted))
        same(self, check(self.fs, self.runner, self.host, ROOT, SKILL), adopted)


if __name__ == "__main__":
    unittest.main()
