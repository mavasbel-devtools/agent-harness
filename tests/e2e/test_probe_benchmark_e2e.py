# ruff: noqa: CPY001, PT009, PT027, E501, D205, D400, D415, EM101, TRY003, PLR2004, S603, S101, PT018, FBT001, FBT002, FBT003, SIM117, ISC004, RUF100
# mypy: disable-error-code="misc,attr-defined,call-overload,no-any-return,var-annotated,arg-type,index"
# mypy: disable-error-code="misc,attr-defined,call-overload,no-any-return"
"""End-to-end command tests for the contract-probe benchmark lane."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "opencode/skills/coding-benchmark/scripts"
ADAPTER = REPO / "opencode/skills/coding-benchmark/adapters/contract_probe.py"


class ProbeCommandTests(unittest.TestCase):
    """Run build, run and score as child processes over real temporary files."""

    def setUp(self) -> None:
        """Create run-owned baseline and candidate directories."""
        self.temporary = tempfile.TemporaryDirectory(prefix="probe-e2e-")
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
            json.dumps({"benchmark_id": "probe-e2e", "proposal_sessions": []}),
            encoding="utf-8",
        )

    def command(self, script: str, *argv: str) -> subprocess.CompletedProcess[str]:
        """Run one benchmark script as a child process."""
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPTS / script), *argv],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def write_config(self, name: str) -> Path:
        """Write one probe configuration."""
        config = {
            "schema": "benchmark-probe-config/v1",
            "benchmark_id": "probe-e2e",
            "proposal_sessions": [],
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
        path = self.root / name
        path.write_text(json.dumps(config), encoding="utf-8")
        return path

    def test_accept_positive(self) -> None:  # noqa: D205, D209
        """Scenario: benchmark/probe-build/e2e/positive
        Scenario: benchmark/probe-adapter/e2e/positive
        Scenario: benchmark/probe-run/e2e/positive
        Scenario: benchmark/probe-score/e2e/positive
        """
        pack = self.root / "pack"
        build = self.command(
            "build_probes.py",
            "--config",
            str(self.write_config("config.json")),
            "--output",
            str(pack),
        )
        self.assertEqual(build.returncode, 0, build.stderr)
        evidence = self.root / "evidence"
        run = self.command(
            "run_probe_benchmark.py",
            "--spec",
            str(self.spec),
            "--case-pack",
            str(pack),
            "--candidate",
            str(self.candidate),
            "--baseline",
            str(self.baseline),
            "--adapter",
            f"{sys.executable} -B {ADAPTER}",
            "--output",
            str(evidence),
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        report = self.root / "report.md"
        payload = self.root / "report.json"
        score = self.command(
            "score_probe_benchmark.py",
            "--spec",
            str(self.spec),
            "--case-pack",
            str(pack),
            "--evidence",
            str(evidence),
            "--output",
            str(report),
            "--json",
            str(payload),
        )
        self.assertEqual(score.returncode, 0, score.stderr)
        self.assertIn("probe verdict: ACCEPT", score.stdout)
        self.assertEqual(json.loads(payload.read_text())["verdict"], "ACCEPT")

    def test_reject_negative(self) -> None:  # noqa: D205, D209
        """Scenario: benchmark/probe-build/e2e/negative
        Scenario: benchmark/probe-adapter/e2e/negative
        Scenario: benchmark/probe-run/e2e/negative
        Scenario: benchmark/probe-score/e2e/negative
        """
        (self.candidate / "probe.py").write_text(
            "raise SystemExit(1)\n", encoding="utf-8"
        )
        (self.baseline / "probe.py").write_text(
            "raise SystemExit(0)\n", encoding="utf-8"
        )
        pack = self.root / "pack2"
        self.assertEqual(
            self.command(
                "build_probes.py",
                "--config",
                str(self.write_config("config2.json")),
                "--output",
                str(pack),
            ).returncode,
            0,
        )
        evidence = self.root / "evidence2"
        self.assertEqual(
            self.command(
                "run_probe_benchmark.py",
                "--spec",
                str(self.spec),
                "--case-pack",
                str(pack),
                "--candidate",
                str(self.candidate),
                "--baseline",
                str(self.baseline),
                "--adapter",
                f"{sys.executable} -B {ADAPTER}",
                "--output",
                str(evidence),
            ).returncode,
            0,
        )
        payload = self.root / "report2.json"
        score = self.command(
            "score_probe_benchmark.py",
            "--spec",
            str(self.spec),
            "--case-pack",
            str(pack),
            "--evidence",
            str(evidence),
            "--output",
            str(self.root / "report2.md"),
            "--json",
            str(payload),
        )
        self.assertEqual(score.returncode, 0, score.stderr)
        self.assertEqual(json.loads(payload.read_text())["verdict"], "REJECT")


if __name__ == "__main__":
    unittest.main()
