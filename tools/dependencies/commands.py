# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The command line of dependency provisioning: one action, JSON on stdout."""

import argparse
import json
from pathlib import Path
from typing import TYPE_CHECKING, cast

from tools.common.ports import Console
from tools.dependencies.model import ROOT_NAME, DependencyError
from tools.dependencies.ports import DependencyUseCases

if TYPE_CHECKING:  # pragma: no mutate  equivalent: AddNot: annotation-only imports
    from collections.abc import Sequence

DESCRIPTION = (
    "Provision pinned harness dependencies without changing OpenCode configuration."
)
ACTIONS = ("provision", "check", "remove", "command", "doctor")
GENERIC = "dependency filesystem or metadata operation failed"


def _parser() -> argparse.ArgumentParser:
    """Return the parser of the action and its options."""
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("--config-dir", required=True)
    parser.add_argument("--skill-dir")
    parser.add_argument("--scratch-dir")
    return parser


def _lifecycle(
    use_cases: DependencyUseCases,
    action: str,
    config_dir: str,
    options: argparse.Namespace,
) -> object:
    """Run provision, check or remove, which need the skill directory."""
    skill_dir = cast("str | None", options.skill_dir)
    if not skill_dir:
        message = "--skill-dir is required for provision, check and remove"
        raise DependencyError(message)
    if action == "provision":
        return use_cases.provision(
            config_dir, skill_dir, cast("str | None", options.scratch_dir)
        )
    removal = {"check": use_cases.check, "remove": use_cases.remove}
    return removal[action](config_dir, skill_dir)


def _dispatch(
    use_cases: DependencyUseCases, console: Console, options: argparse.Namespace
) -> int:
    """Run the action and print its JSON result; return the exit status."""
    action = cast("str", options.action)
    config_dir = cast("str", options.config_dir)
    if action == "command":
        console.out(json.dumps(use_cases.command(config_dir)) + "\n")
        return 0
    if action == "doctor":
        report = use_cases.doctor()
        console.out(json.dumps(report, sort_keys=True) + "\n")
        return 0 if all(value["ok"] for value in report.values()) else 1
    result = _lifecycle(use_cases, action, config_dir, options)
    output = {
        "result": result,
        "dependency_dir": str(Path(config_dir) / ROOT_NAME),
        "skill_dir": cast("str", options.skill_dir),
    }
    console.out(json.dumps(output, sort_keys=True) + "\n")
    return 0


def main(
    argv: "Sequence[str] | None", use_cases: DependencyUseCases, console: Console
) -> int:
    """Parse the arguments, run one action; rejections exit 1, usage errors 2."""
    options = _parser().parse_args(argv)
    try:
        return _dispatch(use_cases, console, options)
    except (DependencyError, OSError, ValueError, KeyError, TypeError) as error:
        # OSError/JSON messages can include user data; do not print their raw details.
        message = str(error) if isinstance(error, DependencyError) else GENERIC
        console.err("dependencies: " + message + "\n")
        return 1
