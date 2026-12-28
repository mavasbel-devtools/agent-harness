# ruff: noqa: CPY001, PT009, PT027, E501, D205, D400, D415, EM101, TRY003, PLR2004, S603, S101, PT018, FBT001, FBT002, FBT003, SIM117, ISC004, RUF100
# mypy: disable-error-code="misc,attr-defined,call-overload,no-any-return,var-annotated,arg-type,index"
# mypy: disable-error-code="misc,attr-defined,call-overload,no-any-return"
"""Component scenarios for the contract-probe benchmark lane."""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "opencode/skills/coding-benchmark/scripts"
ADAPTER = ROOT / "opencode/skills/coding-benchmark/adapters/contract_probe.py"


def load_module(name: str, filename: str) -> object:
    """Load one script as a module."""
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_probes = load_module("component_probe_build", "build_probes.py")
run_probe = load_module("component_probe_run", "run_probe_benchmark.py")
score_probe = load_module("component_probe_score", "score_probe_benchmark.py")


class ProbeComponentTests(unittest.TestCase):
    """Use cases over real temporary files and the real contract-probe adapter."""

    def setUp(self) -> None:
        """Create a run-owned temporary directory."""
        self.temporary = tempfile.TemporaryDirectory(prefix="probe-component-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.candidate = self.root / "candidate"
        self.baseline = self.root / "baseline"
        self.candidate.mkdir()
        self.baseline.mkdir()
        self.write_arm(self.candidate, 0)
        self.write_arm(self.baseline, 1)
        self.spec = self.root / "spec.json"
        self.spec.write_text(
            json.dumps({"benchmark_id": "probe-component", "proposal_sessions": ["p"]}),
            encoding="utf-8",
        )

    def write_arm(self, directory: Path, status: int) -> None:
        """Write one arm script with a chosen exit status."""
        (directory / "probe.py").write_text(
            f"raise SystemExit({status})\n", encoding="utf-8"
        )

    def config(self) -> dict[str, object]:
        """Return one probe configuration."""
        return {
            "schema": "benchmark-probe-config/v1",
            "benchmark_id": "probe-component",
            "proposal_sessions": ["p"],
            "cases": [
                {
                    "id": "case-0001",
                    "title": "exit status",
                    "source_session": "",
                    "input": {
                        "files_b64": {},
                        "command": ["python3", "-B", "{arm}/probe.py"],
                        "sqlite_queries": {},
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

    def build_pack(self) -> Path:
        """Build one frozen probe pack."""
        config = self.root / "config.json"
        config.write_text(json.dumps(self.config()), encoding="utf-8")
        pack = self.root / "pack"
        self.assertEqual(
            build_probes.run(["--config", str(config), "--output", str(pack)]), 0
        )
        return pack

    def run_and_score(
        self, pack: Path, name: str, timeout: str | None = None, run_code: int = 0
    ) -> tuple[str, int]:
        """Run and score one probe pack."""
        evidence = self.root / f"evidence-{name}"
        argv = [
            "--spec",
            str(self.spec),
            "--case-pack",
            str(pack),
            "--candidate",
            str(self.candidate),
            "--baseline",
            str(self.baseline),
            "--adapter",
            f"python3 -B {ADAPTER}",
            "--output",
            str(evidence),
        ]
        if timeout is not None:
            argv.extend(["--timeout", timeout])
        self.assertEqual(run_probe.run(argv), run_code)
        report = self.root / f"report-{name}.md"
        payload = self.root / f"report-{name}.json"
        self.assertEqual(
            score_probe.run(
                [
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
                ]
            ),
            0,
        )
        return str(json.loads(payload.read_text())["verdict"]), 0

    def test_accept_positive(self) -> None:  # noqa: D205, D209
        """Scenario: benchmark/probe-build/component/positive
        Scenario: benchmark/probe-adapter/component/positive
        Scenario: benchmark/probe-run/component/positive
        Scenario: benchmark/probe-score/component/positive
        """
        verdict, _ = self.run_and_score(self.build_pack(), "accept")
        self.assertEqual(verdict, "ACCEPT")

    def test_reject_negative(self) -> None:  # noqa: D205, D209
        """Scenario: benchmark/probe-build/component/negative
        Scenario: benchmark/probe-adapter/component/negative
        Scenario: benchmark/probe-run/component/negative
        Scenario: benchmark/probe-score/component/negative
        """
        self.write_arm(self.candidate, 1)
        self.write_arm(self.baseline, 0)
        verdict, _ = self.run_and_score(self.build_pack(), "reject")
        self.assertEqual(verdict, "REJECT")

    def test_oracle_sentinel_not_visible(self) -> None:  # noqa: D205, D209
        """Scenario: benchmark/probe-build/component/negative
        Scenario: benchmark/probe-adapter/component/negative
        Scenario: benchmark/probe-run/component/negative
        Scenario: benchmark/probe-score/component/negative
        """
        pack = self.build_pack()
        oracle = json.loads((pack / "oracles.json").read_text())
        self.assertIn("observation_equals", json.dumps(oracle))
        visible = (pack / "cases.jsonl").read_text()
        self.assertNotIn("observation_equals", visible)
        self.assertNotIn("oracle", visible)

    def test_adapter_timeout_blocks(self) -> None:  # noqa: D205, D209
        """Scenario: benchmark/probe-build/component/negative
        Scenario: benchmark/probe-adapter/component/negative
        Scenario: benchmark/probe-run/component/negative
        Scenario: benchmark/probe-score/component/negative
        """
        config = self.config()
        config["cases"][0]["input"]["command"] = [
            "python3",
            "-B",
            "-c",
            "import time;time.sleep(1)",
        ]
        path = self.root / "slow.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        pack = self.root / "slow-pack"
        self.assertEqual(
            build_probes.run(["--config", str(path), "--output", str(pack)]), 0
        )
        verdict, _ = self.run_and_score(pack, "timeout", timeout="0.05", run_code=1)
        self.assertEqual(verdict, "BLOCKED")


if __name__ == "__main__":
    unittest.main()
