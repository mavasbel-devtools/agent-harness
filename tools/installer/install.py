# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Copy every file under opencode/ into the OpenCode global config directory.

The installed copy is replaced, and files an earlier install copied that the
repository no longer has are deleted. {target}/.agent-harness-installed lists
every installed file as "{sha256}  {path}", the digest of the installed copy.
Every step keeps the order, child commands and messages of the former
install.sh.
"""

import stat
from pathlib import Path

from tools.common.ports import (
    Console,
    FileSystem,
    Host,
    ProcessResult,
    ProcessRunner,
)
from tools.installer.listing import (
    CP,
    MKDIR,
    CommandError,
    decode,
    entry_matches,
    failed,
    file_digest,
    lines,
    merge,
    parse_list,
    read_text,
    remove_empty_parents,
    remove_if_present,
    source_inventory,
    write_list,
)
from tools.installer.managed_block import has_marker, tail
from tools.installer.paths import (
    LIST_NAME,
    STATE_NAME,
    TEMPORARY_SUFFIX,
    config_directory,
    config_text,
    safe_entry,
    shell_status,
    skill_directory,
)

GUARDED_PREFIX = "skills/workflow-"


class _Run:
    """The ports, options and fixed paths of one install."""

    def __init__(  # noqa: PLR0913, PLR0917 - the ports, the paths and the option
        self,
        fs: FileSystem,
        runner: ProcessRunner,
        console: Console,
        root: Path,
        dst: Path,
        skill: str,
        assets_only: bool,  # noqa: FBT001 - one install option
    ) -> None:
        self.fs = fs
        self.runner = runner
        self.console = console
        self.root = root
        self.src = root / "opencode"
        self.dst = dst
        self.list = dst / LIST_NAME
        self.config = str(dst / "opencode.jsonc")
        self.state = str(dst / STATE_NAME)
        self.skill = skill
        self.assets_only = assets_only
        # Children run in the caller's working directory until the copy
        # (`cd "$src"` in install.sh), then in the source tree.
        self.in_source = False

    def child(self, *argv: str, capture: bool = False) -> ProcessResult:
        """Run a child in the current directory; capture keeps its stdout."""
        return self.runner.run(
            argv,
            cwd=self.src if self.in_source else None,
            env=None,
            stdin=None,
            capture=capture,
            discard=False,
            timeout=None,
        )

    def tool(self, name: str, *arguments: str) -> int:
        """Run one of the repository's tools without -B, as install.sh did."""
        script = str(self.root / "tools" / name)
        return shell_status(self.child("python3", script, *arguments).returncode)

    def guard(self, action: str, filename: str = "") -> int:
        """Run the framework-asset guard (-B: no bytecode in the repository)."""
        script = str(self.root / "tools/manage_framework_assets.py")
        argv = (script, str(self.src), str(self.dst), action, filename)
        return shell_status(self.child("python3", "-B", *argv).returncode)

    def same(self, name: str) -> bool:
        """Return whether the source and installed copies are equal (`cmp -s`)."""
        try:
            source = self.fs.read_bytes(self.src / name)
            return source == self.fs.read_bytes(self.dst / name)
        except OSError:
            return False


def _block_changed(run: _Run) -> bool:
    """Return whether the live tool-managed block differs from the repository's."""
    live_path = run.dst / "AGENTS.md"
    live = read_text(run.fs, live_path) if run.fs.is_file(live_path) else ""
    repository = read_text(run.fs, run.src / "AGENTS.md")
    return has_marker(live) and tail(live) != tail(repository)


def _preflight(run: _Run) -> int:
    """Check ownership, the managed block and the children; change nothing."""
    # Read-only guard runs before dependency, configuration or asset mutation.
    status = run.guard("check")
    if status:
        return status
    # The block below the marker in AGENTS.md belongs to other tools.
    if _block_changed(run):
        run.console.err(
            f"install: the tool-managed block of {run.dst}/AGENTS.md"
            f" differs from {run.src}/AGENTS.md;\n"
            "install: copy it into the repository first; nothing was changed\n"
        )
        return 1
    dst = str(run.dst)
    check = ("check", "--config", run.config, "--state", run.state)
    steps: list[tuple[str, ...]] = [("manage_workflow_agents.py", *check)]
    if not run.assets_only:
        provision = ("provision", "--config-dir", dst, "--skill-dir", run.skill)
        steps.append(("manage_dependencies.py", "doctor", "--config-dir", dst))
        steps.append(("manage_dependencies.py", *provision))
    for step in steps:
        status = run.tool(*step)
        if status:
            return status
    return 0


def _stale(run: _Run) -> str:
    """Return the list entries whose file the repository no longer has."""
    if not run.fs.is_file(run.list):
        return ""
    stale = []
    for digest, name in parse_list(read_text(run.fs, run.list)):
        if not safe_entry(name):
            run.console.err(f"install: skipped unsafe entry '{name}' in {run.list}\n")
        elif not run.fs.is_file(run.src / name):
            stale.append(digest + "  " + name)
    return "\n".join(stale)


def _copy_plain(run: _Run, name: str) -> None:
    """Copy one file through {dst}/{name}.harness-tmp, then rename it."""
    target = run.dst / name
    temporary = Path(str(target) + TEMPORARY_SUFFIX)
    try:
        run.fs.mkdir(target.parent, parents=True, exist_ok=True)
    except OSError as error:
        raise failed(MKDIR, error) from error
    try:
        source = run.src / name
        mode = stat.S_IMODE(run.fs.stat(source).mode)
        data = run.fs.read_bytes(source)
        if run.fs.lstat(temporary) is not None:
            run.fs.unlink(temporary)
        run.fs.create_exclusive(temporary, data, mode, sync=False)
    except OSError as error:
        raise failed(CP, error) from error
    # `mv` moved the copy into a folder standing in its way.
    if run.fs.is_dir(target):
        target /= temporary.name
    run.fs.replace(temporary, target)


def _copy_all(run: _Run, new: str) -> int:
    """Copy every new file, check it and name it on standard output."""
    for _, name in parse_list("".join(line + "\n" for line in lines(new))):
        if name.startswith(GUARDED_PREFIX) and "/" in name[len(GUARDED_PREFIX) :]:
            status = run.guard("copy", name)
            if status:
                return status
        else:
            _copy_plain(run, name)
        if not run.same(name):
            run.console.err(
                f"install: {run.dst}/{name} differs from {run.src}/{name}"
                " after the copy\n"
            )
            return 1
        run.console.out(f"installed {run.dst}/{name}\n")
    return 0


def _retire(run: _Run, stale: str) -> str:
    """Delete the stale files still as installed; return the edited ones' entries."""
    kept = []
    for digest, name in parse_list("".join(line + "\n" for line in lines(stale))):
        path = run.dst / name
        remove_if_present(run.fs, Path(str(path) + TEMPORARY_SUFFIX))
        if run.fs.exists(path):
            if not entry_matches(stale, file_digest(run.fs, path), name):
                run.console.err(
                    f"install: kept {run.dst}/{name}: no longer in the repository,"
                    " but edited after the install\n"
                )
                kept.append(digest + "  " + name)
                continue
            run.fs.unlink(path)
            run.console.err(f"removed {run.dst}/{name} (no longer in the repository)\n")
        for folder in remove_empty_parents(run.fs, run.dst, name):
            run.console.err(f"removed {run.dst}/{folder}\n")
    return "\n".join(kept)


def _publish(run: _Run) -> int:
    """Reserve, record, copy and retire; exit 1 when an edited file was kept."""
    run.in_source = True
    status = run.guard("reserve")
    if status:
        return status
    new = source_inventory(run.fs, run.src)
    stale = _stale(run)
    # Record the new files before copying, so an aborted install leaves every
    # copied file listed; the earlier entries stay too.
    earlier = read_text(run.fs, run.list) if run.fs.is_file(run.list) else None
    write_list(run.fs, run.list, merge(new, earlier))
    status = _copy_all(run, new)
    if status:
        return status
    kept = _retire(run, stale)
    write_list(run.fs, run.list, "".join(line + "\n" for line in lines(new, kept)))
    return 1 if kept else 0


def _apply(run: _Run) -> int:
    """Apply the workflow configuration, with the drawio command unless assets-only."""
    apply: tuple[str, ...] = ("apply", "--config", run.config, "--state", run.state)
    if not run.assets_only:
        script = str(run.root / "tools/manage_dependencies.py")
        command = run.child(
            "python3", script, "command", "--config-dir", str(run.dst), capture=True
        )
        if command.returncode:
            return shell_status(command.returncode)
        apply += ("--drawio-command", decode(command.stdout).rstrip("\n"))
    return run.tool("manage_workflow_agents.py", *apply)


def install(  # noqa: PLR0913, PLR0917 - the four ports, the root and the option
    fs: FileSystem,
    runner: ProcessRunner,
    host: Host,
    console: Console,
    root: Path,
    assets_only: bool,  # noqa: FBT001 - fixed by the architecture tree
) -> int:
    """Run the install; return the exit status of the former install.sh."""
    env = host.environ()
    configured = config_directory(env, host.cwd())
    if not fs.is_dir(configured):
        console.err(
            f"install: {config_text(env)} does not exist;"
            " install and start OpenCode first\n"
        )
        return 1
    dst = fs.resolve(configured)
    run = _Run(fs, runner, console, root, dst, skill_directory(env), assets_only)
    try:
        for step in (_preflight, _publish, _apply):
            status = step(run)
            if status:
                return status
    except CommandError as error:
        console.err(f"{error}\n")
        return 1
    return 0
