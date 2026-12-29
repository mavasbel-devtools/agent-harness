# ruff: noqa: CPY001, PT009, PT027, E501, D205, D400, D415, EM101, TRY003, PLR2004, S603, S101, PT018, FBT001, FBT002, FBT003, SIM117, RUF100
# mypy: disable-error-code="misc,attr-defined,call-overload,no-any-return,var-annotated,arg-type,index"
"""Unit scenarios for the proposal benchmark gate."""

from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "opencode/skills/coding-benchmark/scripts/proposal_gate.py"
spec = importlib.util.spec_from_file_location("unit_proposal_gate", SCRIPT)
assert spec is not None and spec.loader is not None
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def result(
    code: int, stdout: str = "", stderr: str = ""
) -> subprocess.CompletedProcess[str]:
    """Return one completed subprocess result."""
    return subprocess.CompletedProcess(["cmd"], code, stdout, stderr)


class ProposalGateUnitTests(unittest.TestCase):
    """Unit coverage for proposal validation, orchestration and decisions."""

    def setUp(self) -> None:
        """Create one run-owned temporary directory."""
        self.temporary = tempfile.TemporaryDirectory(prefix="proposal-unit-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.candidate = self.root / "candidate"
        self.baseline = self.root / "baseline"
        self.candidate.mkdir()
        self.baseline.mkdir()
        self.config = self.root / "probe-config.json"
        self.config.write_text(
            json.dumps(
                {
                    "schema": "benchmark-probe-config/v1",
                    "benchmark_id": "proposal-unit",
                    "proposal_sessions": ["p"],
                    "cases": [],
                }
            ),
            encoding="utf-8",
        )
        self.spec = self.root / "spec.json"
        self.spec.write_text(
            json.dumps({"benchmark_id": "proposal-unit", "proposal_sessions": ["p"]}),
            encoding="utf-8",
        )

    def proposal(self, **overrides: object) -> dict[str, object]:
        """Return one valid contract-probe proposal object."""
        value: dict[str, object] = {
            "schema": "benchmark-proposal/v1",
            "proposal_id": "P1",
            "class": "improve",
            "lane": "contract-probe",
            "proposal_sessions": ["p"],
            "target_artifacts": ["a.py"],
            "probe_config": "probe-config.json",
            "spec": "spec.json",
        }
        value.update(overrides)
        return value

    def write_proposal(self, name: str, value: dict[str, object]) -> Path:
        """Write one proposal document."""
        path = self.root / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def test_read_text_list_and_resolve(self) -> None:
        """Scenario: benchmark/proposal-gate/unit/positive"""
        valid = self.root / "valid.json"
        valid.write_text('{"a": 1}', encoding="utf-8")
        self.assertEqual(gate.read_json(valid, "valid"), {"a": 1})
        self.assertEqual(gate.text_list(["a", "b"], "items"), ["a", "b"])
        self.assertEqual(gate.resolve(self.root, "/abs/x", "x"), Path("/abs/x"))
        self.assertEqual(gate.resolve(self.root, "a/b", "x"), self.root / "a/b")

    def test_read_text_list_and_resolve_refusals(self) -> None:
        """Scenario: benchmark/proposal-gate/unit/negative"""
        bad = self.root / "bad.json"
        bad.write_text("not-json", encoding="utf-8")
        array = self.root / "array.json"
        array.write_text("[]", encoding="utf-8")
        for path, label in (
            (self.root / "missing.json", "proposal"),
            (bad, "proposal"),
            (array, "proposal"),
        ):
            with self.assertRaises(gate.Refusal):
                gate.read_json(path, label)
        for item in (None, "x", ["ok", ""], ["ok", 1], [""]):
            with self.assertRaises(gate.Refusal):
                gate.text_list(item, "items")
        for candidate in (None, "", 3):
            with self.assertRaises(gate.Refusal):
                gate.resolve(self.root, candidate, "path")

    def test_load_proposal_valid_lanes(self) -> None:
        """Scenario: benchmark/proposal-gate/unit/positive"""
        contract = gate.load_proposal(
            self.write_proposal("contract.json", self.proposal())
        )
        self.assertEqual(contract["lane"], "contract-probe")
        self.assertEqual(
            contract["probe_config"], self.root.resolve() / "probe-config.json"
        )
        direct = gate.load_proposal(
            self.write_proposal(
                "direct.json",
                self.proposal(
                    lane="direct",
                    proposal_sessions=[],
                    direct_reason="docs only",
                ),
            )
        )
        self.assertEqual(direct["lane"], "direct")
        blocked = gate.load_proposal(
            self.write_proposal("decision.json", self.proposal(lane="decision-point"))
        )
        self.assertEqual(blocked["lane"], "decision-point")

    def test_load_proposal_refusals(self) -> None:
        """Scenario: benchmark/proposal-gate/unit/negative"""
        cases = [
            self.proposal(schema="other"),
            self.proposal(proposal_id="../x"),
            self.proposal(proposal_id=1),
            self.proposal(**{"class": "other"}),
            self.proposal(lane="other"),
            self.proposal(lane="decision-point", proposal_sessions=[]),
            self.proposal(proposal_sessions=[""]),
            self.proposal(target_artifacts=[]),
            self.proposal(lane="direct", proposal_sessions=[], direct_reason=" "),
            self.proposal(probe_config="missing.json"),
            self.proposal(spec="missing.json"),
            self.proposal(probe_config=3),
        ]
        for index, value in enumerate(cases):
            with self.subTest(index=index):
                path = self.write_proposal(f"bad-{index}.json", value)
                with self.assertRaises(gate.Refusal):
                    gate.load_proposal(path)
        empty_spec = self.root / "empty-spec.json"
        empty_spec.write_text("{}", encoding="utf-8")
        overlapping = self.write_proposal(
            "overlap.json", self.proposal(spec=str(empty_spec))
        )
        loaded = gate.load_proposal(overlapping)
        output = self.root / "refuse-empty-spec"
        output.mkdir()
        with self.assertRaises(gate.Refusal):
            gate.prepare_probe(loaded, output)

    def test_prepare_probe(self) -> None:
        """Scenario: benchmark/proposal-gate/unit/positive"""
        proposal = gate.load_proposal(
            self.write_proposal("contract.json", self.proposal())
        )
        proposal["proposal_sessions"] = ["p", "q"]
        self.spec.write_text(
            json.dumps(
                {"benchmark_id": "proposal-unit", "proposal_sessions": ["p", "q"]}
            ),
            encoding="utf-8",
        )
        self.config.write_text(
            json.dumps(
                {
                    "schema": "benchmark-probe-config/v1",
                    "benchmark_id": "proposal-unit",
                    "proposal_sessions": [],
                }
            ),
            encoding="utf-8",
        )
        output = self.root / "out"
        output.mkdir()
        config, path = gate.prepare_probe(proposal, output)
        self.assertEqual(config["proposal_sessions"], ["p", "q"])
        self.assertEqual(path, output / "probe-config.json")
        self.assertEqual(json.loads(path.read_text())["proposal_sessions"], ["p", "q"])

    def test_prepare_probe_refusals(self) -> None:
        """Scenario: benchmark/proposal-gate/unit/negative"""
        output = self.root / "out-refuse"
        output.mkdir()
        proposal = gate.load_proposal(
            self.write_proposal("contract.json", self.proposal())
        )
        variants = [
            {"schema": "wrong"},
            {"schema": "benchmark-probe-config/v1"},
            {
                "schema": "benchmark-probe-config/v1",
                "benchmark_id": "proposal-unit",
                "proposal_sessions": ["different"],
            },
        ]
        for index, value in enumerate(variants):
            self.config.write_text(json.dumps(value), encoding="utf-8")
            with self.subTest(index=index), self.assertRaises(gate.Refusal):
                gate.prepare_probe(proposal, output)
        self.config.write_text(
            json.dumps(
                {
                    "schema": "benchmark-probe-config/v1",
                    "benchmark_id": "proposal-unit",
                    "proposal_sessions": ["p"],
                }
            ),
            encoding="utf-8",
        )
        self.spec.write_text(
            json.dumps({"benchmark_id": "proposal-unit", "proposal_sessions": []}),
            encoding="utf-8",
        )
        with self.assertRaises(gate.Refusal):
            gate.prepare_probe(proposal, output)
        self.spec.write_text(
            json.dumps({"benchmark_id": "other", "proposal_sessions": ["p"]}),
            encoding="utf-8",
        )
        with self.assertRaises(gate.Refusal):
            gate.prepare_probe(proposal, output)
        self.spec.write_text(
            json.dumps({"benchmark_id": "proposal-unit", "proposal_sessions": ["p"]}),
            encoding="utf-8",
        )
        self.config.write_text(
            json.dumps(
                {
                    "schema": "benchmark-probe-config/v1",
                    "benchmark_id": "proposal-unit",
                    "proposal_sessions": ["p"],
                }
            ),
            encoding="utf-8",
        )
        existing = self.root / "out-existing"
        existing.mkdir()
        (existing / "probe-config.json").write_text("x", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            gate.prepare_probe(proposal, existing)

    def test_run_benchmark_lane_paths(self) -> None:
        """Scenario: benchmark/proposal-gate/unit/positive"""
        proposal = gate.load_proposal(
            self.write_proposal("contract.json", self.proposal())
        )
        proposal["candidate"] = self.candidate
        proposal["baseline"] = self.baseline
        output = self.root / "lane-ok"
        output.mkdir()
        self.config.write_text(
            json.dumps(
                {
                    "schema": "benchmark-probe-config/v1",
                    "benchmark_id": "proposal-unit",
                    "proposal_sessions": ["p"],
                }
            ),
            encoding="utf-8",
        )
        self.spec.write_text(
            json.dumps({"benchmark_id": "proposal-unit", "proposal_sessions": ["p"]}),
            encoding="utf-8",
        )

        def success(_name: str, argv: list[str]) -> subprocess.CompletedProcess[str]:
            if (
                argv[0] == str(output / "probe-config.json")
                or _name == "build_probes.py"
            ):
                return result(0)
            if _name == "run_probe_benchmark.py":
                (output / "evidence").mkdir()
                return result(0)
            payload = Path(argv[argv.index("--json") + 1])
            payload.write_text(
                json.dumps({"verdict": "ACCEPT", "reasons": ["one"]}),
                encoding="utf-8",
            )
            return result(0)

        with patch.object(gate, "call_script", success):
            verdict, reasons = gate.run_benchmark_lane(proposal, output, 5.0)
        self.assertEqual((verdict, reasons), ("ACCEPT", ["one"]))

        output2 = self.root / "lane-ok-2"
        output2.mkdir()

        def non_list_script(
            name: str, argv: list[str]
        ) -> subprocess.CompletedProcess[str]:
            if name == "build_probes.py":
                return result(0)
            if name == "run_probe_benchmark.py":
                (output2 / "evidence").mkdir(exist_ok=True)
                return result(0)
            payload = Path(argv[argv.index("--json") + 1])
            payload.write_text(
                json.dumps({"verdict": "ACCEPT", "reasons": 1}), encoding="utf-8"
            )
            return result(0)

        with patch.object(gate, "call_script", non_list_script):
            verdict, reasons = gate.run_benchmark_lane(proposal, output2, 5.0)
        self.assertEqual((verdict, reasons), ("ACCEPT", []))

    def test_run_benchmark_lane_refusals(self) -> None:
        """Scenario: benchmark/proposal-gate/unit/negative"""
        proposal = gate.load_proposal(
            self.write_proposal("contract.json", self.proposal())
        )
        proposal["candidate"] = self.candidate
        proposal["baseline"] = self.baseline

        def case(
            script: str,
            code: int,
            payload: object = None,
            make_evidence: bool = True,
        ) -> tuple[str, list[str]]:
            output = self.root / f"lane-{len(list(self.root.glob('lane-*')))}"
            output.mkdir()

            def fake(chosen: str, argv: list[str]) -> subprocess.CompletedProcess[str]:
                if chosen == "build_probes.py":
                    return result(
                        code if script == "build" else 0, stderr="build error"
                    )
                if chosen == "run_probe_benchmark.py":
                    if script != "run" or make_evidence:
                        (output / "evidence").mkdir(exist_ok=True)
                    return result(code if script == "run" else 0, stderr="run error")
                if payload is not None:
                    Path(argv[argv.index("--json") + 1]).write_text(
                        json.dumps(payload), encoding="utf-8"
                    )
                return result(code if script == "score" else 0, stderr="score error")

            with patch.object(gate, "call_script", fake):
                return gate.run_benchmark_lane(proposal, output, 5.0)

        self.assertEqual(case("build", 2)[0], "BLOCKED")
        self.assertEqual(case("run", 2, make_evidence=False)[0], "BLOCKED")
        self.assertEqual(case("score", 2)[0], "BLOCKED")
        self.assertEqual(case("none", 0, {"verdict": "WHAT"})[0], "BLOCKED")
        verdict, reasons = case("none", 0, {"verdict": "REJECT", "reasons": ["bad"]})
        self.assertEqual((verdict, reasons), ("REJECT", ["bad"]))

    def test_run_gate_variants(self) -> None:
        """Scenario: benchmark/proposal-gate/unit/negative"""
        ok = gate.run_gate(f"{sys.executable} -B -c 'print(1)'", 5.0)
        self.assertTrue(ok["ok"])
        self.assertEqual(ok["exit_code"], 0)
        self.assertIn("1", str(ok["output"]))
        failed = gate.run_gate(f"{sys.executable} -B -c 'raise SystemExit(3)'", 5.0)
        self.assertFalse(failed["ok"])
        self.assertEqual(failed["exit_code"], 3)
        missing = gate.run_gate("/no/such/command", 5.0)
        self.assertEqual(missing["exit_code"], 127)
        timed = gate.run_gate(
            f"{sys.executable} -B -c 'import time;time.sleep(1)'", 0.05
        )
        self.assertEqual(timed["exit_code"], 124)
        self.assertEqual(timed["output"], "timeout")

    def test_run_decisions(self) -> None:
        """Scenario: benchmark/proposal-gate/unit/positive"""
        direct = self.write_proposal(
            "direct.json",
            self.proposal(
                lane="direct", proposal_sessions=[], direct_reason="docs only"
            ),
        )
        output = self.root / "decision-direct"
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = gate.run(
                [
                    "--proposal",
                    str(direct),
                    "--candidate",
                    str(self.candidate),
                    "--baseline",
                    str(self.baseline),
                    "--output",
                    str(output),
                    "--gate",
                    f"{sys.executable} -B -c 'print(1)'",
                ]
            )
        self.assertEqual(code, 0)
        self.assertIn("decision: allow", stream.getvalue())
        decision = json.loads((output / "decision.json").read_text())
        self.assertEqual(decision["integration"], "allow")
        self.assertEqual(decision["benchmark_verdict"], "DIRECT")
        contract = self.write_proposal("contract.json", self.proposal())
        for index, (verdict, expect) in enumerate((("ACCEPT", 0), ("REJECT", 1))):
            target = self.root / f"decision-contract-{index}"
            with patch.object(gate, "run_benchmark_lane", return_value=(verdict, [])):
                code = gate.run(
                    [
                        "--proposal",
                        str(contract),
                        "--candidate",
                        str(self.candidate),
                        "--baseline",
                        str(self.baseline),
                        "--output",
                        str(target),
                        "--gate",
                        f"{sys.executable} -B -c 'print(1)'",
                    ]
                )
            self.assertEqual(code, expect)

    def test_run_refusals_and_blocks(self) -> None:
        """Scenario: benchmark/proposal-gate/unit/negative"""
        direct = self.write_proposal(
            "direct.json",
            self.proposal(
                lane="direct", proposal_sessions=[], direct_reason="docs only"
            ),
        )
        base = [
            "--proposal",
            str(direct),
            "--candidate",
            str(self.candidate),
            "--baseline",
            str(self.baseline),
            "--gate",
            f"{sys.executable} -B -c 'print(1)'",
        ]

        def invoke(extra: list[str], output: Path) -> tuple[int, str]:
            stream = io.StringIO()
            with redirect_stderr(stream):
                code = gate.run([*base, "--output", str(output), *extra])
            return code, stream.getvalue()

        code, err = invoke([], self.root / "existing")
        self.assertEqual(code, 0)
        self.assertNotIn("error", err)
        code, err = invoke([], self.root / "existing")
        self.assertEqual(code, 2)
        self.assertIn("already exists", err)
        code, _ = invoke(["--timeout", "0"], self.root / "bad-time")
        self.assertEqual(code, 2)
        bad = self.write_proposal("bad.json", {"schema": "bad"})
        code = gate.run(
            [
                "--proposal",
                str(bad),
                "--candidate",
                str(self.candidate),
                "--baseline",
                str(self.baseline),
                "--output",
                str(self.root / "bad-proposal"),
                "--gate",
                "true",
            ]
        )
        self.assertEqual(code, 2)
        missing_candidate = direct
        proposal = json.loads(missing_candidate.read_text())
        stream = io.StringIO()
        with redirect_stderr(stream):
            code = gate.run(
                [
                    "--proposal",
                    str(missing_candidate),
                    "--candidate",
                    str(self.root / "missing"),
                    "--baseline",
                    str(self.baseline),
                    "--output",
                    str(self.root / "missing-candidate"),
                    "--gate",
                    "true",
                ]
            )
        self.assertEqual(code, 2)
        empty_gate = io.StringIO()
        with redirect_stderr(empty_gate):
            with self.assertRaises(SystemExit):
                gate.run(
                    [
                        "--proposal",
                        str(missing_candidate),
                        "--candidate",
                        str(self.candidate),
                        "--baseline",
                        str(self.baseline),
                        "--output",
                        str(self.root / "none"),
                    ]
                )
        blank = self.root / "blank.json"
        blank.write_text(json.dumps(proposal), encoding="utf-8")
        code = gate.run(
            [
                "--proposal",
                str(blank),
                "--candidate",
                str(self.candidate),
                "--baseline",
                str(self.baseline),
                "--output",
                str(self.root / "blank-gate"),
                "--gate",
                "   ",
            ]
        )
        self.assertEqual(code, 2)
        failing = self.root / "failing-gate"
        code = gate.run(
            [
                "--proposal",
                str(direct),
                "--candidate",
                str(self.candidate),
                "--baseline",
                str(self.baseline),
                "--output",
                str(failing),
                "--gate",
                f"{sys.executable} -B -c 'raise SystemExit(1)'",
            ]
        )
        self.assertEqual(code, 1)
        decision = json.loads((failing / "decision.json").read_text())
        self.assertEqual(decision["integration"], "block")
        for index, lane in enumerate(("decision-point", "workspace-replay")):
            blocked = self.write_proposal(f"{lane}.json", self.proposal(lane=lane))
            target = self.root / f"blocked-{index}"
            code = gate.run(
                [
                    "--proposal",
                    str(blocked),
                    "--candidate",
                    str(self.candidate),
                    "--baseline",
                    str(self.baseline),
                    "--output",
                    str(target),
                    "--gate",
                    "true",
                ]
            )
            self.assertEqual(code, 1)
            decision = json.loads((target / "decision.json").read_text())
            self.assertEqual(decision["benchmark_verdict"], "BLOCKED")
        nested = self.root / "missing-parent" / "decision.json"
        with self.assertRaises(gate.Refusal):
            gate.write_json(nested, {})

    def test_main_entrypoint(self) -> None:
        """Scenario: benchmark/proposal-gate/unit/positive"""
        with patch.object(gate, "run", return_value=0):
            self.assertEqual(gate.main(), 0)

    def test_survivor_killing_validation_directions(self) -> None:
        """Every string and list comparison rejects both order directions."""
        cases = [
            self.proposal(schema="aaa"),
            self.proposal(lane="workspace-replay", proposal_sessions=[]),
        ]
        for index, value in enumerate(cases):
            path = self.write_proposal(f"direction-{index}.json", value)
            with self.subTest(index=index), self.assertRaises(gate.Refusal):
                gate.load_proposal(path)
        direct = gate.load_proposal(
            self.write_proposal(
                "direct-clean.json",
                self.proposal(
                    lane="direct", proposal_sessions=[], direct_reason="docs only"
                ),
            )
        )
        self.assertIsInstance(direct["probe_config"], str)
        contract = gate.load_proposal(
            self.write_proposal("contract-clean.json", self.proposal())
        )
        self.assertIsInstance(contract["probe_config"], Path)

    def test_survivor_killing_prepare_probe_directions(self) -> None:
        """Config and spec comparisons reject reversed and non-interned values."""
        proposal = gate.load_proposal(
            self.write_proposal("contract-long.json", self.proposal())
        )
        valid_spec = json.dumps(
            {"benchmark_id": "proposal-unit", "proposal_sessions": ["p"]}
        )
        configs: list[dict[str, object]] = [
            {
                "schema": name,
                "benchmark_id": "proposal-unit",
                "proposal_sessions": ["p"],
            }
            for name in ("aaa", "wrong", "zzz")
        ]
        configs.append(
            {
                "schema": "benchmark-probe-config/v1",
                "benchmark_id": "proposal-unit",
                "proposal_sessions": ["z"],
            }
        )
        configs.append(
            {
                "schema": "benchmark-probe-config/v1",
                "benchmark_id": 123,
                "proposal_sessions": ["p"],
            }
        )
        for index, value in enumerate(configs):
            output = self.root / f"prepare-long-{index}"
            output.mkdir()
            self.config.write_text(json.dumps(value), encoding="utf-8")
            self.spec.write_text(
                json.dumps(
                    {
                        "benchmark_id": 123
                        if value.get("benchmark_id") == 123
                        else "proposal-unit",
                        "proposal_sessions": ["p"],
                    }
                ),
                encoding="utf-8",
            )
            with self.subTest(index=index), self.assertRaises(gate.Refusal):
                gate.prepare_probe(proposal, output)
        output = self.root / "prepare-long-spec"
        output.mkdir()
        self.config.write_text(
            json.dumps(
                {
                    "schema": "benchmark-probe-config/v1",
                    "benchmark_id": "proposal-unit",
                    "proposal_sessions": ["p"],
                }
            ),
            encoding="utf-8",
        )
        self.spec.write_text(
            json.dumps({"benchmark_id": "zzz", "proposal_sessions": ["p"]}),
            encoding="utf-8",
        )
        with self.assertRaises(gate.Refusal):
            gate.prepare_probe(proposal, output)
        self.spec.write_text(valid_spec, encoding="utf-8")
        self.config.write_text(
            json.dumps(
                {
                    "schema": "benchmark-probe-config/v1",
                    "benchmark_id": "proposal-unit",
                    "proposal_sessions": [],
                }
            ),
            encoding="utf-8",
        )
        ok_output = self.root / "prepare-long-ok"
        ok_output.mkdir()
        config, path = gate.prepare_probe(proposal, ok_output)
        self.assertEqual(
            path.read_text(encoding="utf-8"),
            json.dumps(config, indent=2, sort_keys=True) + "\n",
        )

    def test_survivor_killing_lane_failures_and_truncation(self) -> None:
        """Each lane failure reports its own prefix and exactly the last 2000 chars."""
        proposal = gate.load_proposal(
            self.write_proposal("lane-contract.json", self.proposal())
        )
        proposal["candidate"] = self.candidate
        proposal["baseline"] = self.baseline
        long = "".join(f"{index:05d}" for index in range(1000))
        tail = long[-2000:]

        def run_case(
            fail_script: str, code: int, payload: object = None
        ) -> tuple[str, list[str]]:
            output = self.root / f"survive-{len(list(self.root.glob('survive-*')))}"
            output.mkdir()

            def fake(script: str, argv: list[str]) -> subprocess.CompletedProcess[str]:
                if script == "build_probes.py":
                    if fail_script == "build":
                        return result(code, stderr=long)
                    return result(0)
                if script == "run_probe_benchmark.py":
                    if fail_script == "run":
                        return result(code, stderr=long)
                    (output / "evidence").mkdir(exist_ok=True)
                    return result(0)
                if payload is not None:
                    Path(argv[argv.index("--json") + 1]).write_text(
                        json.dumps(payload), encoding="utf-8"
                    )
                if fail_script == "score":
                    return result(code, stderr=long)
                return result(0)

            with patch.object(gate, "call_script", fake):
                return gate.run_benchmark_lane(proposal, output, 5.0)

        for code in (2, -1):
            verdict, reasons = run_case("build", code)
            self.assertEqual(verdict, "BLOCKED")
            self.assertEqual(reasons, [f"build_probes failed: {tail}"])
        verdict, reasons = run_case("run", 2)
        self.assertEqual(
            (verdict, reasons), ("BLOCKED", [f"run_probe_benchmark failed: {tail}"])
        )
        verdict, reasons = run_case("score", 1)
        self.assertEqual(
            (verdict, reasons), ("BLOCKED", [f"score_probe_benchmark failed: {tail}"])
        )
        verdict, reasons = run_case("score", -1, {"verdict": "ACCEPT", "reasons": []})
        self.assertEqual(verdict, "BLOCKED")
        self.assertTrue(reasons[0].startswith("score_probe_benchmark failed: "))
        verdict, reasons = run_case("score", 1, {"verdict": "ACCEPT", "reasons": []})
        self.assertEqual(verdict, "BLOCKED")
        self.assertTrue(reasons[0].startswith("score_probe_benchmark failed: "))

    def test_survivor_killing_call_script_and_json_format(self) -> None:
        """Sibling calls capture text output and JSON files keep the fixed format."""
        completed = result(0)
        with patch.object(gate.subprocess, "run", return_value=completed) as run:
            self.assertIs(gate.call_script("build_probes.py", ["--a"]), completed)
        kwargs = run.call_args.kwargs
        self.assertIs(kwargs["capture_output"], True)
        self.assertIs(kwargs["text"], True)
        self.assertIs(kwargs["check"], False)
        target = self.root / "formatted-decision.json"
        gate.write_json(target, {"b": 1, "a": {"d": 2, "c": 3}})
        self.assertEqual(
            target.read_text(encoding="utf-8"),
            json.dumps({"b": 1, "a": {"d": 2, "c": 3}}, indent=2, sort_keys=True)
            + "\n",
        )

    def test_survivor_killing_run_gate_edges(self) -> None:
        """Gate outcomes cover timeout, missing command, OSError, signal and truncation."""
        timed = gate.run_gate(
            f"{sys.executable} -B -c 'import time;time.sleep(1)'", 0.05
        )
        self.assertIs(timed["ok"], False)
        missing = gate.run_gate("/no/such/command", 5.0)
        self.assertIs(missing["ok"], False)
        long = "".join(f"{index:05d}" for index in range(1000))
        with patch.object(gate.subprocess, "run", side_effect=OSError(long)):
            failed = gate.run_gate("cmd", 5.0)
        self.assertIs(failed["ok"], False)
        self.assertEqual(failed["output"], long[-2000:])
        script = self.root / "long-output.py"
        script.write_text(f"print({long!r})\n", encoding="utf-8")
        printed = gate.run_gate(f"{sys.executable} -B {script}", 5.0)
        self.assertIs(printed["ok"], True)
        self.assertEqual(printed["output"], (long + "\n")[-2000:])
        signalled = gate.run_gate(
            f"{sys.executable} -B -c 'import os,signal;os.kill(os.getpid(),signal.SIGKILL)'",
            5.0,
        )
        self.assertIs(signalled["ok"], False)

    def test_survivor_killing_cli_flags_and_timeout(self) -> None:
        """Required flags, timeout bounds and the default timeout are enforced."""
        direct = self.write_proposal(
            "direct-cli.json",
            self.proposal(
                lane="direct", proposal_sessions=[], direct_reason="docs only"
            ),
        )
        full = [
            "--proposal",
            str(direct),
            "--candidate",
            str(self.candidate),
            "--baseline",
            str(self.baseline),
            "--output",
            str(self.root / "cli-default"),
            "--gate",
            "true",
        ]
        for flag in ("--proposal", "--candidate", "--baseline", "--output", "--gate"):
            values = list(full)
            index = values.index(flag)
            del values[index : index + 2]
            with self.subTest(flag=flag), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    gate.run(values)
        seen: list[float] = []

        def fake_gate(command: str, timeout: float) -> dict[str, object]:
            seen.append(timeout)
            return {"command": command, "ok": True, "exit_code": 0, "output": ""}

        def with_output(path: Path, extra: list[str]) -> list[str]:
            return [*full[:7], str(path), *full[8:], *extra]

        with patch.object(gate, "run_gate", fake_gate):
            self.assertEqual(gate.run(with_output(self.root / "cli-default-2", [])), 0)
        self.assertEqual(seen, [900.0])
        allowed = self.root / "cli-timeout-one"
        with patch.object(gate, "run_gate", fake_gate):
            self.assertEqual(gate.run(with_output(allowed, ["--timeout", "1"])), 0)
        negative = self.root / "cli-timeout-negative"
        code = gate.run(with_output(negative, ["--timeout", "-1"]))
        self.assertEqual(code, 2)

    def test_survivor_killing_output_directory_modes(self) -> None:
        """Nested output parents are created and an existing directory is never reused."""
        direct = self.write_proposal(
            "direct-dir.json",
            self.proposal(
                lane="direct", proposal_sessions=[], direct_reason="docs only"
            ),
        )
        nested = self.root / "missing" / "deep" / "out"
        args = [
            "--proposal",
            str(direct),
            "--candidate",
            str(self.candidate),
            "--baseline",
            str(self.baseline),
            "--output",
            str(nested),
            "--gate",
            "true",
        ]
        gate.run(args)
        self.assertTrue((nested / "decision.json").is_file())
        existing = self.root / "existing-dir"
        existing.mkdir()
        existing_args = [*args[:7], str(existing), *args[8:]]
        with patch.object(Path, "exists", return_value=False):
            with self.assertRaises(FileExistsError):
                gate.run(existing_args)

    def test_survivor_killing_main_forwarding_and_guard(self) -> None:
        """Main forwards argv unchanged and the guard compares the name by equality."""
        seen: list[list[str]] = []

        def record(argv: list[str]) -> int:
            seen.append(argv)
            return 7

        with (
            patch.object(gate, "run", side_effect=record),
            patch.object(sys, "argv", ["prog", "--proposal", "x"]),
        ):
            self.assertEqual(gate.main(), 7)
        self.assertEqual(seen, [["--proposal", "x"]])
        source = SCRIPT.read_text(encoding="utf-8")
        namespace = {"__name__": "A", "__file__": str(SCRIPT)}
        with patch.object(sys, "argv", ["prog"]), redirect_stderr(io.StringIO()):
            exec(compile(source, str(SCRIPT), "exec"), namespace)  # noqa: S102
            dynamic = {
                "__name__": bytearray(b"__main__").decode("utf-8"),
                "__file__": str(SCRIPT),
            }
            with self.assertRaises(SystemExit):
                exec(compile(source, str(SCRIPT), "exec"), dynamic)  # noqa: S102


if __name__ == "__main__":
    unittest.main()
