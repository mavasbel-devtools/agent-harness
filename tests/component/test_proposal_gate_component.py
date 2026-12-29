# ruff: noqa: CPY001, PT009, PT027, E501, D205, D400, D415, EM101, TRY003, PLR2004, S603, S101, PT018, FBT001, FBT002, FBT003, SIM117, RUF100
# mypy: disable-error-code="misc,attr-defined,call-overload,no-any-return,var-annotated,arg-type,index"
"""Component scenarios for the proposal benchmark gate over real files."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "opencode/skills/coding-benchmark/scripts"
spec = importlib.util.spec_from_file_location(
    "component_proposal_gate", SCRIPTS / "proposal_gate.py"
)
assert spec is not None and spec.loader is not None
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class ProposalGateComponentTests(unittest.TestCase):
    """Run the proposal gate with real files and the real probe adapter."""

    def setUp(self) -> None:
        """Create run-owned candidate and baseline directories."""
        self.temporary = tempfile.TemporaryDirectory(prefix="proposal-component-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.candidate = self.root / "candidate"
        self.baseline = self.root / "baseline"
        self.candidate.mkdir()
        self.baseline.mkdir()
        (self.candidate / "probe.py").write_text(
            "raise SystemExit(0)\n", encoding="utf-8"
        )
        (self.baseline / "probe.py").write_text(
            "raise SystemExit(1)\n", encoding="utf-8"
        )
        self.spec = self.root / "spec.json"
        self.spec.write_text(
            json.dumps(
                {"benchmark_id": "proposal-component", "proposal_sessions": ["p"]}
            ),
            encoding="utf-8",
        )
        config = self.root / "probe-config.json"
        config.write_text(
            json.dumps(
                {
                    "schema": "benchmark-probe-config/v1",
                    "benchmark_id": "proposal-component",
                    "proposal_sessions": ["p"],
                    "cases": [
                        {
                            "id": "case-0001",
                            "source_session": "",
                            "input": {
                                "files_b64": {},
                                "command": ["python3", "-B", "{arm}/probe.py"],
                            },
                            "oracle": {
                                "checks": [
                                    {
                                        "kind": "observation_equals",
                                        "path": "exit_code",
                                        "equals": 0,
                                    }
                                ]
                            },
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        self.proposal = self.root / "proposal.json"
        self.proposal.write_text(
            json.dumps(
                {
                    "schema": "benchmark-proposal/v1",
                    "proposal_id": "P1",
                    "class": "improve",
                    "lane": "contract-probe",
                    "proposal_sessions": ["p"],
                    "target_artifacts": ["probe.py"],
                    "probe_config": "probe-config.json",
                    "spec": "spec.json",
                }
            ),
            encoding="utf-8",
        )

    def test_accept_positive(self) -> None:
        """Scenario: benchmark/proposal-gate/component/positive"""
        output = self.root / "decision"
        code = gate.run(
            [
                "--proposal",
                str(self.proposal),
                "--candidate",
                str(self.candidate),
                "--baseline",
                str(self.baseline),
                "--output",
                str(output),
                "--gate",
                f"{sys.executable} -B -c 'raise SystemExit(0)'",
            ]
        )
        self.assertEqual(code, 0)
        decision = json.loads((output / "decision.json").read_text())
        self.assertEqual(decision["benchmark_verdict"], "ACCEPT")
        self.assertEqual(decision["integration"], "allow")
        self.assertEqual(decision["gates"][0]["exit_code"], 0)

    def test_gate_failure_negative(self) -> None:
        """Scenario: benchmark/proposal-gate/component/negative"""
        (self.candidate / "probe.py").write_text(
            "raise SystemExit(1)\n", encoding="utf-8"
        )
        (self.baseline / "probe.py").write_text(
            "raise SystemExit(0)\n", encoding="utf-8"
        )
        output = self.root / "decision-negative"
        code = gate.run(
            [
                "--proposal",
                str(self.proposal),
                "--candidate",
                str(self.candidate),
                "--baseline",
                str(self.baseline),
                "--output",
                str(output),
                "--gate",
                f"{sys.executable} -B -c 'raise SystemExit(0)'",
            ]
        )
        self.assertEqual(code, 1)
        decision = json.loads((output / "decision.json").read_text())
        self.assertEqual(decision["benchmark_verdict"], "REJECT")
        self.assertEqual(decision["integration"], "block")


if __name__ == "__main__":
    unittest.main()
