#!/usr/bin/env python3
"""Provision pinned harness dependencies without changing OpenCode configuration."""

import argparse
from contextlib import contextmanager
import hashlib
import importlib.util
import json
import marshal
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


SOURCE = Path(__file__).resolve().parents[1] / "dependencies"
ROOT_NAME = ".agent-harness-dependencies"
STATE_NAME = "manifest.json"
PUBLICATION_NAME = ".agent-harness-publication.json"
STAGE_NAME = ".agent-harness-stage.json"
STAGE_PREFIX = ".agent-harness-stage-"
SKILL_NAME = "ui-ux-pro-max"
SCRIPT_PREFIX = "~/.opencode/skills/ui-ux-pro-max"


class DependencyError(Exception):
    """An installation cannot be created or removed safely."""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def absolute_path(value):
    path = Path(value)
    if not path.is_absolute() or path != path.resolve():
        raise DependencyError("use an absolute, canonical path without symlinks")
    return path


def locations(config_dir, skill_dir):
    config = absolute_path(config_dir)
    skill = absolute_path(skill_dir)
    root = config / ROOT_NAME
    if not config.is_dir():
        raise DependencyError("OpenCode configuration directory does not exist")
    if root == skill or root in skill.parents or skill in root.parents or skill in config.parents or skill == config:
        raise DependencyError("dependency and skill destinations must be separate directories")
    if root.is_symlink():
        raise DependencyError("dependency destination is a symlink")
    return config, root, skill


def snapshot(directory):
    """Record directories, file bytes, and internal symlinks, without following links."""
    if not directory.is_dir() or directory.is_symlink():
        raise DependencyError("expected a physical dependency or skill directory")
    result = {}
    for parent, dirs, files in os.walk(directory, followlinks=False):
        for name in sorted(dirs + files):
            path = Path(parent) / name
            relative = path.relative_to(directory).as_posix()
            if path.is_symlink():
                target = path.resolve()
                if directory.resolve() not in target.parents:
                    raise DependencyError("installation contains a symlink outside its directory")
                result[relative] = {"link": os.readlink(path)}
            elif path.is_file():
                result[relative] = {"sha256": sha(path.read_bytes())}
            elif path.is_dir():
                result[relative] = {"directory": True}
            else:
                raise DependencyError("installation contains a non-regular filesystem entry")
    return result


def bytecode_matches(actual, compiled):
    """Compare code in an isolated parser: marshal reference flags can vary between processes."""
    if len(actual) > max(4096, len(compiled) * 2):
        return False
    probe = (
        "import io, marshal, sys\n"
        "raw = sys.stdin.buffer.read()\n"
        "size = int.from_bytes(raw[:4], 'little')\n"
        "expected = marshal.loads(raw[4:4+size])\n"
        "stream = io.BytesIO(raw[4+size:])\n"
        "actual = marshal.load(stream)\n"
        "def same(left, right):\n"
        " if type(left) is not type(right) or left != right: return False\n"
        " if type(right) is type(expected):\n"
        "  if left.co_filename != right.co_filename: return False\n"
        "  return all(same(a, b) for a, b in zip(left.co_consts, right.co_consts))\n"
        " return True\n"
        "sys.exit(0 if same(actual, expected) and not stream.read(1) else 1)\n"
    )
    try:
        result = subprocess.run([sys.executable, "-I", "-B", "-c", probe],
                                input=len(compiled).to_bytes(4, "little") + compiled + actual,
                                env={}, cwd=Path.home().anchor, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=5, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def skill_snapshot(directory, expected):
    """Ignore only bytecode reproducible from an unchanged, owned Python source."""
    actual = snapshot(directory)
    cache = "scripts/__pycache__"
    generated = []
    for relative in actual:
        match = re.fullmatch(r"scripts/__pycache__/(.+)\." + re.escape(sys.implementation.cache_tag)
                             + r"(?:\.opt-([12]))?\.pyc", relative)
        if not match:
            continue
        source_name = "scripts/" + match.group(1) + ".py"
        source = directory / source_name
        if actual.get(source_name) != expected.get(source_name) or source_name not in expected:
            continue
        path = directory / relative
        if path.is_symlink():
            continue
        data = path.read_bytes()
        if len(data) < 16 or data[:4] != importlib.util.MAGIC_NUMBER:
            continue
        flags = int.from_bytes(data[4:8], "little")
        if flags not in (0, 1, 3):
            continue
        source_bytes = source.read_bytes()
        if flags == 0:
            stamp = int(source.stat().st_mtime) & 0xffffffff
            header = stamp.to_bytes(4, "little") + (len(source_bytes) & 0xffffffff).to_bytes(4, "little")
        else:
            header = importlib.util.source_hash(source_bytes)
        code = compile(source_bytes, str(source), "exec", dont_inherit=True, optimize=int(match.group(2) or 0))
        if data[8:16] == header and bytecode_matches(data[16:], marshal.dumps(code)):
            generated.append(relative)
    for relative in generated:
        actual.pop(relative)
    if cache in actual and not any(name.startswith(cache + "/") for name in actual):
        # A cache directory is benign only when it held verified generated bytecode.
        if generated:
            actual.pop(cache)
    return actual


def publication(destination):
    """Validate an interrupted exclusive publication and its destination-local candidate."""
    marker = destination / PUBLICATION_NAME
    if not marker.exists() and not marker.is_symlink():
        return None
    if marker.is_symlink():
        raise DependencyError("publication marker is a symlink; preserving the installation")
    journal = json.loads(marker.read_text())
    candidate = absolute_path(journal["candidate"])
    if (journal.get("version") != 1 or journal.get("destination") != str(destination)
            or candidate.parent != destination.parent or not candidate.name.startswith(STAGE_PREFIX)
            or not isinstance(journal.get("expected"), dict)):
        raise DependencyError("publication provenance is invalid; preserving the installation")
    expected = journal["expected"]
    actual = snapshot(destination)
    actual.pop(PUBLICATION_NAME)
    if any(expected.get(name) != value for name, value in actual.items()):
        raise DependencyError("interrupted publication contains unknown or changed content")
    if candidate.exists():
        identity = candidate.stat()
        if journal.get("candidate_id") != [identity.st_dev, identity.st_ino]:
            raise DependencyError("publication candidate identity changed")
        stage_marker = candidate / STAGE_NAME
        if stage_marker.is_symlink() or (not stage_marker.is_file() and actual != expected):
            raise DependencyError("publication candidate has no ownership provenance")
        if stage_marker.exists():
            stage = json.loads(stage_marker.read_text())
            if stage != {key: journal[key] for key in ("version", "destination", "token", "expected")}:
                raise DependencyError("publication candidate ownership differs")
        files = snapshot(candidate)
        files.pop(STAGE_NAME, None)
        if (any(expected.get(name) != value for name, value in files.items())
                or (actual != expected and files != expected)):
            raise DependencyError("publication candidate changed; preserving it")
    elif actual != expected:
        raise DependencyError("interrupted publication is incomplete and its candidate is missing")
    return journal


def resume_publication(destination):
    journal = publication(destination)
    if journal is None:
        return
    candidate = Path(journal["candidate"])
    for relative, entry in sorted(journal["expected"].items(), key=lambda item: (item[0].count("/"), item[0])):
        path = destination / relative
        if path.exists() or path.is_symlink():
            continue  # publication() already proved the existing entry is identical.
        if "directory" in entry:
            path.mkdir()
        elif "link" in entry:
            path.symlink_to(entry["link"])
        else:
            # Candidate and target are on the same filesystem. link is atomic and never replaces.
            os.link(candidate / relative, path)
    publication(destination)
    # Remove only this verified candidate; retain the journal until its cleanup completes.
    if candidate.exists():
        shutil.rmtree(candidate)
    (destination / PUBLICATION_NAME).unlink()


def publish_tree(source, destination):
    """Reserve a destination exclusively; publish atomic file links, never rename over it."""
    if any((source / name).exists() for name in (STAGE_NAME, PUBLICATION_NAME)):
        raise DependencyError("source uses a reserved publication filename")
    expected = snapshot(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    candidate = Path(tempfile.mkdtemp(prefix=STAGE_PREFIX, dir=destination.parent))
    record = {"version": 1, "destination": str(destination), "token": candidate.name, "expected": expected}
    stage_marker = candidate / STAGE_NAME
    stage_marker.write_text(json.dumps(record, sort_keys=True))
    stage_marker.chmod(0o600)
    reserved = False
    try:
        shutil.copytree(source, candidate, dirs_exist_ok=True, symlinks=True)
        copied = snapshot(candidate)
        copied.pop(STAGE_NAME)
        if copied != expected:
            raise DependencyError("destination-local candidate differs from its source inventory")
        identity = candidate.stat()
        journal = dict(record, candidate=str(candidate), candidate_id=[identity.st_dev, identity.st_ino])
        # Exclusive mkdir is the no-clobber operation, including against an intervening empty directory.
        destination.mkdir(mode=0o700)
        reserved = True
        marker = destination / PUBLICATION_NAME
        with marker.open("x") as handle:
            handle.write(json.dumps(journal, sort_keys=True))
        marker.chmod(0o600)
        resume_publication(destination)
    finally:
        # An interrupted reserved publication retains its candidate and journal for recovery.
        if candidate.exists() and (not reserved or not (destination / PUBLICATION_NAME).exists()):
            marker_value = json.loads(stage_marker.read_text()) if stage_marker.is_file() and not stage_marker.is_symlink() else None
            files = snapshot(candidate)
            files.pop(STAGE_NAME, None)
            if marker_value != record or any(expected.get(name) != value for name, value in files.items()):
                raise DependencyError("staging content changed; preserving the inventoried candidate at " + str(candidate))
            shutil.rmtree(candidate)


def discard_tree(destination):
    journal = publication(destination)
    shutil.rmtree(destination)
    if journal and Path(journal["candidate"]).exists():
        shutil.rmtree(journal["candidate"])


def source_metadata(source=SOURCE):
    package = json.loads((source / "package.json").read_text())
    lock = json.loads((source / "package-lock.json").read_text())
    pins = package["dependencies"]
    if set(pins) != {"@drawio/mcp", "ui-ux-pro-max-cli"} or any(
        not re.fullmatch(r"\d+\.\d+\.\d+", version) for version in pins.values()
    ):
        raise DependencyError("dependency source must contain the two exact version pins")
    if lock["packages"][""]["dependencies"] != pins:
        raise DependencyError("dependency source and lockfile disagree")
    for name, version in pins.items():
        entry = lock["packages"]["node_modules/" + name]
        if entry["version"] != version or not entry.get("integrity"):
            raise DependencyError("lockfile is missing a pinned package integrity")
    return {
        "pins": pins,
        "sha256": {name: sha((source / name).read_bytes()) for name in ("package.json", "package-lock.json")},
        "upstream": {
            "ui-ux-pro-max-cli": "https://github.com/nextlevelbuilder/ui-ux-pro-max-skill",
            "@drawio/mcp": "https://github.com/jgraph/drawio-mcp",
        },
    }


def run(command, *, cwd, env, timeout=180):
    """Never echo subprocess output: npm configuration can contain credentials."""
    try:
        result = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as error:
        raise DependencyError("dependency command timed out; no command output was disclosed") from error
    except OSError as error:
        raise DependencyError("dependency executable could not be started") from error
    if result.returncode:
        raise DependencyError("dependency command failed; no command output was disclosed")
    return result.stdout


def executable(name):
    path = shutil.which(name)
    if path is None:
        raise DependencyError(f"{name} is required; install it using your preferred method")
    return path


def provisioning_prerequisites():
    if sys.version_info < (3, 9):
        raise DependencyError("Python 3.9 or newer is required")
    node = executable("node")
    npm = executable("npm")
    version = run([node, "--version"], cwd=SOURCE, env=os.environ.copy(), timeout=15).strip()
    match = re.fullmatch(r"v(\d+)\.\d+\.\d+", version)
    if not match or int(match.group(1)) < 20:
        raise DependencyError("Node.js 20 or newer is required by the locked dependency graph")
    return node, npm


def doctor():
    """Probe help/version only; never start a browser, install, or export."""
    report = {}
    env = os.environ.copy()
    env["PLANNOTATOR_UPDATE_CHECK"] = "0"
    env["DRAWIO_DISABLE_UPDATE"] = "true"
    for name in ("node", "npm", "drawio", "plannotator"):
        path = shutil.which(name)
        if path is None:
            report[name] = {"ok": False, "reason": "not on PATH; installation is required"}
            continue
        try:
            version = run([path, "--version"], cwd=Path.cwd(), env=env, timeout=15).strip()
            # Retain a version token only, never arbitrary CLI output.
            token = re.search(r"(?<![\d.])\d+\.\d+\.\d+(?:[-+][\w.-]+)?\b", version)
            ok = token is not None
            if name == "node":
                ok = ok and int(token.group().split(".")[0]) >= 20
            if name == "plannotator":
                help_text = run([path, "annotate", "--help"], cwd=Path.cwd(), env=env, timeout=15)
                ok = ok and all(flag in help_text for flag in ("--gate", "--json", "--result-file"))
            report[name] = {"ok": bool(ok), "version": token.group() if token else "unknown"}
        except DependencyError:
            report[name] = {"ok": False, "reason": "version/help capability check failed"}
    report["python"] = {"ok": sys.version_info >= (3, 9), "version": ".".join(map(str, sys.version_info[:3]))}
    return report


@contextmanager
def locked(config):
    path = config / (ROOT_NAME + ".lock")
    try:
        path.mkdir(mode=0o700)
    except FileExistsError as error:
        raise DependencyError("dependency operation is locked; inspect the interrupted operation first") from error
    try:
        yield
    finally:
        path.rmdir()


def read_state(root, skill):
    pending = publication(root)
    manifest = root / STATE_NAME
    if pending and not manifest.exists():
        manifest = Path(pending["candidate"]) / STATE_NAME
    if manifest.is_symlink() or not manifest.is_file():
        raise DependencyError("dependency directory has no valid ownership manifest; refusing to adopt it")
    state = json.loads(manifest.read_text())
    if (state.get("version") != 1 or state.get("skill_dir") != str(skill)
            or type(state.get("skill_created")) is not bool
            or not isinstance(state.get("files"), dict)
            or not isinstance(state.get("skill_files"), dict)):
        raise DependencyError("dependency ownership manifest is invalid or targets another skill")
    actual = dict(pending["expected"]) if pending else snapshot(root)
    actual.pop(STATE_NAME)
    if actual != state["files"]:
        raise DependencyError("owned dependency files changed; preserving the entire installation")
    return state


def matching_skill(skill, expected):
    if skill.exists() or skill.is_symlink():
        pending = publication(skill)
        actual = pending["expected"] if pending else skill_snapshot(skill, expected)
        if actual != expected:
            raise DependencyError("existing skill differs or is incomplete; preserving it unchanged")
        return True
    return False


def ownership_check(root, skill):
    if not root.exists():
        return None
    state = read_state(root, skill)
    # Adopted files are never removed, so subsequent edits do not block removal.
    if state["skill_created"]:
        matching_skill(skill, state["skill_files"])
    return state


def sandbox_environment(work):
    home = work / "home"
    home.mkdir()
    temporary = work / "tmp"
    temporary.mkdir()
    env = {key: value for key, value in os.environ.items()
           if not key.lower().startswith("npm_config_")
           and key not in ("NODE_OPTIONS", "NODE_PATH", "NODE_COMPILE_CACHE")}
    env.update(HOME=str(home), TMPDIR=str(temporary), XDG_CACHE_HOME=str(work / "cache"),
               XDG_CONFIG_HOME=str(work / "config"), XDG_DATA_HOME=str(work / "data"),
               PYTHONDONTWRITEBYTECODE="1", PLANNOTATOR_UPDATE_CHECK="0", NO_UPDATE_NOTIFIER="1")
    for name in ("user.npmrc", "global.npmrc"):
        (work / name).write_text("")
    return env


def stage_packages(work, skill, node, npm, source=SOURCE):
    metadata = source_metadata(source)
    stage = work / "installation"
    stage.mkdir()
    for name in ("package.json", "package-lock.json"):
        shutil.copyfile(source / name, stage / name)
    env = sandbox_environment(work)
    run([npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund", "--registry=https://registry.npmjs.org/",
         "--cache=" + str(work / "npm-cache"), "--userconfig=" + str(work / "user.npmrc"),
         "--globalconfig=" + str(work / "global.npmrc")], cwd=stage, env=env)
    for name, version in metadata["pins"].items():
        package = json.loads((stage / "node_modules" / name / "package.json").read_text())
        if package["version"] != version:
            raise DependencyError("installed dependency does not match its version pin")
    cli = stage / "node_modules/ui-ux-pro-max-cli/dist/index.js"
    run([node, str(cli), "init", "--ai", "opencode", "--global", "--offline"], cwd=work, env=env)
    generated = work / "home/.opencode/skills" / SKILL_NAME
    if not (generated / "SKILL.md").is_file() or not (generated / "scripts/search.py").is_file():
        raise DependencyError("UI/UX initializer did not produce the requested skill")
    # Only this requested skill is published; the six upstream siblings stay in scratch.
    staged_skill = stage / "skill-source"
    shutil.copytree(generated, staged_skill)
    target_prefix = SCRIPT_PREFIX if skill == Path.home() / ".opencode/skills" / SKILL_NAME else str(skill)
    document = staged_skill / "SKILL.md"
    document.write_text(document.read_text().replace(SCRIPT_PREFIX, target_prefix))
    return stage, metadata


def publish_skill(source, skill, work):
    if publication(skill):
        resume_publication(skill)
    if skill.exists() or skill.is_symlink():
        matching_skill(skill, snapshot(source))
        return
    publish_tree(source, skill)


def provision(config_dir, skill_dir, scratch_dir=None):
    config, root, skill = locations(config_dir, skill_dir)
    node, npm = provisioning_prerequisites()
    metadata = source_metadata()
    scratch = Path(scratch_dir or os.environ.get("AGENT_HARNESS_SCRATCH_DIR")
                   or Path(tempfile.gettempdir()) / "opencode" / os.environ.get("OPENCODE_SESSION_ID", "dependencies"))
    scratch.mkdir(parents=True, exist_ok=True)
    with locked(config), tempfile.TemporaryDirectory(prefix="dependency-provision-", dir=scratch) as temporary:
        work = Path(temporary)
        if root.exists():
            resume_publication(root)
            state = read_state(root, skill)
            if state.get("source") != metadata:
                raise DependencyError("dependency pins or source changed; remove the owned installation before upgrading")
            if publication(skill):
                resume_publication(skill)
            if not matching_skill(skill, state["skill_files"]):
                if not state["skill_created"]:
                    raise DependencyError("adopted skill is missing; restore it before reprovisioning")
                publish_skill(root / "skill-source", skill, work)
            return "already provisioned"
        stage, metadata = stage_packages(work, skill, node, npm)
        expected = snapshot(stage / "skill-source")
        adopted = matching_skill(skill, expected)
        state = {"version": 1, "source": metadata, "skill_dir": str(skill), "skill_created": not adopted,
                 "skill_files": expected, "files": snapshot(stage)}
        manifest = stage / STATE_NAME
        manifest.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
        manifest.chmod(0o600)
        publish_tree(stage, root)
        if not adopted:
            publish_skill(root / "skill-source", skill, work)
        return "provisioned (existing skill adopted)" if adopted else "provisioned"


def check(config_dir, skill_dir):
    config, root, skill = locations(config_dir, skill_dir)
    with locked(config):
        state = ownership_check(root, skill)
    return {"ownership": "safe to remove" if state else "not provisioned", "prerequisites": doctor()}


def remove(config_dir, skill_dir):
    config, root, skill = locations(config_dir, skill_dir)
    with locked(config):
        state = ownership_check(root, skill)
        if state is None:
            return "not provisioned"
        # Every owned tree is checked before the first deletion. Adopted skills are untouched.
        if state["skill_created"] and skill.exists():
            discard_tree(skill)
        discard_tree(root)
    return "removed"


def drawio_command(config_dir):
    config = absolute_path(config_dir)
    return ["node", str(config / ROOT_NAME / "node_modules/@drawio/mcp/src/index.js")]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("provision", "check", "remove", "command", "doctor"))
    parser.add_argument("--config-dir", required=True)
    parser.add_argument("--skill-dir")
    parser.add_argument("--scratch-dir")
    args = parser.parse_args(argv)
    try:
        if args.action == "command":
            print(json.dumps(drawio_command(args.config_dir)))
            return 0
        if args.action == "doctor":
            report = doctor()
            print(json.dumps(report, sort_keys=True))
            return 0 if all(value["ok"] for value in report.values()) else 1
        if not args.skill_dir:
            raise DependencyError("--skill-dir is required for provision, check and remove")
        if args.action == "provision":
            result = provision(args.config_dir, args.skill_dir, args.scratch_dir)
        elif args.action == "check":
            result = check(args.config_dir, args.skill_dir)
        else:
            result = remove(args.config_dir, args.skill_dir)
        print(json.dumps({"result": result, "dependency_dir": str(Path(args.config_dir) / ROOT_NAME),
                          "skill_dir": args.skill_dir}, sort_keys=True))
        return 0
    except (DependencyError, OSError, ValueError, KeyError, TypeError) as error:
        # OSError/JSON messages can include user data; do not print their raw details.
        message = str(error) if isinstance(error, DependencyError) else "dependency filesystem or metadata operation failed"
        print("dependencies: " + message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
