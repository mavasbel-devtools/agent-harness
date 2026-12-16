# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Delete from the OpenCode global config directory every listed file.

{target}/.agent-harness-installed holds "{sha256}  {path}" per installed file.
A file whose digest differs from every listed one was edited after the
install: it is kept and named, and the exit status is 1. Every step keeps the
order, child commands and messages of the former uninstall.sh.
"""

from pathlib import Path

from tools.common.ports import Console, FileSystem, Host, ProcessRunner
from tools.installer.listing import (
    CommandError,
    entry_matches,
    file_digest,
    parse_list,
    read_text,
    remove_empty_parents,
    remove_if_present,
)
from tools.installer.paths import (
    DEPENDENCIES_NAME,
    LIST_NAME,
    STATE_NAME,
    TEMPORARY_SUFFIX,
    config_directory,
    config_text,
    safe_entry,
    shell_status,
    skill_directory,
)


class _Run:
    """The ports and fixed paths of one uninstall."""

    def __init__(  # noqa: PLR0913, PLR0917 - the ports, the paths and the root
        self,
        fs: FileSystem,
        runner: ProcessRunner,
        console: Console,
        root: Path,
        dst: str,
        target: Path,
    ) -> None:
        self.fs = fs
        self.runner = runner
        self.console = console
        self.root = root
        # dst is the text uninstall.sh printed; target is the same directory
        # as a path below the working directory.
        self.dst = dst
        self.target = target
        self.listed = f"{dst}/{LIST_NAME}"

    def tool(self, name: str, *arguments: str) -> int:
        """Run one of the repository's tools without -B, as uninstall.sh did."""
        argv = ("python3", str(self.root / "tools" / name), *arguments)
        result = self.runner.run(
            argv,
            cwd=None,
            env=None,
            stdin=None,
            capture=False,
            discard=False,
            timeout=None,
        )
        return shell_status(result.returncode)

    def entries(self) -> tuple[str, list[str]]:
        """Return the list text and the name of each complete line."""
        listing = read_text(self.fs, self.target / LIST_NAME)
        return listing, [name for _, name in parse_list(listing)]

    def unsafe(self, name: str) -> bool:
        """Name an unsafe entry on standard error and return True for it."""
        if safe_entry(name):
            return False
        self.console.err(f"uninstall: skipped unsafe entry '{name}' in {self.listed}\n")
        return True

    def edited(self, listing: str, name: str) -> bool:
        """Name an existing file matching none of its digests; return True for it."""
        path = self.target / name
        digest = file_digest(self.fs, path) if self.fs.exists(path) else None
        if digest is None or entry_matches(listing, digest, name):
            return False
        self.console.err(
            f"uninstall: kept {self.dst}/{name}: edited after the install\n"
        )
        return True


def _preflight(run: _Run) -> int:
    """Check every entry before any part of the installation is removed."""
    listing, names = run.entries()
    status = 0
    for name in names:
        if run.unsafe(name) or run.edited(listing, name):
            status = 1
    return status


def _children(run: _Run, config: str, state: str, skill: str) -> int:
    """Check, then restore the configuration and remove the dependencies."""
    workflow = ("--config", config, "--state", state)
    dependencies = ("--config-dir", run.dst, "--skill-dir", skill)
    # The dependency children run only while the ownership record exists.
    steps = (
        (False, "manage_workflow_agents.py", "check-restore", *workflow),
        (True, "manage_dependencies.py", "check", *dependencies),
        (False, "manage_workflow_agents.py", "restore", *workflow),
        (True, "manage_dependencies.py", "remove", *dependencies),
    )
    for owned_only, *step in steps:
        if owned_only and not run.fs.exists(run.target / DEPENDENCIES_NAME):
            continue
        status = run.tool(*step)
        if status:
            return status
    return 0


def _remove(run: _Run) -> int:
    """Remove each listed file still as installed and its empty folders."""
    listing, names = run.entries()
    status = 0
    for name in names:
        if run.unsafe(name):
            status = 1
            continue
        path = run.target / name
        remove_if_present(run.fs, Path(str(path) + TEMPORARY_SUFFIX))
        # A path may be listed twice (old and new digest) after an aborted
        # install; the file is as installed when its digest matches any entry.
        if run.edited(listing, name):
            status = 1
            continue
        if run.fs.exists(path):
            run.fs.unlink(path)
            run.console.out(f"removed {run.dst}/{name}\n")
        # Empty folders below skills/; skills/, agents/ and the config
        # directory itself stay.
        for folder in remove_empty_parents(run.fs, run.target, name):
            run.console.out(f"removed {run.dst}/{folder}\n")
    return status


def uninstall(
    fs: FileSystem,
    runner: ProcessRunner,
    host: Host,
    console: Console,
    root: Path,
) -> int:
    """Run the uninstall; return the exit status of the former uninstall.sh."""
    env = host.environ()
    cwd = host.cwd()
    configured = config_directory(env, cwd)
    is_dir = fs.is_dir(configured)
    dst = str(fs.resolve(configured)) if is_dir else config_text(env)
    run = _Run(fs, runner, console, root, dst, cwd / dst)
    try:
        remove_if_present(fs, run.target / (LIST_NAME + TEMPORARY_SUFFIX))
        if not fs.is_file(run.target / LIST_NAME):
            console.out(f"uninstall: {run.listed} is missing; nothing to remove\n")
            return 0
        config = f"{dst}/opencode.jsonc"
        state = f"{dst}/{STATE_NAME}"
        skill = skill_directory(env)
        status = _preflight(run) or _children(run, config, state, skill)
        if status:
            return status
        status = _remove(run)
        if not status:
            fs.unlink(run.target / LIST_NAME)
            console.out(f"removed {run.listed}\n")
    except CommandError as error:
        console.err(f"{error}\n")
        return 1
    return status
