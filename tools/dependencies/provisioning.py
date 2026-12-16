# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Sandboxed staging of the pinned packages and the provision flow."""

import json
from pathlib import Path
from typing import cast

from tools.common.ports import FileSystem, Host, ProcessRunner
from tools.dependencies.inventory import locations, snapshot
from tools.dependencies.model import (
    SCRIPT_PREFIX,
    SKILL_NAME,
    STATE_NAME,
    DependencyError,
    Document,
    Snapshot,
)
from tools.dependencies.ownership import locked, matching_skill, read_state
from tools.dependencies.prerequisites import (
    provisioning_prerequisites,
    run,
    source_metadata,
)
from tools.dependencies.publication import (
    load,
    publication,
    publish_tree,
    resume_publication,
)

STATE_VERSION = 1
PRIVATE = 0o600
# User and Node.js settings that could redirect or alter the locked install.
NODE_SETTINGS = ("NODE_OPTIONS", "NODE_PATH", "NODE_COMPILE_CACHE")
NPM_PREFIX = "npm_config_"
REGISTRY = "https://registry.npmjs.org/"
WORK_PREFIX = "dependency-provision-"


def sandbox_environment(fs: FileSystem, host: Host, work: Path) -> dict[str, str]:
    """Return an environment whose home, caches and npm settings live in work."""
    home = work / "home"
    fs.mkdir(home)
    temporary = work / "tmp"
    fs.mkdir(temporary)
    env = {
        key: value
        for key, value in host.environ().items()
        if not key.lower().startswith(NPM_PREFIX) and key not in NODE_SETTINGS
    }
    env.update(
        HOME=str(home),
        TMPDIR=str(temporary),
        XDG_CACHE_HOME=str(work / "cache"),
        XDG_CONFIG_HOME=str(work / "config"),
        XDG_DATA_HOME=str(work / "data"),
        PYTHONDONTWRITEBYTECODE="1",
        PLANNOTATOR_UPDATE_CHECK="0",
        NO_UPDATE_NOTIFIER="1",
    )
    for name in ("user.npmrc", "global.npmrc"):
        fs.write_text(work / name, "")
    return env


def stage_packages(  # noqa: PLR0913, PLR0917 - the tree's signature: three ports and the inputs
    fs: FileSystem,
    runner: ProcessRunner,
    host: Host,
    work: Path,
    skill: Path,
    node: str,
    npm: str,
    source: Path,
) -> tuple[Path, Document]:
    """Install the locked packages in work and generate the requested skill."""
    metadata = source_metadata(fs, source)
    stage = work / "installation"
    fs.mkdir(stage)
    for name in ("package.json", "package-lock.json"):
        fs.copyfile(source / name, stage / name)
    env = sandbox_environment(fs, host, work)
    run(
        runner,
        [
            npm,
            "ci",
            "--ignore-scripts",
            "--no-audit",
            "--no-fund",
            "--registry=" + REGISTRY,
            "--cache=" + str(work / "npm-cache"),
            "--userconfig=" + str(work / "user.npmrc"),
            "--globalconfig=" + str(work / "global.npmrc"),
        ],
        cwd=stage,
        env=env,
    )
    for name, version in cast("dict[str, str]", metadata["pins"]).items():
        package = load(fs, stage / "node_modules" / name / "package.json")
        if package["version"] != version:
            message = "installed dependency does not match its version pin"
            raise DependencyError(message)
    cli = stage / "node_modules/ui-ux-pro-max-cli/dist/index.js"
    run(
        runner,
        [node, str(cli), "init", "--ai", "opencode", "--global", "--offline"],
        cwd=work,
        env=env,
    )
    generated = work / "home/.opencode/skills" / SKILL_NAME
    if not fs.is_file(generated / "SKILL.md") or not fs.is_file(
        generated / "scripts/search.py"
    ):
        message = "UI/UX initializer did not produce the requested skill"
        raise DependencyError(message)
    # Only this requested skill is published; the six upstream siblings stay in scratch.
    staged_skill = stage / "skill-source"
    fs.copytree(generated, staged_skill, symlinks=False, dirs_exist_ok=False)
    home_skill = host.home() / ".opencode/skills" / SKILL_NAME
    target_prefix = SCRIPT_PREFIX if skill == home_skill else str(skill)
    document = staged_skill / "SKILL.md"
    text = fs.read_text(document, encoding=None, newline=None)
    fs.write_text(document, text.replace(SCRIPT_PREFIX, target_prefix))
    return stage, metadata


def publish_skill(
    fs: FileSystem, runner: ProcessRunner, host: Host, source: Path, skill: Path
) -> None:
    """Resume, adopt or publish the skill from the owned skill source."""
    if publication(fs, skill):
        resume_publication(fs, skill)
    if fs.exists(skill) or fs.is_symlink(skill):
        matching_skill(fs, runner, host, skill, snapshot(fs, source))
        return
    publish_tree(fs, source, skill)


def _repeat(
    fs: FileSystem,
    runner: ProcessRunner,
    host: Host,
    paths: tuple[Path, Path],
    metadata: Document,
) -> str:
    """Resume an existing installation and restore its missing created skill."""
    root, skill = paths
    resume_publication(fs, root)
    state = read_state(fs, root, skill)
    if state.get("source") != metadata:
        message = (
            "dependency pins or source changed; "
            "remove the owned installation before upgrading"
        )
        raise DependencyError(message)
    if publication(fs, skill):
        resume_publication(fs, skill)
    if not matching_skill(
        fs, runner, host, skill, cast("Snapshot", state["skill_files"])
    ):
        if not state["skill_created"]:
            message = "adopted skill is missing; restore it before reprovisioning"
            raise DependencyError(message)
        publish_skill(fs, runner, host, root / "skill-source", skill)
    return "already provisioned"


def _scratch(host: Host, scratch_dir: "str | None") -> Path:
    """Return the scratch directory: argument, environment, then the default."""
    environ = host.environ()
    return Path(
        scratch_dir
        or environ.get("AGENT_HARNESS_SCRATCH_DIR")
        or host.temp_dir()
        / "opencode"
        / environ.get("OPENCODE_SESSION_ID", "dependencies")
    )


def provision(  # noqa: PLR0913, PLR0917 - the tree's signature: three ports and the inputs
    fs: FileSystem,
    runner: ProcessRunner,
    host: Host,
    source: Path,
    config_dir: str,
    skill_dir: str,
    scratch_dir: "str | None",
) -> str:
    """Provision, repeat, or adopt; publish only verified, owned content."""
    config, root, skill = locations(fs, config_dir, skill_dir)
    node, npm = provisioning_prerequisites(runner, host, source)
    metadata = source_metadata(fs, source)
    scratch = _scratch(host, scratch_dir)
    fs.mkdir(scratch, parents=True, exist_ok=True)
    with locked(fs, config), fs.temporary_directory(WORK_PREFIX, scratch) as work:
        if fs.exists(root):
            return _repeat(fs, runner, host, (root, skill), metadata)
        stage, metadata = stage_packages(
            fs, runner, host, work, skill, node, npm, source
        )
        expected = snapshot(fs, stage / "skill-source")
        adopted = matching_skill(fs, runner, host, skill, expected)
        state = {
            "version": STATE_VERSION,
            "source": metadata,
            "skill_dir": str(skill),
            "skill_created": not adopted,
            "skill_files": expected,
            "files": snapshot(fs, stage),
        }
        manifest = stage / STATE_NAME
        fs.write_text(manifest, json.dumps(state, indent=2, sort_keys=True) + "\n")
        fs.chmod(manifest, PRIVATE)
        publish_tree(fs, stage, root)
        if not adopted:
            publish_skill(fs, runner, host, root / "skill-source", skill)
        return "provisioned (existing skill adopted)" if adopted else "provisioned"
