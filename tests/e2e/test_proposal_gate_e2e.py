# ruff: noqa: CPY001, PT009, PT027, E501, D205, D400, D415, EM101, TRY003, PLR2004, S603, S101, PT018, FBT001, FBT002, FBT003, SIM117, RUF100
# mypy: disable-error-code="misc,attr-defined,call-overload,no-any-return,var-annotated,arg-type,index"
"""End-to-end command scenarios for the proposal benchmark gate."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
GATE = REPO / "opencode/skills/coding-benchmark/scripts/proposal_gate.py"


class ProposalGateCommandTests(unittest.TestCase):
    """Run the proposal gate as a child process over real files."""

    def setUp(self) -> None:
        """Create run-owned candidate and baseline directories."""
        self.temporary = tempfile.TemporaryDirectory(prefix="proposal-e2e-")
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
        (self.root / "spec.json").write_text(
            json.dumps({"benchmark_id": "proposal-e2e", "proposal_sessions": ["p"]}),
            encoding="utf-8",
        )
        (self.root / "probe-config.json").write_text(
            json.dumps(
                {
                    "schema": "benchmark-probe-config/v1",
                    "benchmark_id": "proposal-e2e",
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
        (self.root / "proposal.json").write_text(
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

    def command(self, output: Path) -> subprocess.CompletedProcess[str]:
        """Run the proposal gate CLI."""
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(GATE),
                "--proposal",
                str(self.root / "proposal.json"),
                "--candidate",
                str(self.candidate),
                "--baseline",
                str(self.baseline),
                "--output",
                str(output),
                "--gate",
                f"{sys.executable} -B -c 'raise SystemExit(0)'",
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def test_accept_positive(self) -> None:
        """Scenario: benchmark/proposal-gate/e2e/positive"""
        output = self.root / "decision"
        result = self.command(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("decision: allow", result.stdout)
        decision = json.loads((output / "decision.json").read_text())
        self.assertEqual(decision["schema"], "benchmark-decision/v1")
        self.assertEqual(decision["integration"], "allow")
        self.assertTrue((output / "report.md").is_file())

    def test_reject_negative(self) -> None:
        """Scenario: benchmark/proposal-gate/e2e/negative"""
        (self.candidate / "probe.py").write_text(
            "raise SystemExit(1)\n", encoding="utf-8"
        )
        (self.baseline / "probe.py").write_text(
            "raise SystemExit(0)\n", encoding="utf-8"
        )
        output = self.root / "decision-negative"
        result = self.command(output)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("decision: block", result.stdout)
        decision = json.loads((output / "decision.json").read_text())
        self.assertEqual(decision["benchmark_verdict"], "REJECT")
        self.assertEqual(decision["integration"], "block")


if __name__ == "__main__":
    unittest.main()
