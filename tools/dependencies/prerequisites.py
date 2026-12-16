# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""Pinned source metadata, quiet child runs, and host prerequisite probes."""

import io
import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import cast

from tools.common.ports import FileSystem, Host, ProcessRunner, ProcessTimeout
from tools.dependencies.model import DependencyError, Document, sha

PINNED = {"@drawio/mcp", "ui-ux-pro-max-cli"}
EXACT_VERSION = r"\d+\.\d+\.\d+"
UPSTREAM = {
    "ui-ux-pro-max-cli": "https://github.com/nextlevelbuilder/ui-ux-pro-max-skill",
    "@drawio/mcp": "https://github.com/jgraph/drawio-mcp",
}
MINIMUM_PYTHON = (3, 9)
MINIMUM_NODE = 20
PROBE_TIMEOUT = 15
COMMAND_TIMEOUT = 180
# Each probed tool: its name, the lowest accepted major version (None: any),
# and whether its annotate help must offer every flag in PLANNOTATOR_FLAGS.
TOOLS: "tuple[tuple[str, int | None, bool], ...]" = (
    ("node", MINIMUM_NODE, False),
    ("npm", None, False),
    ("drawio", None, False),
    ("plannotator", None, True),
)
PLANNOTATOR_FLAGS = ("--gate", "--json", "--result-file")
VERSION_PATTERN = r"(?<![\d.])\d+\.\d+\.\d+(?:[-+][\w.-]+)?\b"


def _field(document: object, *keys: str) -> object:
    """Index nested JSON objects; a wrong shape raises as indexing does."""
    for key in keys:
        document = cast("Document", document)[key]
    return document


def _document(fs: FileSystem, path: Path) -> object:
    """Return parsed JSON read in the locale's default text encoding."""
    return cast("object", json.loads(fs.read_text(path, encoding=None, newline=None)))


def source_metadata(fs: FileSystem, source: Path) -> Document:
    """Return the exact pins, their file digests and upstream URLs, checked."""
    package = _document(fs, source / "package.json")
    lock = _document(fs, source / "package-lock.json")
    pins = cast("dict[str, str]", _field(package, "dependencies"))
    if set(pins) != PINNED or any(
        not re.fullmatch(EXACT_VERSION, version) for version in pins.values()
    ):
        message = "dependency source must contain the two exact version pins"
        raise DependencyError(message)
    if _field(lock, "packages", "", "dependencies") != pins:
        message = "dependency source and lockfile disagree"
        raise DependencyError(message)
    for name, version in pins.items():
        entry = cast("Document", _field(lock, "packages", "node_modules/" + name))
        if entry["version"] != version or not entry.get("integrity"):
            message = "lockfile is missing a pinned package integrity"
            raise DependencyError(message)
    return {
        "pins": pins,
        "sha256": {
            name: sha(fs.read_bytes(source / name))
            for name in ("package.json", "package-lock.json")
        },
        "upstream": dict(UPSTREAM),
    }


def _text(data: bytes) -> str:
    """Decode like subprocess text mode: locale encoding, universal newlines."""
    return io.TextIOWrapper(io.BytesIO(data), encoding=None, newline=None).read()


def run(
    runner: ProcessRunner,
    command: Sequence[str],
    *,
    cwd: Path,
    env: Mapping[str, str],
    timeout: float = COMMAND_TIMEOUT,
) -> str:
    """Never echo subprocess output: npm configuration can contain credentials."""
    try:
        result = runner.run(
            command,
            cwd=cwd,
            env=env,
            stdin=None,
            capture=True,
            discard=False,
            timeout=timeout,
        )
    except ProcessTimeout as error:
        message = "dependency command timed out; no command output was disclosed"
        raise DependencyError(message) from error
    except OSError as error:
        message = "dependency executable could not be started"
        raise DependencyError(message) from error
    # Text mode decoded the output before the exit status was examined.
    output = _text(result.stdout)
    if result.returncode:
        message = "dependency command failed; no command output was disclosed"
        raise DependencyError(message)
    return output


def executable(host: Host, name: str) -> str:
    """Return the executable's path found through PATH."""
    path = host.which(name)
    if path is None:
        message = f"{name} is required; install it using your preferred method"
        raise DependencyError(message)
    return path


def provisioning_prerequisites(
    runner: ProcessRunner, host: Host, source: Path
) -> tuple[str, str]:
    """Return node and npm after checking the Python and Node.js versions."""
    major, minor, _ = host.python_version()
    if (major, minor) < MINIMUM_PYTHON:
        message = "Python 3.9 or newer is required"
        raise DependencyError(message)
    node = executable(host, "node")
    npm = executable(host, "npm")
    version = run(
        runner,
        [node, "--version"],
        cwd=source,
        env=dict(host.environ()),
        timeout=PROBE_TIMEOUT,
    ).strip()
    match = re.fullmatch(r"v(\d+)\.\d+\.\d+", version)
    if not match or int(match.group(1)) < MINIMUM_NODE:
        message = "Node.js 20 or newer is required by the locked dependency graph"
        raise DependencyError(message)
    return node, npm


def _probe(
    runner: ProcessRunner,
    host: Host,
    tool: "tuple[str, int | None, bool]",
    env: Mapping[str, str],
) -> dict[str, object]:
    """Probe one tool's version, and plannotator's annotate flags."""
    path, minimum, needs_flags = tool
    version = run(
        runner, [path, "--version"], cwd=host.cwd(), env=env, timeout=PROBE_TIMEOUT
    ).strip()
    # Retain a version token only, never arbitrary CLI output.
    token = re.search(VERSION_PATTERN, version)
    ok = token is not None and (
        minimum is None or int(token.group().split(".")[0]) >= minimum
    )
    if needs_flags:
        help_text = run(
            runner,
            [path, "annotate", "--help"],
            cwd=host.cwd(),
            env=env,
            timeout=PROBE_TIMEOUT,
        )
        ok = ok and all(flag in help_text for flag in PLANNOTATOR_FLAGS)
    return {"ok": ok, "version": token.group() if token else "unknown"}


def doctor(runner: ProcessRunner, host: Host) -> dict[str, dict[str, object]]:
    """Probe help/version only; never start a browser, install, or export."""
    report: dict[str, dict[str, object]] = {}
    env = dict(host.environ())
    env["PLANNOTATOR_UPDATE_CHECK"] = "0"
    env["DRAWIO_DISABLE_UPDATE"] = "true"
    for name, minimum, needs_flags in TOOLS:
        path = host.which(name)
        if path is None:
            report[name] = {
                "ok": False,
                "reason": "not on PATH; installation is required",
            }
            continue
        try:
            report[name] = _probe(runner, host, (path, minimum, needs_flags), env)
        except DependencyError:
            report[name] = {
                "ok": False,
                "reason": "version/help capability check failed",
            }
    version = host.python_version()
    major, minor, _ = version
    report["python"] = {
        "ok": (major, minor) >= MINIMUM_PYTHON,
        "version": ".".join(str(part) for part in version),
    }
    return report
