# ruff: noqa: CPY001, PT009, PT027
# No copyright-header policy exists; PT009 and PT027 ask for pytest idioms, but
# this project uses unittest (pyproject.toml per-file-ignores notes).
"""The service delegates each port method; the ports declare the design."""

from __future__ import annotations

import inspect
from typing import cast

from tests.fakes.workflow_agents_fixtures import (
    CONFIG,
    LOCK,
    STATE,
    Case,
    Folder,
    transaction,
)
from tools.workflow_agents import ports
from tools.workflow_agents.errors import ConfigError, PendingTransaction
from tools.workflow_agents.service import WorkflowConfigService
from tools.workflow_agents.state import render_state


def parameters(method: object) -> list[tuple[str, str]]:
    """Return each parameter's name and kind name."""
    # inspect.signature is typed for callables; every argument here is a method.
    found = inspect.signature(method).parameters  # type: ignore[arg-type]
    return [(name, value.kind.name) for name, value in found.items()]


class ServiceTests(Case):
    """Each use case runs over the service's filesystem and probe."""

    def test_each_use_case_runs_over_the_ports(self) -> None:
        """apply, check, restore and their preflights use the fake folder."""
        folder = Folder()
        service: ports.WorkflowConfigUseCases = WorkflowConfigService(
            folder.fs, folder.probe
        )
        self.assertEqual(
            service.check(CONFIG, STATE, ["d"], drawio_enabled=True), "preflight passed"
        )
        self.assertFalse(folder.has(CONFIG))
        with self.assertRaisesRegex(
            ConfigError, "^--drawio-enabled requires --drawio-command$"
        ):
            service.check(CONFIG, STATE, None, drawio_enabled=True)
        self.assertEqual(
            service.apply(CONFIG, STATE, ["d"], drawio_enabled=True), "applied"
        )
        self.assertIn('"disabled": false', folder.text(CONFIG))
        self.assertEqual(folder.probe.calls, [("own_pid",)])
        self.assertEqual(
            service.check_restore(CONFIG, STATE), "restore preflight passed"
        )
        self.assertEqual(service.restore(CONFIG, STATE), "restored")
        self.assertFalse(folder.has(STATE))
        with self.assertRaisesRegex(ConfigError, "^release requires"):
            service.release_absent_builtins(CONFIG, STATE)
        self.assertEqual(
            service.recover(CONFIG, STATE), "no pending configuration transaction"
        )
        self.assertFalse(folder.has(LOCK))
        folder.put(CONFIG, "{}")
        folder.put(STATE, render_state(transaction()))
        with self.assertRaises(PendingTransaction):
            service.apply(CONFIG, STATE, None, drawio_enabled=False)
        self.assertEqual(
            service.recover(CONFIG, STATE), "recovered pending apply transaction"
        )


class PortDeclarationTests(Case):
    """The ports have the methods and parameters of the architecture tree."""

    def test_inbound_port_methods(self) -> None:
        """The six use cases; drawio_enabled is keyword-only."""
        with_drawio = [
            ("self", "POSITIONAL_OR_KEYWORD"),
            ("config", "POSITIONAL_OR_KEYWORD"),
            ("state", "POSITIONAL_OR_KEYWORD"),
            ("drawio_command", "POSITIONAL_OR_KEYWORD"),
            ("drawio_enabled", "KEYWORD_ONLY"),
        ]
        plain = with_drawio[:3]
        port = ports.WorkflowConfigUseCases
        for method, expected in (
            (port.check, with_drawio),
            (port.apply, with_drawio),
            (port.check_restore, plain),
            (port.restore, plain),
            (port.release_absent_builtins, plain),
            (port.recover, plain),
        ):
            with self.subTest(method=method.__name__):
                self.assertEqual(parameters(method), expected)
                self.assertEqual(
                    parameters(
                        cast("object", getattr(WorkflowConfigService, method.__name__))
                    ),
                    expected,
                )

    def test_outbound_port_methods(self) -> None:
        """LockOwnerProbe and HeldOwner declare their three and two methods."""
        self.assertEqual(
            parameters(ports.LockOwnerProbe.own_pid),
            [("self", "POSITIONAL_OR_KEYWORD")],
        )
        self.assertEqual(
            parameters(ports.LockOwnerProbe.hold),
            [("self", "POSITIONAL_OR_KEYWORD"), ("owner", "POSITIONAL_OR_KEYWORD")],
        )
        self.assertEqual(
            parameters(ports.LockOwnerProbe.process_exists),
            [("self", "POSITIONAL_OR_KEYWORD"), ("pid", "POSITIONAL_OR_KEYWORD")],
        )
        self.assertEqual(
            parameters(ports.HeldOwner.read), [("self", "POSITIONAL_OR_KEYWORD")]
        )
        self.assertEqual(
            parameters(ports.HeldOwner.inode), [("self", "POSITIONAL_OR_KEYWORD")]
        )
