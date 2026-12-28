# ruff: noqa: CPY001, PT009, PT027, E501, D400, D415, EM101, TRY003, PLR2004, S603, S101, PT018, FBT001, FBT002, FBT003, SIM117, ISC004, RUF100, FLY002, PERF401, PLR0913, PLR0915, ARG002
# mypy: disable-error-code="misc,attr-defined,call-overload,no-any-return,var-annotated,arg-type,index"
"""Edge-case tests for the contract-probe benchmark scripts."""

from __future__ import annotations

import base64
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "opencode/skills/coding-benchmark/scripts"
ADAPTER_PATH = ROOT / "opencode/skills/coding-benchmark/adapters/contract_probe.py"


def load_module(name: str, path: Path) -> object:
    """Load one benchmark module without package imports."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_probes = load_module("edge_build_probes", SCRIPTS / "build_probes.py")
contract_probe = load_module("edge_contract_probe", ADAPTER_PATH)
run_probe = load_module("edge_run_probe", SCRIPTS / "run_probe_benchmark.py")
score_probe = load_module("edge_score_probe", SCRIPTS / "score_probe_benchmark.py")


def base_probe_config() -> dict[str, object]:
    """Return a complete valid probe configuration."""
    return {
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
                    "checks": [{"kind": "observation_equals", "path": "x", "equals": 1}]
                },
            }
        ],
    }


def write_pack(
    root: Path,
    *,
    cases: int = 1,
    count: int | None = None,
    manifest_extra: dict[str, object] | None = None,
    blank_line: bool = False,
    lane: str = "contract-probe",
) -> Path:
    """Write a syntactically valid probe pack."""
    pack = root / "pack"
    pack.mkdir(parents=True)
    manifest: dict[str, object] = {
        "schema": "benchmark-probe-pack/v1",
        "case_count": cases if count is None else count,
    }
    if manifest_extra:
        manifest.update(manifest_extra)
    (pack / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    lines = []
    if blank_line:
        lines.append("")
    for index in range(cases):
        lines.append(
            json.dumps(
                {
                    "id": f"c{index + 1}",
                    "lane": lane,
                    "input": {"files_b64": {}, "command": ["true"]},
                }
            )
        )
    (pack / "cases.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return pack


class BuildProbeHardeningTests(unittest.TestCase):
    """Validation, formatting and CLI edges for build_probes.py."""

    def test_build_validation_edges(self) -> None:
        """Scenario: benchmark/probe-build/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "config.json"
            for schema in ("a", "x", "zzz"):
                value = base_probe_config()
                value["schema"] = schema
                path.write_text(json.dumps(value), encoding="utf-8")
                with self.assertRaises(build_probes.Refusal):
                    build_probes.load_config(path)
            value = base_probe_config()
            value["schema"] = "".join(["benchmark-probe-config/", "v1"])
            path.write_text(json.dumps(value), encoding="utf-8")
            self.assertEqual(build_probes.load_config(path)["benchmark_id"], "b")
            for key, bad in (
                ("benchmark_id", ""),
                ("benchmark_id", 3),
                ("proposal_sessions", "x"),
                ("proposal_sessions", [1]),
            ):
                value = base_probe_config()
                value[key] = bad
                path.write_text(json.dumps(value), encoding="utf-8")
                with self.assertRaises(build_probes.Refusal):
                    build_probes.load_config(path)
            value = base_probe_config()
            value["cases"][0]["source_session"] = "other"
            path.write_text(json.dumps(value), encoding="utf-8")
            self.assertEqual(len(build_probes.load_config(path)["cases"]), 1)
            value["cases"][0]["oracle"]["checks"] = [
                {"kind": "observation_forbidden", "path": "x", "values": ["bad"]}
            ]
            path.write_text(json.dumps(value), encoding="utf-8")
            self.assertEqual(len(build_probes.load_config(path)["cases"]), 1)

    def test_build_input_and_check_edges(self) -> None:
        """Scenario: benchmark/probe-build/unit/positive"""
        check = {"kind": "observation_forbidden", "path": "x", "values": ["bad"]}
        self.assertEqual(build_probes.validate_check(check), check)
        with self.assertRaises(build_probes.Refusal):
            build_probes.validate_check({**check, "path": ""})
        valid = {
            "files_b64": {},
            "command": ["true"],
            "sqlite_queries": {"q": {"file": "a.db", "sql": "select 1"}},
        }
        self.assertEqual(build_probes.validate_input(valid), valid)
        for bad in (
            {
                "files_b64": {},
                "command": ["true"],
                "sqlite_queries": {"q": {"file": "a", "sql": 3}},
            },
            {"files_b64": {}, "command": [3]},
            {"files_b64": {"x": None}, "command": ["true"]},
        ):
            with self.assertRaises(build_probes.Refusal):
                build_probes.validate_input(bad)
        with self.assertRaises(build_probes.Refusal):
            build_probes.safe_relative(3)

    def test_build_output_exact_text_and_cli(self) -> None:
        """Scenario: benchmark/probe-build/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "config.json"
            value = base_probe_config()
            path.write_text(json.dumps(value), encoding="utf-8")
            config = build_probes.load_config(path)
            out = root / "nested" / "deeper" / "pack"
            build_probes.write_output(out, config)
            case = config["cases"][0]
            visible = {
                "schema": "benchmark-case/v2",
                "id": case["id"],
                "lane": "contract-probe",
                "input": case["input"],
            }
            self.assertEqual(
                (out / "cases.jsonl").read_text(encoding="utf-8"),
                json.dumps(visible, sort_keys=True) + "\n",
            )
            oracles = {case["id"]: case["checks"]}
            self.assertEqual(
                (out / "oracles.json").read_text(encoding="utf-8"),
                json.dumps(oracles, indent=2, sort_keys=True) + "\n",
            )
            manifest = {
                "schema": "benchmark-probe-pack/v1",
                "benchmark_id": "b",
                "case_count": 1,
                "case_ids": ["c1"],
                "proposal_sessions": ["p"],
                "held_out": True,
            }
            self.assertEqual(
                (out / "manifest.json").read_text(encoding="utf-8"),
                json.dumps(manifest, indent=2, sort_keys=True) + "\n",
            )
            existing = root / "existing"
            existing.mkdir()
            original_exists = Path.exists

            def fake_exists(self: Path) -> bool:
                if self == existing:
                    return False
                return original_exists(self)

            with patch.object(Path, "exists", fake_exists):
                with self.assertRaises(build_probes.Refusal):
                    build_probes.write_output(existing, config)
            with redirect_stderr(io.StringIO()):
                for argv in (["--output", str(root / "x")], ["--config", str(path)]):
                    with self.assertRaises(SystemExit):
                        build_probes.run(argv)
            final = root / "cli-pack"
            with patch.object(
                sys,
                "argv",
                ["build_probes.py", "--config", str(path), "--output", str(final)],
            ):
                self.assertEqual(build_probes.main(), 0)
            child_pack = root / "child-pack"
            completed = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS / "build_probes.py"),
                    "--config",
                    str(path),
                    "--output",
                    str(child_pack),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 0)
            self.assertIn("probe cases: 1", completed.stdout)


class AdapterHardeningTests(unittest.TestCase):
    """Adapter edge behavior and exclusive output."""

    def test_adapter_materialize_queries_and_timeouts(self) -> None:
        """Scenario: benchmark/probe-adapter/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            work = root / "work"
            work.mkdir()
            nested = {
                "d/a.txt": base64.b64encode(b"a").decode(),
                "d/b.txt": base64.b64encode(b"b").decode(),
            }
            contract_probe.materialize(nested, work)
            self.assertTrue((work / "d" / "b.txt").exists())
            db = work / "x.db"
            connection = __import__("sqlite3").connect(db)
            connection.execute("create table t (v text)")
            connection.execute("insert into t values ('a')")
            connection.commit()
            connection.close()
            results = contract_probe.run_queries(
                {
                    "missing": {"file": "none.db", "sql": "select 1"},
                    "ok": {"file": "x.db", "sql": "select v from t"},
                },
                work,
            )
            self.assertIn("error", results["missing"])
            self.assertEqual(results["ok"], [["a"]])
            case = {
                "id": "c1",
                "lane": "contract-probe",
                "input": {"files_b64": {}, "command": ["true"]},
            }
            case_path = root / "case.json"
            for bad_timeout in (0, -1, True):
                case_path.write_text(
                    json.dumps({**case, "timeout_seconds": bad_timeout}),
                    encoding="utf-8",
                )
                with patch.dict("os.environ", {"BENCHMARK_ARM_DIR": str(root)}):
                    with self.assertRaises(contract_probe.Refusal):
                        contract_probe.execute(case_path, root / "t" / str(bad_timeout))
            case_path.write_text(json.dumps(case), encoding="utf-8")
            deep = root / "deep" / "nested" / "workspace"
            with (
                patch.dict("os.environ", {"BENCHMARK_ARM_DIR": str(root)}),
                patch.object(
                    contract_probe.subprocess,
                    "run",
                    return_value=subprocess.CompletedProcess([], 0, "", ""),
                ) as run_mock,
            ):
                result = contract_probe.execute(case_path, deep)
                self.assertEqual(result["status"], "ok")
                self.assertEqual(run_mock.call_args.kwargs["timeout"], 30.0)
                contract_probe.execute(case_path, deep)
            wrong_lane = {**case, "lane": "wrong"}
            case_path.write_text(json.dumps(wrong_lane), encoding="utf-8")
            with patch.dict("os.environ", {"BENCHMARK_ARM_DIR": str(root)}):
                with self.assertRaises(contract_probe.Refusal):
                    contract_probe.execute(case_path, root / "wire")
            long_output = contract_probe.run_command(
                [sys.executable, "-B", "-c", "print('x' * 2100)"],
                work,
                str(root),
                5,
            )
            self.assertEqual(len(long_output["stdout"]), 2000)

    def test_adapter_output_format_required_args_and_child(self) -> None:
        """Scenario: benchmark/probe-adapter/unit/positive"""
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
            result = root / "result.json"
            workspace = root / "work"
            env = {"BENCHMARK_ARM_DIR": str(root)}
            with (
                patch.dict(os.environ, env),
                patch.object(
                    contract_probe.subprocess,
                    "run",
                    return_value=subprocess.CompletedProcess([], 0, "", ""),
                ),
            ):
                self.assertEqual(
                    contract_probe.main(
                        [
                            "--case",
                            str(case),
                            "--result",
                            str(result),
                            "--workspace",
                            str(workspace),
                        ]
                    ),
                    0,
                )
            parsed = json.loads(result.read_text(encoding="utf-8"))
            self.assertEqual(
                result.read_text(encoding="utf-8"),
                json.dumps(parsed, indent=2, sort_keys=True) + "\n",
            )
            argv = [
                "--case",
                str(case),
                "--result",
                str(root / "missing.json"),
                "--workspace",
                str(root / "other"),
            ]
            with redirect_stderr(io.StringIO()):
                for index in range(0, len(argv), 2):
                    with self.assertRaises(SystemExit):
                        contract_probe.main(argv[:index] + argv[index + 2 :])
            child_result = root / "child.json"
            child_env = dict(os.environ, **env)
            completed = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(ADAPTER_PATH),
                    "--case",
                    str(case),
                    "--result",
                    str(child_result),
                    "--workspace",
                    str(root / "child-work"),
                ],
                env=child_env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 0)


class RunProbeHardeningTests(unittest.TestCase):
    """Runner validation, formatting and CLI edges."""

    def test_run_manifest_cases_edges(self) -> None:
        """Scenario: benchmark/probe-run/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pack = write_pack(root, cases=2)
            self.assertEqual(run_probe.read_cases(pack)["case_count"], 2)
            many = root / "many"
            many.mkdir()
            write_pack(many, cases=300)
            self.assertEqual(run_probe.read_cases(many / "pack")["case_count"], 300)
            over = root / "over"
            over.mkdir()
            write_pack(over, cases=2, count=1)
            with self.assertRaises(run_probe.Refusal):
                run_probe.read_cases(over / "pack")
            blank = root / "blank"
            blank.mkdir()
            write_pack(blank, cases=1, blank_line=True)
            self.assertEqual(run_probe.read_cases(blank / "pack")["case_count"], 1)
            for name, schema, lane in (
                ("schema-x", "x", "contract-probe"),
                ("schema-zzz", "zzz", "contract-probe"),
                ("lane", "benchmark-probe-pack/v1", "a"),
            ):
                folder = root / name
                folder.mkdir()
                manifest = {
                    "schema": schema,
                    "case_count": 1,
                    "held_out": True,
                }
                (folder / "manifest.json").write_text(
                    json.dumps(manifest), encoding="utf-8"
                )
                (folder / "cases.jsonl").write_text(
                    json.dumps(
                        {
                            "id": "c1",
                            "lane": lane,
                            "input": {"files_b64": {}, "command": ["true"]},
                        }
                    )
                    + "\n",
                    encoding="utf-8",
                )
                with self.assertRaises(run_probe.Refusal):
                    run_probe.read_cases(folder)
            dynamic = root / "dynamic"
            dynamic.mkdir()
            (dynamic / "manifest.json").write_text(
                json.dumps(
                    {
                        "schema": "".join(["benchmark-probe-pack/", "v1"]),
                        "case_count": 1,
                    }
                ),
                encoding="utf-8",
            )
            (dynamic / "cases.jsonl").write_text(
                '{"id":"c1","lane":"contract-probe","input":{}}\n',
                encoding="utf-8",
            )
            self.assertEqual(run_probe.read_cases(dynamic)["case_count"], 1)

    def test_run_invoke_edges(self) -> None:
        """Scenario: benchmark/probe-run/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate = root / "cand"
            baseline = root / "base"
            candidate.mkdir()
            baseline.mkdir()
            case = {"id": "c1", "input": {"x": 1}, "expected": "HIDDEN"}
            workspace = root / "same" / "w1"
            with patch.object(
                run_probe.subprocess,
                "run",
                return_value=subprocess.CompletedProcess([], 0, "", ""),
            ) as run_mock:
                first = run_probe.invoke_adapter(
                    ["adapter"],
                    case,
                    "baseline",
                    baseline,
                    candidate,
                    baseline,
                    5,
                    workspace,
                )
                second = run_probe.invoke_adapter(
                    ["adapter"],
                    case,
                    "baseline",
                    baseline,
                    candidate,
                    baseline,
                    5,
                    root / "same" / "w2",
                )
            self.assertEqual(first["status"], "malformed")
            self.assertEqual(second["status"], "malformed")
            kwargs = run_mock.call_args.kwargs
            self.assertEqual(kwargs["timeout"], 10.0)
            self.assertTrue(kwargs["text"])
            self.assertTrue(kwargs["capture_output"])
            self.assertFalse(kwargs["check"])
            visible = root / "same" / "visible-case.json"
            expected = {
                "schema": "benchmark-case/v2",
                "id": "c1",
                "lane": "contract-probe",
                "input": {"x": 1},
                "timeout_seconds": 5,
            }
            self.assertEqual(
                visible.read_text(encoding="utf-8"),
                json.dumps(expected, sort_keys=True),
            )
            failed = run_probe.invoke_adapter(
                [
                    sys.executable,
                    "-B",
                    "-c",
                    "import sys;sys.stderr.write('e' * 2100);sys.exit(3)",
                ],
                case,
                "candidate",
                candidate,
                candidate,
                baseline,
                5,
                root / "long" / "workspace",
            )
            self.assertEqual(failed["status"], "failed")
            self.assertEqual(len(failed["error"]), 2000)
            malformed = root / "malformed.py"
            malformed.write_text(
                "import sys\n"
                "a=sys.argv\n"
                "open(a[a.index('--result')+1],'w').write('{bad')\n",
                encoding="utf-8",
            )
            bad_json = run_probe.invoke_adapter(
                [sys.executable, "-B", str(malformed)],
                case,
                "candidate",
                candidate,
                candidate,
                baseline,
                5,
                root / "badjson" / "workspace",
            )
            self.assertEqual(bad_json["status"], "malformed")
            not_dict = root / "list.py"
            not_dict.write_text(
                "import sys\n"
                "a=sys.argv\n"
                "open(a[a.index('--result')+1],'w').write('[]')\n",
                encoding="utf-8",
            )
            bad_shape = run_probe.invoke_adapter(
                [sys.executable, "-B", str(not_dict)],
                case,
                "candidate",
                candidate,
                candidate,
                baseline,
                5,
                root / "badshape" / "workspace",
            )
            self.assertEqual(bad_shape["status"], "malformed")

    def test_run_cli_edges_formatting_and_counts(self) -> None:
        """Scenario: benchmark/probe-run/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "spec.json"
            spec.write_text(
                '{"benchmark_id":"b","proposal_sessions":[]}', encoding="utf-8"
            )
            pack = write_pack(root, cases=1)
            candidate = root / "cand"
            baseline = root / "base"
            candidate.mkdir()
            baseline.mkdir()
            adapter = root / "two.py"
            adapter.write_text(
                "import json,sys,argparse\n"
                "p=argparse.ArgumentParser();p.add_argument('--case');p.add_argument('--result');p.add_argument('--workspace');a=p.parse_args()\n"
                "case=json.load(open(a.case))\n"
                "json.dump({'case_id':case['id'],'status':'ok','observations':{'exit_code':0}},open(a.result,'w'))\n",
                encoding="utf-8",
            )
            out = root / "out"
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
                f"{sys.executable} -B {adapter}",
            ]
            with (
                patch.object(
                    run_probe,
                    "invoke_adapter",
                    return_value={"case_id": "c1", "status": "ok"},
                ) as invoke_mock,
            ):
                self.assertEqual(run_probe.run([*argv, "--output", str(out)]), 0)
            self.assertEqual(invoke_mock.call_args.args[6], 30.0)
            payload = json.loads((out / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(
                (out / "run.json").read_text(encoding="utf-8"),
                json.dumps(payload, indent=2, sort_keys=True) + "\n",
            )
            self.assertEqual(
                (out / "evidence" / "baseline" / "c1.json").read_text(encoding="utf-8"),
                json.dumps(payload["statuses"][0], indent=2, sort_keys=True) + "\n",
            )
            two = root / "two"
            write_pack(two, cases=2)
            result = run_probe.run(
                [
                    "--spec",
                    str(spec),
                    "--case-pack",
                    str(two / "pack"),
                    "--candidate",
                    str(candidate),
                    "--baseline",
                    str(baseline),
                    "--adapter",
                    f"{sys.executable} -B {adapter}",
                    "--output",
                    str(root / "out2"),
                ]
            )
            self.assertEqual(result, 0)
            no_held = root / "noheld"
            write_pack(no_held, cases=1)
            folder = no_held / "pack" / "manifest.json"
            manifest = json.loads(folder.read_text(encoding="utf-8"))
            self.assertNotIn("held_out", manifest)
            run_probe.run(
                [
                    "--spec",
                    str(spec),
                    "--case-pack",
                    str(no_held / "pack"),
                    "--candidate",
                    str(candidate),
                    "--baseline",
                    str(baseline),
                    "--adapter",
                    f"{sys.executable} -B {adapter}",
                    "--output",
                    str(root / "out3"),
                ]
            )
            record = json.loads(
                (root / "out3" / "run.json").read_text(encoding="utf-8")
            )
            self.assertIs(record["cases"][0]["held_out"], False)
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(
                    run_probe.run(
                        [*argv, "--output", str(root / "out4"), "--adapter", "true"]
                    ),
                    1,
                )
            self.assertIn("probe run: 0/2 ok", output.getvalue())
            with redirect_stdout(io.StringIO()) as output:
                run_probe.run(
                    [
                        "--spec",
                        str(spec),
                        "--case-pack",
                        str(pack),
                        "--candidate",
                        str(candidate),
                        "--baseline",
                        str(baseline),
                        "--adapter",
                        f"{sys.executable} -B {adapter}",
                        "--output",
                        str(root / "out5"),
                    ]
                )
            self.assertIn("probe run: 2/2 ok", output.getvalue())
            with redirect_stderr(io.StringIO()):
                self.assertEqual(
                    run_probe.run(
                        [*argv, "--output", str(root / "neg"), "--timeout", "-1"]
                    ),
                    2,
                )
                for index in range(0, len(argv), 2):
                    with self.assertRaises(SystemExit):
                        run_probe.run(argv[:index] + argv[index + 2 :])
            final = root / "final"
            with patch.object(
                sys,
                "argv",
                ["run_probe_benchmark.py", *argv, "--output", str(final)],
            ):
                self.assertEqual(run_probe.main(), 0)
            child = root / "child"
            completed = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS / "run_probe_benchmark.py"),
                    *argv,
                    "--output",
                    str(child),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 0)
            self.assertIn("probe run: 2/2 ok", completed.stdout)


class ScoreProbeHardeningTests(unittest.TestCase):
    """Scorer edge behavior, fail-closed paths and CLI edges."""

    def test_score_checks_and_malformed_evaluate(self) -> None:
        """Scenario: benchmark/probe-score/unit/negative"""
        obs = {"n": 1, "s": "ok"}
        self.assertFalse(
            score_probe.check_passes(
                obs, {"kind": "observation_equals", "path": "n", "equals": 0}
            )
        )
        self.assertFalse(
            score_probe.check_passes(
                obs, {"kind": "observation_equals", "path": "n", "equals": 2}
            )
        )
        dynamic_kind = "".join(["observation_", "contains_all"])
        self.assertTrue(
            score_probe.check_passes(
                obs, {"kind": dynamic_kind, "path": "s", "values": ["o"]}
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            evidence = root / "ev"
            evidence.mkdir()
            (evidence / "run.json").write_text('{"cases": 5}', encoding="utf-8")
            pack = root / "pack"
            pack.mkdir()
            (pack / "oracles.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(score_probe.Refusal):
                score_probe.evaluate({"proposal_sessions": []}, evidence, pack)
            (evidence / "run.json").write_text("[]", encoding="utf-8")
            with self.assertRaises(score_probe.Refusal):
                score_probe.evaluate({"proposal_sessions": []}, evidence, pack)
            run = {
                "cases": [
                    {
                        "id": "c1",
                        "source_session": "s",
                        "held_out": False,
                    }
                ]
            }
            (evidence / "run.json").write_text(json.dumps(run), encoding="utf-8")
            (pack / "oracles.json").write_text('{"c1": []}', encoding="utf-8")
            verdict, rows, reasons = score_probe.evaluate(
                {"proposal_sessions": []}, evidence, pack
            )
            self.assertEqual(verdict, "BLOCKED")
            self.assertTrue(any("not held out" in item for item in reasons))
            self.assertTrue(any("missing oracle checks" in item for item in reasons))
            self.assertIs(rows[0]["held_out"], False)
            self.assertIs(rows[0]["baseline_passed"], False)
            self.assertIs(rows[0]["candidate_passed"], False)

    def test_score_arm_continues_and_oracle_refusal(self) -> None:
        """Scenario: benchmark/probe-score/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index, baseline_text in enumerate((None, "{bad", '"x"', "{}")):
                case_root = root / str(index)
                evidence = case_root / "ev"
                evidence.mkdir(parents=True)
                pack = case_root / "pack"
                pack.mkdir()
                (evidence / "run.json").write_text(
                    json.dumps(
                        {
                            "cases": [
                                {
                                    "id": "c1",
                                    "source_session": "s",
                                    "held_out": True,
                                }
                            ]
                        }
                    ),
                    encoding="utf-8",
                )
                (pack / "oracles.json").write_text(
                    json.dumps(
                        {
                            "c1": [
                                {
                                    "kind": "observation_equals",
                                    "path": "exit_code",
                                    "equals": 0,
                                }
                            ]
                        }
                    ),
                    encoding="utf-8",
                )
                candidate = evidence / "evidence" / "candidate" / "c1.json"
                candidate.parent.mkdir(parents=True)
                candidate.write_text(
                    json.dumps(
                        {
                            "case_id": "c1",
                            "status": "ok",
                            "observations": {"exit_code": 0},
                        }
                    ),
                    encoding="utf-8",
                )
                if baseline_text is not None:
                    baseline = evidence / "evidence" / "baseline" / "c1.json"
                    baseline.parent.mkdir(parents=True)
                    baseline.write_text(baseline_text, encoding="utf-8")
                verdict, rows, reasons = score_probe.evaluate(
                    {"proposal_sessions": []}, evidence, pack
                )
                self.assertEqual(verdict, "BLOCKED")
                self.assertIs(rows[0]["candidate_passed"], True)
                self.assertIs(rows[0]["baseline_passed"], False)
                self.assertTrue(reasons)
            case_root = root / "status"
            evidence = case_root / "ev"
            evidence.mkdir(parents=True)
            pack = case_root / "pack"
            pack.mkdir()
            (evidence / "run.json").write_text(
                json.dumps(
                    {
                        "cases": [
                            {
                                "id": "c1",
                                "source_session": "s",
                                "held_out": True,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            (pack / "oracles.json").write_text(
                json.dumps({"c1": [{"kind": "bad", "path": "x"}]}),
                encoding="utf-8",
            )
            for arm in ("baseline", "candidate"):
                path = evidence / "evidence" / arm / "c1.json"
                path.parent.mkdir(parents=True)
                if arm == "baseline":
                    path.write_text(
                        json.dumps(
                            {
                                "case_id": "c1",
                                "status": "ok",
                                "observations": {"x": 1},
                            }
                        ),
                        encoding="utf-8",
                    )
                else:
                    path.write_text(
                        json.dumps({"case_id": "c1", "status": "timeout"}),
                        encoding="utf-8",
                    )
            verdict, rows, reasons = score_probe.evaluate(
                {"proposal_sessions": []}, evidence, pack
            )
            self.assertEqual(verdict, "BLOCKED")
            self.assertIs(rows[0]["baseline_passed"], False)
            self.assertIs(rows[0]["candidate_passed"], False)
            self.assertTrue(any("malformed oracle" in item for item in reasons))
            self.assertTrue(
                any("malformed candidate evidence" in item for item in reasons)
            )
            report = score_probe.report_text(
                "BLOCKED", rows, reasons, {"benchmark_id": "b"}
            )
            self.assertIn("| c1 |", report)
            self.assertIn("malformed oracle", report)

    def test_score_equal_counts_and_cli_paths(self) -> None:
        """Scenario: benchmark/probe-score/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "spec.json"
            spec.write_text(
                '{"benchmark_id":"b","proposal_sessions":[]}', encoding="utf-8"
            )
            evidence = root / "ev"
            evidence.mkdir()
            pack = root / "pack"
            pack.mkdir()
            (pack / "oracles.json").write_text(
                json.dumps(
                    {
                        "c1": [
                            {
                                "kind": "observation_equals",
                                "path": "exit_code",
                                "equals": 0,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            (evidence / "run.json").write_text(
                json.dumps(
                    {"cases": [{"id": "c1", "source_session": "s", "held_out": True}]}
                ),
                encoding="utf-8",
            )
            for arm in ("baseline", "candidate"):
                path = evidence / "evidence" / arm / "c1.json"
                path.parent.mkdir(parents=True)
                path.write_text(
                    json.dumps(
                        {
                            "case_id": "c1",
                            "status": "ok",
                            "observations": {"exit_code": 0},
                        }
                    ),
                    encoding="utf-8",
                )
            out = root / "nested" / "deeper" / "report.md"
            payload = root / "nested2" / "report.json"
            self.assertEqual(
                score_probe.run(
                    [
                        "--spec",
                        str(spec),
                        "--case-pack",
                        str(pack),
                        "--evidence",
                        str(evidence),
                        "--output",
                        str(out),
                        "--json",
                        str(payload),
                    ]
                ),
                0,
            )
            text = payload.read_text(encoding="utf-8")
            self.assertEqual(
                text,
                json.dumps(json.loads(text), indent=2, sort_keys=True) + "\n",
            )
            parsed = json.loads(text)
            self.assertEqual(parsed["verdict"], "INCONCLUSIVE")
            self.assertEqual(parsed["baseline_passes"], 1)
            self.assertEqual(parsed["candidate_passes"], 1)
            for existing in (out, payload):
                other = root / f"other-{existing.name}"
                with redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(
                        score_probe.run(
                            [
                                "--spec",
                                str(spec),
                                "--case-pack",
                                str(pack),
                                "--evidence",
                                str(evidence),
                                "--output",
                                str(existing),
                                "--json",
                                str(other if existing == out else payload),
                            ]
                        ),
                        2,
                    )
                self.assertIn("report output already exists", err.getvalue())
            argv = [
                "--spec",
                str(spec),
                "--case-pack",
                str(pack),
                "--evidence",
                str(evidence),
                "--output",
                str(root / "r1.md"),
                "--json",
                str(root / "r1.json"),
            ]
            with redirect_stderr(io.StringIO()):
                for index in range(0, len(argv), 2):
                    with self.assertRaises(SystemExit):
                        score_probe.run(argv[:index] + argv[index + 2 :])
            original_open = Path.open

            def failing_open(self: Path, *args: object, **kwargs: object) -> object:
                if self == root / "r2.json":
                    raise OSError("disk full")
                return original_open(self, *args, **kwargs)

            with (
                patch.object(Path, "open", failing_open),
                redirect_stderr(io.StringIO()),
            ):
                failed = score_probe.run(
                    [
                        "--spec",
                        str(spec),
                        "--case-pack",
                        str(pack),
                        "--evidence",
                        str(evidence),
                        "--output",
                        str(root / "r2.md"),
                        "--json",
                        str(root / "r2.json"),
                    ]
                )
            self.assertEqual(failed, 2)
            self.assertFalse((root / "r2.md").exists())
            final = root / "r3.md"
            final_json = root / "r3.json"
            with patch.object(
                sys,
                "argv",
                [
                    "score_probe_benchmark.py",
                    "--spec",
                    str(spec),
                    "--case-pack",
                    str(pack),
                    "--evidence",
                    str(evidence),
                    "--output",
                    str(final),
                    "--json",
                    str(final_json),
                ],
            ):
                self.assertEqual(score_probe.main(), 0)
            child_md = root / "r4.md"
            child_json = root / "r4.json"
            completed = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS / "score_probe_benchmark.py"),
                    "--spec",
                    str(spec),
                    "--case-pack",
                    str(pack),
                    "--evidence",
                    str(evidence),
                    "--output",
                    str(child_md),
                    "--json",
                    str(child_json),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(completed.returncode, 0)
            self.assertIn("probe verdict: INCONCLUSIVE", completed.stdout)


if __name__ == "__main__":
    unittest.main()


class SurvivorHardeningTests(unittest.TestCase):
    """Targeted tests that kill the remaining probe mutant survivors."""

    def test_main_guards_run_only_as_main(self) -> None:
        """Scenario: benchmark/probe-build/unit/negative"""
        dynamic_main = bytes([95, 95, 109, 97, 105, 110, 95, 95]).decode()
        paths = (
            SCRIPTS / "build_probes.py",
            ADAPTER_PATH,
            SCRIPTS / "run_probe_benchmark.py",
            SCRIPTS / "score_probe_benchmark.py",
        )
        for path in paths:
            with patch.object(sys, "argv", ["probe-script"]):
                for name in ("__main__", dynamic_main):
                    with (
                        redirect_stdout(io.StringIO()),
                        redirect_stderr(io.StringIO()),
                        self.assertRaises(SystemExit),
                    ):
                        load_module(name, path)
                load_module("Aaa_guard_import", path)

    def test_adapter_deep_positive_timeout_and_lanes(self) -> None:
        """Scenario: benchmark/probe-adapter/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            work = root / "work"
            work.mkdir()
            nested = {
                "e/f/a.txt": base64.b64encode(b"a").decode(),
                "e/f/b.txt": base64.b64encode(b"b").decode(),
            }
            contract_probe.materialize(nested, work)
            self.assertTrue((work / "e" / "f" / "b.txt").exists())
            case_path = root / "case.json"
            case = {
                "id": "c1",
                "lane": "contract-probe",
                "timeout_seconds": 0.5,
                "input": {"files_b64": {}, "command": ["true"]},
            }
            case_path.write_text(json.dumps(case), encoding="utf-8")
            with (
                patch.dict("os.environ", {"BENCHMARK_ARM_DIR": str(root)}),
                patch.object(
                    contract_probe.subprocess,
                    "run",
                    return_value=subprocess.CompletedProcess([], 0, "", ""),
                ) as run_mock,
            ):
                result = contract_probe.execute(case_path, root / "t0")
                self.assertEqual(result["status"], "ok")
                self.assertEqual(run_mock.call_args.kwargs["timeout"], 0.5)
            for lane in ("a", "wrong", "zzz"):
                case_path.write_text(
                    json.dumps({**case, "lane": lane}), encoding="utf-8"
                )
                with (
                    patch.dict("os.environ", {"BENCHMARK_ARM_DIR": str(root)}),
                    self.assertRaises(contract_probe.Refusal),
                ):
                    contract_probe.execute(case_path, root / f"lane-{lane}")

    def test_run_survivor_edges(self) -> None:
        """Scenario: benchmark/probe-run/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pack = write_pack(root / "schema")
            manifest = pack / "manifest.json"
            data = json.loads(manifest.read_text(encoding="utf-8"))
            data["schema"] = "a"
            manifest.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(run_probe.Refusal):
                run_probe.read_cases(pack)
            missing_cases = write_pack(root / "nocases")
            (missing_cases / "cases.jsonl").unlink()
            with self.assertRaises(run_probe.Refusal):
                run_probe.read_cases(missing_cases)
            candidate = root / "cand"
            baseline = root / "base"
            candidate.mkdir()
            baseline.mkdir()
            case = {"id": "c1", "input": {"x": 1}}
            deep_ws = root / "deep" / "layer" / "workspace"
            with patch.object(
                run_probe.subprocess,
                "run",
                return_value=subprocess.CompletedProcess([], 0, "", ""),
            ):
                deep = run_probe.invoke_adapter(
                    ["adapter"],
                    case,
                    "baseline",
                    baseline,
                    candidate,
                    baseline,
                    5,
                    deep_ws,
                )
            self.assertEqual(deep["status"], "malformed")
            self.assertTrue(deep_ws.parent.exists())
            killed = run_probe.invoke_adapter(
                [
                    sys.executable,
                    "-B",
                    "-c",
                    "import os,signal;os.kill(os.getpid(),signal.SIGKILL)",
                ],
                case,
                "candidate",
                candidate,
                candidate,
                baseline,
                5,
                root / "killed" / "workspace",
            )
            self.assertEqual(killed["status"], "failed")
            self.assertEqual(killed["exit_status"], -9)
            echo = root / "echo.py"
            echo.write_text(
                "import argparse,json\n"
                "p=argparse.ArgumentParser();p.add_argument('--case');p.add_argument('--result');p.add_argument('--workspace');a=p.parse_args()\n"
                "case=json.load(open(a.case))\n"
                "json.dump({'case_id':case['id'],'status':'ok'},open(a.result,'w'))\n",
                encoding="utf-8",
            )
            long_id = "case-" + "x" * 80
            good = run_probe.invoke_adapter(
                [sys.executable, "-B", str(echo)],
                {"id": long_id, "input": {}},
                "candidate",
                candidate,
                candidate,
                baseline,
                5,
                root / "longid" / "workspace",
            )
            self.assertEqual(good["status"], "ok")
            for wrong in ("a", "zzz"):
                wrong_script = root / f"wrong-{wrong}.py"
                wrong_script.write_text(
                    "import argparse,json\n"
                    "p=argparse.ArgumentParser();p.add_argument('--case');p.add_argument('--result');p.add_argument('--workspace');a=p.parse_args()\n"
                    f"json.dump({{'case_id':{wrong!r},'status':'ok'}},open(a.result,'w'))\n",
                    encoding="utf-8",
                )
                bad = run_probe.invoke_adapter(
                    [sys.executable, "-B", str(wrong_script)],
                    {"id": "c1", "input": {}},
                    "candidate",
                    candidate,
                    candidate,
                    baseline,
                    5,
                    root / f"wrong-{wrong}" / "workspace",
                )
                self.assertEqual(bad["status"], "malformed")
            spec = root / "spec.json"
            spec.write_text(
                '{"benchmark_id":"b","proposal_sessions":[]}', encoding="utf-8"
            )
            pack = write_pack(root / "valid", cases=1)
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
                f"{sys.executable} -B {echo}",
            ]
            bad_spec = root / "bad.json"
            bad_spec.write_text("[]", encoding="utf-8")
            bad_pack = root / "badpack"
            bad_pack.mkdir()
            (bad_pack / "manifest.json").write_text('{"schema": "x"}', encoding="utf-8")
            cases = [
                ["--spec", str(bad_spec)],
                ["--case-pack", str(bad_pack)],
                ["--candidate", str(root / "absent")],
                ["--baseline", str(root / "absent")],
                ["--adapter", "   "],
                ["--timeout", "0"],
            ]
            for index, override in enumerate(cases):
                args = list(argv)
                for pos in range(0, len(override), 2):
                    if override[pos] in args:
                        args[args.index(override[pos]) + 1] = override[pos + 1]
                    else:
                        args.extend(override[pos : pos + 2])
                with redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(
                        run_probe.run([*args, "--output", str(root / f"bad-{index}")]),
                        2,
                    )
                self.assertIn("error", err.getvalue())

    def test_run_cli_deep_output_sort_keys_and_timeout_count(self) -> None:
        """Scenario: benchmark/probe-run/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "spec.json"
            spec.write_text(
                '{"benchmark_id":"b","proposal_sessions":[]}', encoding="utf-8"
            )
            pack = write_pack(root / "pack", cases=1)
            candidate = root / "cand"
            baseline = root / "base"
            candidate.mkdir()
            baseline.mkdir()
            out = root / "deep" / "layer" / "out"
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
                "adapter",
            ]
            unsorted = {"status": "ok", "case_id": "c1", "zeta": 1, "alpha": 2}
            with patch.object(run_probe, "invoke_adapter", return_value=unsorted):
                self.assertEqual(run_probe.run([*argv, "--output", str(out)]), 0)
            evidence = out / "evidence" / "baseline" / "c1.json"
            self.assertEqual(
                evidence.read_text(encoding="utf-8"),
                json.dumps(unsorted, indent=2, sort_keys=True) + "\n",
            )
            existing = root / "exists"
            existing.mkdir()
            original_exists = Path.exists

            def fake_exists(self: Path) -> bool:
                if self == existing:
                    return False
                return original_exists(self)

            with (
                patch.object(Path, "exists", fake_exists),
                patch.object(run_probe, "invoke_adapter", return_value=unsorted),
                self.assertRaises(FileExistsError),
            ):
                run_probe.run([*argv, "--output", str(existing)])
            with (
                redirect_stdout(io.StringIO()) as output,
                patch.object(
                    run_probe,
                    "invoke_adapter",
                    return_value={
                        "case_id": "c1",
                        "arm": "baseline",
                        "status": "timeout",
                    },
                ),
            ):
                rc = run_probe.run([*argv, "--output", str(root / "timeout")])
            self.assertEqual(rc, 1)
            self.assertIn("probe run: 0/2 ok", output.getvalue())

    def test_run_required_arguments(self) -> None:
        """Scenario: benchmark/probe-run/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "spec.json"
            spec.write_text(
                '{"benchmark_id":"b","proposal_sessions":[]}', encoding="utf-8"
            )
            pack = write_pack(root / "pack", cases=1)
            candidate = root / "cand"
            baseline = root / "base"
            candidate.mkdir()
            baseline.mkdir()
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
                "adapter",
                "--output",
                str(root / "out"),
            ]
            for index in range(0, 12, 2):
                with (
                    redirect_stderr(io.StringIO()),
                    self.assertRaises(SystemExit),
                ):
                    run_probe.run(argv[:index] + argv[index + 2 :])

    def _score_fixture(
        self,
        root: Path,
        spec: dict[str, object],
        cases: list[dict[str, object]],
        oracles: dict[str, object],
        evidence: dict[tuple[str, str], dict[str, object]],
    ) -> tuple[Path, Path]:
        evidence_dir = root / "ev"
        evidence_dir.mkdir(parents=True)
        pack = root / "pack"
        pack.mkdir(parents=True)
        (pack / "oracles.json").write_text(json.dumps(oracles), encoding="utf-8")
        (evidence_dir / "run.json").write_text(
            json.dumps({"cases": cases}), encoding="utf-8"
        )
        for (arm, identifier), payload in evidence.items():
            path = evidence_dir / "evidence" / arm / f"{identifier}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(payload), encoding="utf-8")
        return evidence_dir, pack

    def test_score_survivor_edges(self) -> None:
        """Scenario: benchmark/probe-score/unit/positive"""
        left = "".join(["ab"] * 50)
        right = "".join(["ab"] * 50)
        self.assertEqual(left, right)
        self.assertFalse(left is right)
        self.assertTrue(
            score_probe.check_passes(
                {"s": left},
                {"kind": "observation_equals", "path": "s", "equals": right},
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = {"benchmark_id": "b", "proposal_sessions": []}
            case = {"id": "c1", "source_session": "s", "held_out": True}
            oracle = {
                "c1": [{"kind": "observation_equals", "path": "exit_code", "equals": 0}]
            }
            good: dict[str, object] = {
                "case_id": "c1",
                "status": "ok",
                "observations": {"exit_code": 0},
            }
            no_held_dir, no_held_pack = self._score_fixture(
                root / "noheld",
                spec,
                [{"id": "c1", "source_session": "s"}],
                oracle,
                {("baseline", "c1"): good, ("candidate", "c1"): good},
            )
            verdict, rows, reasons = score_probe.evaluate(
                spec, no_held_dir, no_held_pack
            )
            self.assertEqual(verdict, "BLOCKED")
            self.assertIs(rows[0]["held_out"], False)
            self.assertTrue(any("not held out" in item for item in reasons))
            error_dir, error_pack = self._score_fixture(
                root / "error",
                spec,
                [case],
                oracle,
                {
                    ("baseline", "c1"): good,
                    ("candidate", "c1"): {
                        "case_id": "c1",
                        "status": "error",
                        "observations": {"exit_code": 0},
                    },
                },
            )
            verdict, rows, reasons = score_probe.evaluate(spec, error_dir, error_pack)
            self.assertEqual(verdict, "REJECT")
            self.assertIs(rows[0]["candidate_passed"], False)
            self.assertTrue(any("malformed candidate" in item for item in reasons))
            wrong_dir, wrong_pack = self._score_fixture(
                root / "wrongid",
                spec,
                [case],
                oracle,
                {
                    ("baseline", "c1"): good,
                    ("candidate", "c1"): {
                        "case_id": "a",
                        "status": "ok",
                        "observations": {"exit_code": 0},
                    },
                },
            )
            verdict, rows, reasons = score_probe.evaluate(spec, wrong_dir, wrong_pack)
            self.assertEqual(verdict, "REJECT")
            self.assertIs(rows[0]["candidate_passed"], False)
            self.assertTrue(any("malformed candidate" in item for item in reasons))
            accept_dir, accept_pack = self._score_fixture(
                root / "accept",
                spec,
                [case],
                oracle,
                {
                    ("baseline", "c1"): {
                        "case_id": "c1",
                        "status": "ok",
                        "observations": {"exit_code": 1},
                    },
                    ("candidate", "c1"): good,
                },
            )
            verdict, rows, reasons = score_probe.evaluate(spec, accept_dir, accept_pack)
            self.assertEqual(verdict, "ACCEPT")
            self.assertIs(rows[0]["baseline_passed"], False)
            self.assertIs(rows[0]["candidate_passed"], True)
            equal_dir, equal_pack = self._score_fixture(
                root / "equal",
                spec,
                [case],
                oracle,
                {("baseline", "c1"): good, ("candidate", "c1"): good},
            )
            verdict, rows, reasons = score_probe.evaluate(spec, equal_dir, equal_pack)
            self.assertEqual(verdict, "INCONCLUSIVE")
            self.assertIs(rows[0]["baseline_passed"], True)
            self.assertIs(rows[0]["candidate_passed"], True)
            two_cases = [
                {"id": "c1", "source_session": "s", "held_out": True},
                {"id": "c2", "source_session": "s", "held_out": True},
            ]
            two_oracles = {
                "c1": [
                    {"kind": "observation_equals", "path": "exit_code", "equals": 0}
                ],
                "c2": [
                    {"kind": "observation_equals", "path": "exit_code", "equals": 0}
                ],
            }
            pass_both: dict[str, object] = {
                "status": "ok",
                "observations": {"exit_code": 0},
            }
            fail_both: dict[str, object] = {
                "status": "ok",
                "observations": {"exit_code": 1},
            }
            one_of_two = {
                ("baseline", "c1"): {"case_id": "c1", **pass_both},
                ("baseline", "c2"): {"case_id": "c2", **fail_both},
                ("candidate", "c1"): {"case_id": "c1", **pass_both},
                ("candidate", "c2"): {"case_id": "c2", **pass_both},
            }
            one_dir, one_pack = self._score_fixture(
                root / "one-of-two",
                spec,
                two_cases,
                two_oracles,
                one_of_two,
            )
            verdict, rows, reasons = score_probe.evaluate(spec, one_dir, one_pack)
            self.assertEqual(verdict, "ACCEPT")
            self.assertEqual(len(rows), 2)
            both_evidence = {
                ("baseline", "c1"): {"case_id": "c1", **pass_both},
                ("baseline", "c2"): {"case_id": "c2", **pass_both},
                ("candidate", "c1"): {"case_id": "c1", **pass_both},
                ("candidate", "c2"): {"case_id": "c2", **pass_both},
            }
            both_dir, both_pack = self._score_fixture(
                root / "both-pass",
                spec,
                two_cases,
                two_oracles,
                both_evidence,
            )
            verdict, rows, reasons = score_probe.evaluate(spec, both_dir, both_pack)
            self.assertEqual(verdict, "INCONCLUSIVE")
            self.assertIs(rows[0]["baseline_passed"], True)
            self.assertIs(rows[1]["baseline_passed"], True)
            self.assertIs(rows[0]["candidate_passed"], True)
            self.assertIs(rows[1]["candidate_passed"], True)
            many_cases = [
                {"id": f"c{i}", "source_session": "s", "held_out": True}
                for i in range(300)
            ]
            many_oracles = {
                f"c{i}": [
                    {"kind": "observation_equals", "path": "exit_code", "equals": 0}
                ]
                for i in range(300)
            }
            many_evidence: dict[tuple[str, str], dict[str, object]] = {}
            for i in range(300):
                payload: dict[str, object] = {
                    "case_id": f"c{i}",
                    "status": "ok",
                    "observations": {"exit_code": 0},
                }
                many_evidence[("baseline", f"c{i}")] = payload
                many_evidence[("candidate", f"c{i}")] = payload
            many_dir, many_pack = self._score_fixture(
                root / "many", spec, many_cases, many_oracles, many_evidence
            )
            verdict, rows, reasons = score_probe.evaluate(spec, many_dir, many_pack)
            self.assertEqual(verdict, "INCONCLUSIVE")
            self.assertEqual(len(rows), 300)
            self.assertEqual(reasons, [])
