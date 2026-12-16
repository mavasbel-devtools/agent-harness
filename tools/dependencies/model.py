# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Names, document types and the error type of dependency provisioning."""

import hashlib

ROOT_NAME = ".agent-harness-dependencies"
STATE_NAME = "manifest.json"
PUBLICATION_NAME = ".agent-harness-publication.json"
STAGE_NAME = ".agent-harness-stage.json"
STAGE_PREFIX = ".agent-harness-stage-"
SKILL_NAME = "ui-ux-pro-max"
SCRIPT_PREFIX = "~/.opencode/skills/ui-ux-pro-max"

# A JSON object as read from a manifest or journal; values stay unchecked
# until the code that reads them checks them, as before the refactor.
Document = dict[str, object]
# A tree inventory: relative path to {"sha256"}, {"link"} or {"directory"}.
Snapshot = dict[str, dict[str, object]]


class DependencyError(Exception):
    """An installation cannot be created or removed safely."""


def sha(data: bytes) -> str:
    """Return the SHA-256 hex digest of the bytes."""
    return hashlib.sha256(data).hexdigest()
