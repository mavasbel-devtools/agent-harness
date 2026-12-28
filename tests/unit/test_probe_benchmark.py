# ruff: noqa: CPY001, PT009, PT027, E501, D400, D415, EM101, TRY003, PLR2004, S603, S101, PT018, FBT001, FBT002, FBT003, SIM117, ISC004, RUF100
# mypy: disable-error-code="misc,attr-defined,call-overload,no-any-return,var-annotated,arg-type,index"
# mypy: disable-error-code="misc,attr-defined,call-overload,no-any-return"
"""Unit tests for the contract-probe benchmark builder, adapter, runner and scorer."""

from __future__ import annotations

import base64
import importlib.util
import io
import json
import sqlite3
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "opencode/skills/coding-benchmark/scripts"
ADAPTERS = ROOT / "opencode/skills/coding-benchmark/adapters"


def load_module(name: str, path: Path) -> object:
    """Load one benchmark module without package imports."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_probes = load_module("unit_build_probes", SCRIPTS / "build_probes.py")
contract_probe = load_module("unit_contract_probe", ADAPTERS / "contract_probe.py")
run_probe = load_module("unit_run_probe", SCRIPTS / "run_probe_benchmark.py")
score_probe = load_module("unit_score_probe", SCRIPTS / "score_probe_benchmark.py")


class BuildProbesUnitTests(unittest.TestCase):
    """Validation and exclusive output of build_probes.py."""

    def test_safe_relative_and_check_validation(self) -> None:
        """Scenario: benchmark/probe-build/unit/positive"""
        self.assertEqual(build_probes.safe_relative("a/b.txt"), "a/b.txt")
        for bad in ("", "/x", "a/../b", "a//b", ".", 3):
            with self.assertRaises(build_probes.Refusal):
                build_probes.safe_relative(bad)
        check = {"kind": "observation_equals", "path": "exit_code", "equals": 0}
        self.assertEqual(build_probes.validate_check(check), check)
        self.assertEqual(
            build_probes.validate_check(
                {"kind": "observation_contains_all", "path": "stdout", "values": ["x"]}
            )["kind"],
            "observation_contains_all",
        )

    def test_check_and_config_refusals(self) -> None:
        """Scenario: benchmark/probe-build/unit/negative"""
        for bad in (
            None,
            {"kind": "nope", "path": "x"},
            {"kind": "observation_equals", "path": ""},
            {"kind": "observation_equals", "path": "x"},
            {"kind": "observation_contains_all", "path": "x", "values": []},
            {"kind": "observation_contains_all", "path": "x", "values": [1]},
        ):
            with self.assertRaises(build_probes.Refusal):
                build_probes.validate_check(bad)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "config.json"
            for text in (
                "{bad",
                "[]",
                '{"schema":"bad"}',
                '{"schema":"benchmark-probe-config/v1"}',
                '{"schema":"benchmark-probe-config/v1","benchmark_id":"b","proposal_sessions":"x","cases":[1]}',
                '{"schema":"benchmark-probe-config/v1","benchmark_id":"b","cases":[]}',
            ):
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(build_probes.Refusal):
                    build_probes.load_config(path)
            base = {
                "schema": "benchmark-probe-config/v1",
                "benchmark_id": "b",
                "proposal_sessions": ["p"],
                "cases": [
                    {
                        "id": "c1",
                        "source_session": "",
                        "input": {
                            "files_b64": {},
                            "command": ["true"],
                            "sqlite_queries": {},
                        },
                        "oracle": {
                            "checks": [
                                {"kind": "observation_equals", "path": "x", "equals": 1}
                            ]
                        },
                    }
                ],
            }
            path.write_text(json.dumps(base), encoding="utf-8")
            self.assertEqual(build_probes.load_config(path)["benchmark_id"], "b")

    def test_input_refusals(self) -> None:
        """Scenario: benchmark/probe-build/unit/negative"""
        for bad in (
            None,
            {},
            {"files_b64": [], "command": ["x"]},
            {"files_b64": {"../x": "YQ=="}, "command": ["x"]},
            {"files_b64": {"x": 3}, "command": ["x"]},
            {"files_b64": {}, "command": []},
            {"files_b64": {}, "command": [""]},
            {"files_b64": {}, "command": ["x"], "sqlite_queries": []},
            {"files_b64": {}, "command": ["x"], "sqlite_queries": {"q": 1}},
            {
                "files_b64": {},
                "command": ["x"],
                "sqlite_queries": {"q": {"file": "../a", "sql": "s"}},
            },
            {
                "files_b64": {},
                "command": ["x"],
                "sqlite_queries": {"q": {"file": "a", "sql": ""}},
            },
        ):
            with self.assertRaises(build_probes.Refusal):
                build_probes.validate_input(bad)

    def test_load_config_case_refusals(self) -> None:
        """Scenario: benchmark/probe-build/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "c.json"
            base_case = {
                "id": "c1",
                "input": {"files_b64": {}, "command": ["x"]},
                "oracle": {
                    "checks": [{"kind": "observation_equals", "path": "x", "equals": 1}]
                },
            }
            bad_cases = (
                {"cases": [1]},
                {"cases": [{**base_case, "id": "../x"}]},
                {"cases": [base_case, base_case]},
                {"cases": [{**base_case, "source_session": 3}]},
                {"cases": [{**base_case, "source_session": "p"}]},
                {"cases": [{**base_case, "input": None}]},
                {"cases": [{**base_case, "oracle": None}]},
                {"cases": [{**base_case, "oracle": {"checks": []}}]},
            )
            for item in bad_cases:
                value = {
                    "schema": "benchmark-probe-config/v1",
                    "benchmark_id": "b",
                    "proposal_sessions": ["p"],
                    **item,
                }
                path.write_text(json.dumps(value), encoding="utf-8")
                with self.assertRaises(build_probes.Refusal):
                    build_probes.load_config(path)

    def test_write_output_and_cleanup(self) -> None:
        """Scenario: benchmark/probe-build/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = {
                "benchmark_id": "b",
                "proposal_sessions": [],
                "cases": [
                    {
                        "id": "c1",
                        "input": {"files_b64": {}, "command": ["x"]},
                        "checks": [
                            {"kind": "observation_equals", "path": "x", "equals": 1}
                        ],
                    }
                ],
            }
            out = root / "pack"
            build_probes.write_output(out, config)
            self.assertNotIn("observation_equals", (out / "cases.jsonl").read_text())
            with self.assertRaises(build_probes.Refusal):
                build_probes.write_output(out, config)
            second = root / "bad"
            original_open = Path.open
            calls = {"n": 0}

            def failing_open(self: Path, *args: object, **kwargs: object) -> object:
                calls["n"] += 1
                if calls["n"] == 2:
                    raise OSError("disk full")
                return original_open(self, *args, **kwargs)

            with patch.object(Path, "open", failing_open):
                with self.assertRaises(build_probes.Refusal):
                    build_probes.write_output(second, config)
            self.assertFalse(second.exists())

    def test_run_cli(self) -> None:
        """Scenario: benchmark/probe-build/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = {
                "schema": "benchmark-probe-config/v1",
                "benchmark_id": "b",
                "cases": [
                    {
                        "id": "c1",
                        "input": {"files_b64": {}, "command": ["true"]},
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
            path = root / "c.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            out = io.StringIO()
            with redirect_stderr(out):
                self.assertEqual(
                    build_probes.run(
                        ["--config", str(path), "--output", str(root / "p")]
                    ),
                    0,
                )
                self.assertEqual(
                    build_probes.run(
                        [
                            "--config",
                            str(root / "missing.json"),
                            "--output",
                            str(root / "q"),
                        ]
                    ),
                    2,
                )


class ContractProbeUnitTests(unittest.TestCase):
    """Direct adapter helper behavior."""

    def test_materialize_and_run_command(self) -> None:
        """Scenario: benchmark/probe-adapter/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture = root / "input.bin"
            fixture.write_bytes(base64.b64decode("aGVsbG8="))
            case = {
                "schema": "benchmark-case/v2",
                "id": "c1",
                "lane": "contract-probe",
                "timeout_seconds": 5,
                "input": {
                    "files_b64": {"a.txt": base64.b64encode(b"hello").decode()},
                    "command": [
                        "python3",
                        "-B",
                        "-c",
                        "print(open('a.txt').read() + ' {arm}')",
                    ],
                    "sqlite_queries": {},
                },
            }
            path = root / "case.json"
            path.write_text(json.dumps(case), encoding="utf-8")
            with patch.dict("os.environ", {"BENCHMARK_ARM_DIR": str(root)}):
                result = contract_probe.execute(path, root / "work")
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["observations"]["exit_code"], 0)
            self.assertIn("hello", result["observations"]["stdout"])
            self.assertTrue((root / "work" / "a.txt").exists())
            self.assertEqual(contract_probe.safe_relative("x/y"), "x/y")
            for bad in ("", "/x", "../x", 2):
                with self.assertRaises(contract_probe.Refusal):
                    contract_probe.safe_relative(bad)

    def test_adapter_refusals_and_queries(self) -> None:
        """Scenario: benchmark/probe-adapter/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for payload in (
                "{bad",
                "[]",
                '{"lane":"wrong"}',
                '{"lane":"contract-probe","input":null}',
                json.dumps(
                    {
                        "lane": "contract-probe",
                        "input": {
                            "files_b64": {},
                            "command": ["x"],
                            "timeout_seconds": 0,
                        },
                    }
                ),
            ):
                path = root / "c.json"
                path.write_text(payload, encoding="utf-8")
                with self.assertRaises(contract_probe.Refusal):
                    contract_probe.execute(path, root / "w")
            path.write_text(
                json.dumps(
                    {
                        "id": "c1",
                        "lane": "contract-probe",
                        "input": {
                            "files_b64": {"bad": "!!!"},
                            "command": ["true"],
                        },
                    }
                ),
                encoding="utf-8",
            )
            with patch.dict("os.environ", {"BENCHMARK_ARM_DIR": str(root)}):
                with self.assertRaises(contract_probe.Refusal):
                    contract_probe.execute(path, root / "w2")
            work = root / "q"
            work.mkdir()
            db = work / "x.db"
            connection = sqlite3.connect(db)
            connection.execute("create table t (v text)")
            connection.execute("insert into t values ('a')")
            connection.commit()
            connection.close()
            result = contract_probe.run_queries(
                {"rows": {"file": "x.db", "sql": "select v from t"}}, work
            )
            self.assertEqual(result, {"rows": [["a"]]})
            for bad in (
                [],
                {"q": 1},
                {"q": {"file": "/x", "sql": "s"}},
                {"q": {"file": "x.db", "sql": ""}},
            ):
                with self.assertRaises(contract_probe.Refusal):
                    contract_probe.run_queries(bad, work)
            missing = contract_probe.run_queries(
                {"q": {"file": "missing.db", "sql": "select 1"}}, work
            )
            self.assertIn("error", missing["q"])
            for bad_command in (None, [], [""]):
                with self.assertRaises(contract_probe.Refusal):
                    contract_probe.run_command(bad_command, work, str(root), 1)
            timed = contract_probe.run_command(
                ["python3", "-B", "-c", "import time;time.sleep(1)"],
                work,
                str(root),
                0.01,
            )
            self.assertTrue(timed["timeout"])

    def test_main_and_result_exclusivity(self) -> None:
        """Scenario: benchmark/probe-adapter/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            case = root / "c.json"
            case.write_text(
                json.dumps(
                    {
                        "id": "c1",
                        "lane": "contract-probe",
                        "input": {"files_b64": {}, "command": ["true"]},
                    }
                ),
                encoding="utf-8",
            )
            result = root / "r.json"
            env = {"BENCHMARK_ARM_DIR": str(root)}
            with patch.dict("os.environ", env):
                self.assertEqual(
                    contract_probe.main(
                        [
                            "--case",
                            str(case),
                            "--result",
                            str(result),
                            "--workspace",
                            str(root / "w"),
                        ]
                    ),
                    0,
                )
                result.unlink()
                self.assertEqual(
                    contract_probe.main(
                        [
                            "--case",
                            str(root / "missing.json"),
                            "--result",
                            str(result),
                            "--workspace",
                            str(root / "w"),
                        ]
                    ),
                    2,
                )
                result.write_text("x", encoding="utf-8")
                self.assertEqual(
                    contract_probe.main(
                        [
                            "--case",
                            str(case),
                            "--result",
                            str(result),
                            "--workspace",
                            str(root / "w"),
                        ]
                    ),
                    2,
                )


class ProbeRunnerUnitTests(unittest.TestCase):
    """Validation and adapter invocation of the probe runner."""

    def test_read_json_and_cases_refusals(self) -> None:
        """Scenario: benchmark/probe-run/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(run_probe.Refusal):
                run_probe.read_json(root / "missing.json")
            bad = root / "bad.json"
            bad.write_text("{bad", encoding="utf-8")
            with self.assertRaises(run_probe.Refusal):
                run_probe.read_json(bad)
            pack = root / "pack"
            pack.mkdir()
            manifest = pack / "manifest.json"
            cases = pack / "cases.jsonl"
            for mtext, ctext in (
                ("{bad", ""),
                ("[]", ""),
                ('{"schema":"bad"}', ""),
                ('{"schema":"benchmark-probe-pack/v1","case_count":0}', ""),
                ('{"schema":"benchmark-probe-pack/v1","case_count":1}', "bad\n"),
                ('{"schema":"benchmark-probe-pack/v1","case_count":1}', "[]\n"),
                (
                    '{"schema":"benchmark-probe-pack/v1","case_count":1}',
                    '{"id":"../x","lane":"contract-probe","input":{}}\n',
                ),
                (
                    '{"schema":"benchmark-probe-pack/v1","case_count":1}',
                    '{"id":"c1","lane":"wrong","input":{}}\n',
                ),
                (
                    '{"schema":"benchmark-probe-pack/v1","case_count":1}',
                    '{"id":"c1","lane":"contract-probe","input":[]}\n',
                ),
                (
                    '{"schema":"benchmark-probe-pack/v1","case_count":2}',
                    '{"id":"c1","lane":"contract-probe","input":{}}\n',
                ),
            ):
                manifest.write_text(mtext, encoding="utf-8")
                cases.write_text(ctext, encoding="utf-8")
                with self.assertRaises(run_probe.Refusal):
                    run_probe.read_cases(pack)
            manifest.write_text(
                '{"schema":"benchmark-probe-pack/v1","case_count":1,"held_out":true}',
                encoding="utf-8",
            )
            cases.write_text(
                '{"id":"c1","lane":"contract-probe","input":{"files_b64":{},"command":["true"]}}\n',
                encoding="utf-8",
            )
            self.assertEqual(run_probe.read_cases(pack)["case_count"], 1)

    def test_invoke_adapter_statuses_and_visible_only(self) -> None:
        """Scenario: benchmark/probe-run/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate = root / "cand"
            baseline = root / "base"
            candidate.mkdir()
            baseline.mkdir()
            case = {"id": "c1", "input": {"x": 1}}
            workspace = root / "ws1"
            workspace.mkdir()
            adapter = [
                "python3",
                "-B",
                "-c",
                "import json,sys,os;"
                "open(sys.argv[sys.argv.index('--result')+1],'w').write("
                "json.dumps({'case_id':'c1','status':'ok','observations':{'exit_code':0}}))",
            ]
            result = run_probe.invoke_adapter(
                adapter, case, "candidate", candidate, candidate, baseline, 5, workspace
            )
            self.assertEqual(result["status"], "ok")
            with patch.object(
                run_probe.subprocess,
                "run",
                side_effect=subprocess.TimeoutExpired("adapter", 1),
            ):
                timeout = run_probe.invoke_adapter(
                    ["adapter"],
                    case,
                    "candidate",
                    candidate,
                    candidate,
                    baseline,
                    5,
                    root / "t" / "workspace",
                )
            self.assertEqual(timeout["status"], "timeout")
            missing = run_probe.invoke_adapter(
                ["/no/such/adapter"],
                case,
                "candidate",
                candidate,
                candidate,
                baseline,
                5,
                root / "m" / "workspace",
            )
            self.assertEqual(missing["status"], "adapter-error")
            failed = run_probe.invoke_adapter(
                ["python3", "-B", "-c", "import sys;sys.exit(3)"],
                case,
                "candidate",
                candidate,
                candidate,
                baseline,
                5,
                root / "f" / "workspace",
            )
            self.assertEqual(failed["status"], "failed")
            malformed = run_probe.invoke_adapter(
                ["python3", "-B", "-c", "pass"],
                case,
                "candidate",
                candidate,
                candidate,
                baseline,
                5,
                root / "bad" / "workspace",
            )
            self.assertEqual(malformed["status"], "malformed")
            captured = root / "captured.json"
            script = root / "cap.py"
            script.write_text(
                "import json,os,sys\n"
                "a=sys.argv\n"
                "case=json.load(open(a[a.index('--case')+1]))\n"
                "json.dump({'case':case,'env':{k:v for k,v in os.environ.items() if k.startswith('BENCHMARK_')}},open(a[1],'w'))\n"
                "json.dump({'case_id':case['id'],'status':'ok','observations':{}},open(a[a.index('--result')+1],'w'))\n",
                encoding="utf-8",
            )
            run_probe.invoke_adapter(
                ["python3", "-B", str(script), str(captured)],
                {"id": "c1", "input": {"x": 1}, "expected": "SENTINEL"},
                "candidate",
                candidate,
                candidate,
                baseline,
                5,
                root / "c" / "workspace",
            )
            text = captured.read_text(encoding="utf-8")
            self.assertNotIn("expected", text)
            self.assertNotIn("SENTINEL", text)
            mismatch = run_probe.invoke_adapter(
                ["python3", "-B", str(script), str(captured)],
                {"id": "other", "input": {}},
                "candidate",
                candidate,
                candidate,
                baseline,
                5,
                root / "d" / "workspace",
            )
            self.assertEqual(mismatch["status"], "ok")

    def test_run_cli_success_and_refusals(self) -> None:
        """Scenario: benchmark/probe-run/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "spec.json"
            spec.write_text(
                '{"benchmark_id":"b","proposal_sessions":[]}', encoding="utf-8"
            )
            pack = root / "pack"
            pack.mkdir()
            (pack / "manifest.json").write_text(
                '{"schema":"benchmark-probe-pack/v1","case_count":1,"held_out":true}',
                encoding="utf-8",
            )
            (pack / "cases.jsonl").write_text(
                '{"id":"c1","lane":"contract-probe","input":{"files_b64":{},"command":["true"]}}\n',
                encoding="utf-8",
            )
            candidate = root / "cand"
            baseline = root / "base"
            candidate.mkdir()
            baseline.mkdir()
            base_argv = [
                "--spec",
                str(spec),
                "--case-pack",
                str(pack),
                "--candidate",
                str(candidate),
                "--baseline",
                str(baseline),
                "--adapter",
                "true",
            ]
            with redirect_stderr(io.StringIO()):
                self.assertEqual(
                    run_probe.run(
                        [*base_argv, "--output", str(root / "o1"), "--timeout", "0"]
                    ),
                    2,
                )
                self.assertEqual(
                    run_probe.run(
                        [*base_argv, "--output", str(root / "o2"), "--adapter", ""]
                    ),
                    2,
                )
                self.assertEqual(
                    run_probe.run(
                        [
                            "--spec",
                            str(spec),
                            "--case-pack",
                            str(pack),
                            "--candidate",
                            str(root / "missing"),
                            "--baseline",
                            str(baseline),
                            "--adapter",
                            "true",
                            "--output",
                            str(root / "o3"),
                        ]
                    ),
                    2,
                )
                self.assertEqual(
                    run_probe.run([*base_argv, "--output", str(root / "o4")]), 1
                )
            self.assertTrue((root / "o4" / "run.json").exists())
            self.assertEqual(
                run_probe.run([*base_argv, "--output", str(root / "o4")]), 2
            )

    def test_run_cli_complete_and_write_failure(self) -> None:
        """Scenario: benchmark/probe-run/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "spec.json"
            spec.write_text(
                '{"benchmark_id":"b","proposal_sessions":[]}', encoding="utf-8"
            )
            pack = root / "pack"
            pack.mkdir()
            (pack / "manifest.json").write_text(
                '{"schema":"benchmark-probe-pack/v1","case_count":1,"held_out":true}',
                encoding="utf-8",
            )
            (pack / "cases.jsonl").write_text(
                '{"id":"c1","lane":"contract-probe","input":{"files_b64":{},"command":["true"]}}\n',
                encoding="utf-8",
            )
            candidate = root / "cand"
            baseline = root / "base"
            candidate.mkdir()
            baseline.mkdir()
            adapter_script = root / "adapter.py"
            adapter_script.write_text(
                "import json,sys,argparse\n"
                "p=argparse.ArgumentParser();p.add_argument('--case');p.add_argument('--result');p.add_argument('--workspace');a=p.parse_args()\n"
                "json.dump({'case_id':'c1','status':'ok','observations':{'exit_code':0}},open(a.result,'w'))\n",
                encoding="utf-8",
            )
            argv = [
                "--spec",
                str(spec),
                "--case-pack",
                str(pack),
                "--candidate",
                str(candidate),
                "--baseline",
                str(baseline),
                "--adapter",
                f"python3 -B {adapter_script}",
            ]
            out = root / "o"
            self.assertEqual(run_probe.run([*argv, "--output", str(out)]), 0)
            self.assertTrue((out / "run.json").exists())
            original_open = Path.open

            def failing_open(self: Path, *args: object, **kwargs: object) -> object:
                if self.name == "run.json":
                    raise OSError("disk full")
                return original_open(self, *args, **kwargs)

            with (
                patch.object(Path, "open", failing_open),
                redirect_stderr(io.StringIO()),
            ):
                self.assertEqual(
                    run_probe.run([*argv, "--output", str(root / "o2")]), 2
                )
            self.assertFalse((root / "o2").exists())


class ProbeScorerUnitTests(unittest.TestCase):
    """Check evaluation and fail-closed verdicts of the probe scorer."""

    def test_check_passes_kinds_and_lookup(self) -> None:
        """Scenario: benchmark/probe-score/unit/positive"""
        obs = {"exit_code": 0, "stdout": "ok done", "rows": [["a"], ["b"]], "n": True}
        self.assertEqual(score_probe.lookup(obs, "rows"), [["a"], ["b"]])
        self.assertIsNone(score_probe.lookup(obs, "missing.path"))
        self.assertIsNone(score_probe.lookup({"x": 1}, "x.y"))
        self.assertTrue(
            score_probe.check_passes(
                obs, {"kind": "observation_equals", "path": "exit_code", "equals": 0}
            )
        )
        self.assertFalse(
            score_probe.check_passes(
                obs, {"kind": "observation_equals", "path": "n", "equals": 1}
            )
        )
        self.assertTrue(
            score_probe.check_passes(
                obs,
                {
                    "kind": "observation_contains_all",
                    "path": "stdout",
                    "values": ["ok", "done"],
                },
            )
        )
        self.assertFalse(
            score_probe.check_passes(
                obs,
                {
                    "kind": "observation_contains_all",
                    "path": "missing",
                    "values": ["x"],
                },
            )
        )
        self.assertTrue(
            score_probe.check_passes(
                obs,
                {"kind": "observation_forbidden", "path": "stdout", "values": ["bad"]},
            )
        )
        self.assertTrue(
            score_probe.check_passes(
                obs,
                {
                    "kind": "observation_forbidden",
                    "path": "rows",
                    "values": ["missing"],
                },
            )
        )
        self.assertFalse(
            score_probe.check_passes(
                obs,
                {"kind": "observation_forbidden", "path": "missing", "values": ["x"]},
            )
        )

    def test_check_refusals(self) -> None:
        """Scenario: benchmark/probe-score/unit/negative"""
        for bad in (
            None,
            {"kind": "bad", "path": "x"},
            {"kind": "observation_equals", "path": ""},
            {"kind": "observation_contains_all", "path": "x", "values": []},
            {"kind": "observation_contains_all", "path": "x", "values": [1]},
        ):
            with self.assertRaises(score_probe.Refusal):
                score_probe.check_passes({}, bad)

    def evidence(
        self,
        root: Path,
        *,
        baseline: bool,
        candidate: bool,
        held: bool = True,
        source: str = "s",
    ) -> Path:
        """Write one minimal evidence directory."""
        evidence = root / "evidence"
        evidence.mkdir()
        (evidence / "run.json").write_text(
            json.dumps(
                {"cases": [{"id": "c1", "source_session": source, "held_out": held}]}
            ),
            encoding="utf-8",
        )
        for arm, passed in (("baseline", baseline), ("candidate", candidate)):
            path = evidence / "evidence" / arm / "c1.json"
            path.parent.mkdir(parents=True)
            path.write_text(
                json.dumps(
                    {
                        "case_id": "c1",
                        "status": "ok",
                        "observations": {"exit_code": 0 if passed else 1},
                    }
                ),
                encoding="utf-8",
            )
        pack = root / "pack"
        pack.mkdir()
        (pack / "oracles.json").write_text(
            json.dumps(
                {
                    "c1": [
                        {"kind": "observation_equals", "path": "exit_code", "equals": 0}
                    ]
                }
            ),
            encoding="utf-8",
        )
        return evidence

    def test_evaluate_verdicts(self) -> None:
        """Scenario: benchmark/probe-score/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            for index, (baseline, candidate, verdict) in enumerate(
                (
                    (False, True, "ACCEPT"),
                    (True, False, "REJECT"),
                    (True, True, "INCONCLUSIVE"),
                    (False, False, "INCONCLUSIVE"),
                )
            ):
                root = Path(directory) / str(index)
                root.mkdir()
                ev = self.evidence(root, baseline=baseline, candidate=candidate)
                got = score_probe.evaluate(
                    {"proposal_sessions": ["p"]}, ev, root / "pack"
                )[0]
                self.assertEqual(got, verdict)
            root = Path(directory) / "blocked"
            root.mkdir()
            ev = self.evidence(
                root, baseline=False, candidate=True, held=False, source="p"
            )
            verdict, _, reasons = score_probe.evaluate(
                {"proposal_sessions": ["p"]}, ev, root / "pack"
            )
            self.assertEqual(verdict, "BLOCKED")
            self.assertGreaterEqual(len(reasons), 2)

    def test_evaluate_malformed_evidence_and_report(self) -> None:
        """Scenario: benchmark/probe-score/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ev = self.evidence(root, baseline=False, candidate=True)
            (ev / "evidence" / "candidate" / "c1.json").unlink()
            verdict, _, reasons = score_probe.evaluate(
                {"proposal_sessions": []}, ev, root / "pack"
            )
            self.assertEqual(verdict, "BLOCKED")
            self.assertTrue(reasons)
            (ev / "evidence" / "candidate" / "c1.json").write_text(
                "{bad", encoding="utf-8"
            )
            self.assertEqual(
                score_probe.evaluate({"proposal_sessions": []}, ev, root / "pack")[0],
                "BLOCKED",
            )
            (ev / "evidence" / "candidate" / "c1.json").write_text(
                json.dumps({"case_id": "other", "status": "ok"}), encoding="utf-8"
            )
            self.assertEqual(
                score_probe.evaluate({"proposal_sessions": []}, ev, root / "pack")[0],
                "BLOCKED",
            )
            (ev / "evidence" / "candidate" / "c1.json").write_text(
                json.dumps({"case_id": "c1", "status": "ok", "observations": {}}),
                encoding="utf-8",
            )
            pack = root / "pack"
            (pack / "oracles.json").write_text("{}", encoding="utf-8")
            self.assertEqual(
                score_probe.evaluate({"proposal_sessions": []}, ev, pack)[0], "BLOCKED"
            )
            rows = [
                {
                    "id": "c1",
                    "source_session": "s",
                    "held_out": True,
                    "baseline_passed": False,
                    "candidate_passed": True,
                }
            ]
            self.assertIn(
                "Probe benchmark report",
                score_probe.report_text("ACCEPT", rows, [], {}),
            )
            self.assertIn(
                "No blocking reasons", score_probe.report_text("ACCEPT", rows, [], {})
            )

    def test_run_and_refusals(self) -> None:
        """Scenario: benchmark/probe-score/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "spec.json"
            spec.write_text(
                '{"benchmark_id":"b","proposal_sessions":[]}', encoding="utf-8"
            )
            ev = self.evidence(root, baseline=False, candidate=True)
            pack = root / "pack"
            out = root / "report.md"
            payload = root / "report.json"
            self.assertEqual(
                score_probe.run(
                    [
                        "--spec",
                        str(spec),
                        "--case-pack",
                        str(pack),
                        "--evidence",
                        str(ev),
                        "--output",
                        str(out),
                        "--json",
                        str(payload),
                    ]
                ),
                0,
            )
            self.assertTrue(out.exists())
            with redirect_stderr(io.StringIO()):
                self.assertEqual(
                    score_probe.run(
                        [
                            "--spec",
                            str(spec),
                            "--case-pack",
                            str(pack),
                            "--evidence",
                            str(ev),
                            "--output",
                            str(out),
                            "--json",
                            str(payload),
                        ]
                    ),
                    2,
                )
                self.assertEqual(
                    score_probe.run(
                        [
                            "--spec",
                            str(spec),
                            "--case-pack",
                            str(pack),
                            "--evidence",
                            str(root / "missing"),
                            "--output",
                            str(root / "o3"),
                            "--json",
                            str(root / "j3"),
                        ]
                    ),
                    2,
                )
            original_open = Path.open
            calls = {"n": 0}

            def failing_open(self: Path, *args: object, **kwargs: object) -> object:
                calls["n"] += 1
                if calls["n"] == 2:
                    raise OSError("disk full")
                return original_open(self, *args, **kwargs)

            with (
                patch.object(Path, "open", failing_open),
                redirect_stderr(io.StringIO()),
            ):
                self.assertEqual(
                    score_probe.run(
                        [
                            "--spec",
                            str(spec),
                            "--case-pack",
                            str(pack),
                            "--evidence",
                            str(ev),
                            "--output",
                            str(root / "o4"),
                            "--json",
                            str(root / "j4"),
                        ]
                    ),
                    2,
                )
            self.assertFalse((root / "o4").exists())


if __name__ == "__main__":
    unittest.main()
