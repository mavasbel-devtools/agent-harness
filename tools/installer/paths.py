# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Path rules of the former install.sh and uninstall.sh, as text."""

from collections.abc import Mapping
from pathlib import Path

LIST_NAME = ".agent-harness-installed"
STATE_NAME = ".agent-harness-workflow-state.json"
DEPENDENCIES_NAME = ".agent-harness-dependencies"
TEMPORARY_SUFFIX = ".harness-tmp"
# Empty folders are removed up to, but not including, these.
KEPT_FOLDERS = (".", "skills", "agents")


def shell_status(returncode: int) -> int:
    """Return the shell's status for a child: 128 + n after signal n."""
    return 128 - returncode if returncode < 0 else returncode


def safe_entry(name: str) -> bool:
    """Return whether a list entry is a relative path inside the config directory."""
    return not (
        name in ("", "..")
        or name.startswith(("/", "../"))
        or name.endswith("/..")
        or "/../" in name
    )


def config_text(env: Mapping[str, str]) -> str:
    """Return ${XDG_CONFIG_HOME:-$HOME/.config}/opencode as the shell expands it."""
    base = env.get("XDG_CONFIG_HOME") or env["HOME"] + "/.config"
    return base + "/opencode"


def config_directory(env: Mapping[str, str], cwd: Path) -> Path:
    """Return the config directory; a relative one is below the working directory."""
    return cwd / config_text(env)


def skill_directory(env: Mapping[str, str]) -> str:
    """Return ${AGENT_HARNESS_UI_SKILL_DIR:-$HOME/.opencode/skills/ui-ux-pro-max}."""
    return (
        env.get("AGENT_HARNESS_UI_SKILL_DIR")
        or env["HOME"] + "/.opencode/skills/ui-ux-pro-max"
    )


def _dirname(name: str) -> str:
    """Return dirname(1) of a relative path."""
    head, slash, _ = name.rstrip("/").rpartition("/")
    return head.rstrip("/") if slash else "."


def removable_parents(name: str) -> list[str]:
    """Return the folders of a safe entry to try to remove, deepest first."""
    folders = []
    folder = _dirname(name)
    while folder not in KEPT_FOLDERS:
        folders.append(folder)
        folder = _dirname(folder)
    return folders
