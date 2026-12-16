# ruff: noqa: CPY001
# The repository has no copyright-header policy (pyproject.toml, CPY001 note).
"""The command line: ACTION --config PATH --state PATH [drawio options]."""

import argparse

# Imported at run time: a TYPE_CHECKING block would add an `if not` mutant
# that is equivalent.
from collections.abc import Sequence  # noqa: TC003
from pathlib import Path
from typing import cast

from tools.common.ports import Console
from tools.workflow_agents.errors import ConfigError, RecoveryError
from tools.workflow_agents.jsonc import decode
from tools.workflow_agents.ports import WorkflowConfigUseCases

ACTIONS = (
    "check",
    "check-restore",
    "apply",
    "restore",
    "release-absent-builtins",
    "recover",
)
# Actions that refuse the drawio provisioning options, with their reason.
NO_DRAWIO = {
    "release-absent-builtins": "release does not accept drawio provisioning options",
    "recover": "recovery does not accept drawio provisioning options",
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--state", required=True, type=Path)
    parser.add_argument("--drawio-command")
    parser.add_argument("--drawio-enabled", action="store_true")
    return parser


def _dispatch(  # noqa: PLR0913 - the parsed command line, one argument per option
    use_cases: WorkflowConfigUseCases,
    action: str,
    config: Path,
    state: Path,
    drawio_text: "str | None",
    *,
    drawio_enabled: bool,
) -> str:
    """Run the use case the action names and return its result text."""
    drawio_command = None if drawio_text is None else decode(drawio_text)
    if action in NO_DRAWIO and (drawio_text is not None or drawio_enabled):
        raise ConfigError(NO_DRAWIO[action])
    plain = {
        "restore": use_cases.restore,
        "check-restore": use_cases.check_restore,
        "release-absent-builtins": use_cases.release_absent_builtins,
        "recover": use_cases.recover,
    }
    if action in plain:
        return plain[action](config, state)
    provisioning = {"apply": use_cases.apply, "check": use_cases.check}
    return provisioning[action](
        config, state, drawio_command, drawio_enabled=drawio_enabled
    )


def main(
    argv: "Sequence[str] | None",
    use_cases: WorkflowConfigUseCases,
    console: Console,
) -> int:
    """Run one action; argparse exits 2 on usage errors, failures return 1."""
    args = _parser().parse_args(argv)
    try:
        result = _dispatch(
            use_cases,
            cast("str", args.action),
            cast("Path", args.config),
            cast("Path", args.state),
            cast("str | None", args.drawio_command),
            drawio_enabled=cast("bool", args.drawio_enabled),
        )
    except RecoveryError as error:
        console.err(f"workflow-config: {error}\n")
        return 1
    except (ConfigError, OSError, ValueError, TypeError) as error:
        name = type(error).__name__
        console.err(f"workflow-config: {name}: configuration operation failed safely\n")
        return 1
    console.out(f"workflow-config: {result}\n")
    return 0
