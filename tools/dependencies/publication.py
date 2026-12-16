# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Exclusive publication of a tree, its journal, resumption and discarding."""

import json
from pathlib import Path
from typing import cast

from tools.common.ports import FileSystem
from tools.dependencies.inventory import absolute_path, snapshot
from tools.dependencies.model import (
    PUBLICATION_NAME,
    STAGE_NAME,
    STAGE_PREFIX,
    DependencyError,
    Document,
    Snapshot,
)

JOURNAL_VERSION = 1
PRIVATE = 0o600
RESERVED_MODE = 0o700
# open(path, "x") creates with 0o666 before the umask; chmod then narrows it.
CREATE_MODE = 0o666
STAGE_KEYS = ("version", "destination", "token", "expected")


def load(fs: FileSystem, path: Path) -> Document:
    """Return a JSON document read in the locale's default text encoding."""
    # The document's shape is checked by each caller, as before the refactor.
    return cast("Document", json.loads(fs.read_text(path, encoding=None, newline=None)))


def _depth_then_name(item: tuple[str, object]) -> tuple[int, str]:
    """Order parents before children, then by name."""
    return item[0].count("/"), item[0]


def _candidate(fs: FileSystem, journal: Document, actual: Snapshot) -> None:
    """Check an existing candidate's identity, ownership and inventory."""
    expected = cast("Snapshot", journal["expected"])
    candidate = Path(cast("str", journal["candidate"]))
    identity = fs.stat(candidate)
    if journal.get("candidate_id") != [identity.device, identity.inode]:
        message = "publication candidate identity changed"
        raise DependencyError(message)
    stage_marker = candidate / STAGE_NAME
    if fs.is_symlink(stage_marker) or (
        not fs.is_file(stage_marker) and actual != expected
    ):
        message = "publication candidate has no ownership provenance"
        raise DependencyError(message)
    if fs.exists(stage_marker):
        stage = load(fs, stage_marker)
        if stage != {key: journal[key] for key in STAGE_KEYS}:
            message = "publication candidate ownership differs"
            raise DependencyError(message)
    files = snapshot(fs, candidate)
    files.pop(STAGE_NAME, None)
    if any(expected.get(name) != value for name, value in files.items()) or (
        expected not in (actual, files)
    ):
        message = "publication candidate changed; preserving it"
        raise DependencyError(message)


def publication(fs: FileSystem, destination: Path) -> "Document | None":
    """Validate an interrupted exclusive publication and its local candidate."""
    marker = destination / PUBLICATION_NAME
    if not fs.exists(marker) and not fs.is_symlink(marker):
        return None
    if fs.is_symlink(marker):
        message = "publication marker is a symlink; preserving the installation"
        raise DependencyError(message)
    journal = load(fs, marker)
    candidate = absolute_path(fs, cast("str", journal["candidate"]))
    if (
        journal.get("version") != JOURNAL_VERSION
        or journal.get("destination") != str(destination)
        or candidate.parent != destination.parent
        or not candidate.name.startswith(STAGE_PREFIX)
        or not isinstance(journal.get("expected"), dict)
    ):
        message = "publication provenance is invalid; preserving the installation"
        raise DependencyError(message)
    expected = cast("Snapshot", journal["expected"])
    actual = snapshot(fs, destination)
    actual.pop(PUBLICATION_NAME)
    if any(expected.get(name) != value for name, value in actual.items()):
        message = "interrupted publication contains unknown or changed content"
        raise DependencyError(message)
    if fs.exists(candidate):
        _candidate(fs, journal, actual)
    elif actual != expected:
        message = "interrupted publication is incomplete and its candidate is missing"
        raise DependencyError(message)
    return journal


def resume_publication(fs: FileSystem, destination: Path) -> None:
    """Complete a validated interrupted publication, then remove its candidate."""
    journal = publication(fs, destination)
    if journal is None:
        return
    candidate = Path(cast("str", journal["candidate"]))
    expected = cast("Snapshot", journal["expected"])
    for relative, entry in sorted(expected.items(), key=_depth_then_name):
        path = destination / relative
        if fs.exists(path) or fs.is_symlink(path):
            continue  # publication() already proved the existing entry is identical.
        if "directory" in entry:
            fs.mkdir(path)
        elif "link" in entry:
            fs.symlink(cast("str", entry["link"]), path)
        else:
            # Candidate and target are on the same filesystem.
            # link is atomic and never replaces.
            fs.link(candidate / relative, path)
    publication(fs, destination)
    # Remove only this verified candidate;
    # retain the journal until its cleanup completes.
    if fs.exists(candidate):
        fs.rmtree(candidate)
    fs.unlink(destination / PUBLICATION_NAME)


def _discard_candidate(
    fs: FileSystem,
    candidate: Path,
    stage_marker: Path,
    record: Document,
    expected: Snapshot,
) -> None:
    """Remove an unpublished candidate only while it holds its own inventory."""
    marker_value = (
        load(fs, stage_marker)
        if fs.is_file(stage_marker) and not fs.is_symlink(stage_marker)
        else None
    )
    files = snapshot(fs, candidate)
    files.pop(STAGE_NAME, None)
    if marker_value != record or any(
        expected.get(name) != value for name, value in files.items()
    ):
        message = (
            "staging content changed; preserving the inventoried candidate at "
            + str(candidate)
        )
        raise DependencyError(message)
    fs.rmtree(candidate)


def publish_tree(fs: FileSystem, source: Path, destination: Path) -> None:
    """Reserve a destination exclusively; publish atomic file links, never rename."""
    if any(fs.exists(source / name) for name in (STAGE_NAME, PUBLICATION_NAME)):
        message = "source uses a reserved publication filename"
        raise DependencyError(message)
    expected = snapshot(fs, source)
    fs.mkdir(destination.parent, parents=True, exist_ok=True)
    candidate = fs.make_temp_dir(STAGE_PREFIX, destination.parent)
    record: Document = {
        "version": JOURNAL_VERSION,
        "destination": str(destination),
        "token": candidate.name,
        "expected": expected,
    }
    stage_marker = candidate / STAGE_NAME
    fs.write_text(stage_marker, json.dumps(record, sort_keys=True))
    fs.chmod(stage_marker, PRIVATE)
    reserved = False
    try:
        fs.copytree(source, candidate, symlinks=True, dirs_exist_ok=True)
        copied = snapshot(fs, candidate)
        copied.pop(STAGE_NAME)
        if copied != expected:
            message = "destination-local candidate differs from its source inventory"
            raise DependencyError(message)
        identity = fs.stat(candidate)
        journal = dict(
            record,
            candidate=str(candidate),
            candidate_id=[identity.device, identity.inode],
        )
        # Exclusive mkdir is the no-clobber operation,
        # including against an intervening empty directory.
        fs.mkdir(destination, RESERVED_MODE)
        reserved = True
        marker = destination / PUBLICATION_NAME
        text = json.dumps(journal, sort_keys=True)
        fs.create_exclusive(marker, text.encode(), CREATE_MODE, sync=False)
        fs.chmod(marker, PRIVATE)
        resume_publication(fs, destination)
    finally:
        # An interrupted reserved publication retains its candidate and journal
        # for recovery.
        if fs.exists(candidate) and (
            not reserved or not fs.exists(destination / PUBLICATION_NAME)
        ):
            _discard_candidate(fs, candidate, stage_marker, record, expected)


def discard_tree(fs: FileSystem, destination: Path) -> None:
    """Remove a verified tree and the candidate of its pending publication."""
    journal = publication(fs, destination)
    fs.rmtree(destination)
    if journal and fs.exists(Path(cast("str", journal["candidate"]))):
        fs.rmtree(Path(cast("str", journal["candidate"])))
