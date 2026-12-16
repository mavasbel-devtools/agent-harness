# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Canonical destination paths and inventories of installed trees."""

from pathlib import Path

from tools.common.ports import FileSystem
from tools.dependencies.model import ROOT_NAME, DependencyError, Snapshot, sha


def absolute_path(fs: FileSystem, value: str) -> Path:
    """Return the path when it is absolute and already canonical."""
    path = Path(value)
    if not path.is_absolute() or path != fs.resolve(path):
        message = "use an absolute, canonical path without symlinks"
        raise DependencyError(message)
    return path


def locations(
    fs: FileSystem, config_dir: str, skill_dir: str
) -> tuple[Path, Path, Path]:
    """Return the configuration, dependency and skill directories, checked apart."""
    config = absolute_path(fs, config_dir)
    skill = absolute_path(fs, skill_dir)
    root = config / ROOT_NAME
    if not fs.is_dir(config):
        message = "OpenCode configuration directory does not exist"
        raise DependencyError(message)
    # The skill may not contain the root, nor be the configuration directory or
    # one of its parents (which would contain the root as well).
    if (
        root == skill
        or root in skill.parents
        or skill in config.parents
        or skill == config
    ):
        message = "dependency and skill destinations must be separate directories"
        raise DependencyError(message)
    if fs.is_symlink(root):
        message = "dependency destination is a symlink"
        raise DependencyError(message)
    return config, root, skill


def snapshot(fs: FileSystem, directory: Path) -> Snapshot:
    """Record directories, file bytes and internal symlinks without following links."""
    if not fs.is_dir(directory) or fs.is_symlink(directory):
        message = "expected a physical dependency or skill directory"
        raise DependencyError(message)
    result: Snapshot = {}
    for parent, dirs, files in fs.walk(directory, strict=False):
        for name in sorted(dirs + files):
            path = Path(parent) / name
            relative = path.relative_to(directory).as_posix()
            if fs.is_symlink(path):
                target = fs.resolve(path)
                if fs.resolve(directory) not in target.parents:
                    message = "installation contains a symlink outside its directory"
                    raise DependencyError(message)
                result[relative] = {"link": fs.readlink(path)}
            elif fs.is_file(path):
                result[relative] = {"sha256": sha(fs.read_bytes(path))}
            elif fs.is_dir(path):
                result[relative] = {"directory": True}
            else:
                message = "installation contains a non-regular filesystem entry"
                raise DependencyError(message)
    return result
