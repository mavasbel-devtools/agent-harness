# ruff: noqa: CPY001, PT009, PT027, E501, D400, D415, EM101, TRY003, PLR2004, S603, S101, PT018, FBT001, FBT002, FBT003, SIM117, RUF100, PLR0913, PLR0915, PLR0917
# mypy: disable-error-code="misc,attr-defined,call-overload,no-any-return"
"""Unit tests for the coding-benchmark scripts (pure helpers and refusals)."""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import sqlite3
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "opencode/skills/coding-benchmark/scripts"


def load_module(name: str, filename: str) -> object:
    """Load one script as a module without package imports."""
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_cases = load_module("bench_build_cases", "build_cases.py")
run_benchmark = load_module("bench_run_benchmark", "run_benchmark.py")
score_benchmark = load_module("bench_score_benchmark", "score_benchmark.py")
workspace_replay = load_module("bench_workspace_replay", "workspace_replay.py")


class BuildCasesUnitTests(unittest.TestCase):
    """Helpers of build_cases.py."""

    def test_redact_replaces_secrets_and_home_and_bounds(self) -> None:
        """Scenario: benchmark/redact/unit/positive"""
        text = "AKIA1234567890ABCDEF /Users/alice/x " + "a" * 5000
        result = build_cases.redact(text)
        self.assertNotIn("AKIA", result)
        self.assertNotIn("/Users/alice", result)
        self.assertEqual(len(result), 2000)

    def test_load_snapshot_refuses_missing_and_malformed(self) -> None:
        """Scenario: benchmark/redact/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(build_cases.Refusal):
                build_cases.load_snapshot(root / "absent.db")
            bad = root / "bad.db"
            bad.write_text("not sqlite", encoding="utf-8")
            with self.assertRaises(build_cases.Refusal):
                build_cases.load_snapshot(bad)
            db = root / "missing.db"
            connection = sqlite3.connect(db)
            connection.execute("create table session (id text, parent_id text)")
            connection.commit()
            connection.close()
            with self.assertRaises(build_cases.Refusal):
                build_cases.load_snapshot(db)
            db2 = root / "columns.db"
            connection = sqlite3.connect(db2)
            connection.execute(
                "create table session (id text, parent_id text, title text)"
            )
            connection.execute(
                "create table message (id text, session_id text, seq int, type text)"
            )
            connection.execute("create table part (message_id text, ordinal int)")
            connection.commit()
            connection.close()
            with self.assertRaises(build_cases.Refusal):
                build_cases.load_snapshot(db2)

    def test_collect_cases_and_write_output(self) -> None:
        """Scenario: benchmark/cases/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db = root / "snapshot.db"
            connection = sqlite3.connect(db)
            connection.execute(
                "create table session (id text, parent_id text, title text)"
            )
            connection.execute(
                "create table message (id text, session_id text, seq int, type text, text text)"
            )
            connection.execute("create table part (message_id text, ordinal int)")
            connection.execute("insert into session values ('s1', null, 'One')")
            connection.execute("insert into session values ('s2', 's1', 'Child')")
            connection.execute("insert into session values ('s3', null, null)")
            connection.execute(
                "insert into message values ('m1','s1',1,'user','hello')"
            )
            connection.execute(
                "insert into message values ('m2','s1',2,'assistant','world')"
            )
            connection.execute("insert into message values ('m3','s1',3,'user','')")
            connection.execute(
                "insert into message values ('m4','s3',1,'user','question')"
            )
            connection.execute(
                "insert into message values ('m5','s3',2,'assistant','answer')"
            )
            connection.commit()
            loaded = build_cases.load_snapshot(db)
            cases = build_cases.collect_cases(loaded, 5, 0, set())
            loaded.close()
            self.assertEqual(len(cases), 2)
            self.assertEqual({case["source_session"] for case in cases}, {"s1", "s3"})
            output = root / "out"
            build_cases.write_output(output, cases, "decision-point", 0, 5, {"x"}, db)
            manifest = json.loads((output / "manifest.json").read_text())
            self.assertTrue(manifest["held_out"])
            self.assertEqual(manifest["case_count"], 2)
            with self.assertRaises(build_cases.Refusal):
                build_cases.write_output(
                    output, cases, "decision-point", 0, 5, set(), db
                )

    def test_collect_cases_reads_part_text_when_message_text_is_empty(self) -> None:
        """Scenario: benchmark/cases/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "parts.db"
            connection = sqlite3.connect(db)
            connection.execute(
                "create table session (id text, parent_id text, title text)"
            )
            connection.execute(
                "create table message (id text, session_id text, seq int, type text, text text)"
            )
            connection.execute(
                "create table part (message_id text, session_id text, ordinal int, type text, text text)"
            )
            connection.execute("insert into session values ('s1', null, 'One')")
            connection.execute("insert into message values ('m1','s1',1,'user','ask')")
            connection.execute(
                "insert into message values ('m2','s1',2,'assistant','')"
            )
            connection.execute(
                "insert into part values ('m2','s1',1,'text','first'), ('m2','s1',2,'text','second')"
            )
            connection.commit()
            loaded = build_cases.load_snapshot(db)
            cases = build_cases.collect_cases(loaded, 5, 0, set())
            loaded.close()
            self.assertEqual(cases[0]["expected"], "first\nsecond")

    def test_write_output_cleans_partial_files(self) -> None:
        """Scenario: benchmark/cases/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            db = root / "s.db"
            output = root / "out"
            cases = [
                {
                    "source_session": "s",
                    "source_message": "m",
                    "input": "i",
                    "expected": "e",
                }
            ]
            original_open = Path.open
            calls = {"n": 0}

            def failing_open(self: Path, *args: object, **kwargs: object) -> object:
                calls["n"] += 1
                if calls["n"] == 2:
                    raise OSError("disk full")
                return original_open(self, *args, **kwargs)

            with patch.object(Path, "open", failing_open):
                with self.assertRaises(build_cases.Refusal):
                    build_cases.write_output(
                        output, cases, "decision-point", 0, 1, {"x"}, db
                    )
            self.assertFalse(output.exists())

    def test_run_cli_refusals_and_success(self) -> None:
        """Scenario: benchmark/cases/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            empty = root / "empty.db"
            connection = sqlite3.connect(empty)
            connection.execute(
                "create table session (id text, parent_id text, title text)"
            )
            connection.execute(
                "create table message (id text, session_id text, seq int, type text, text text)"
            )
            connection.execute("create table part (message_id text, ordinal int)")
            connection.commit()
            connection.close()
            err = io.StringIO()
            with redirect_stderr(err):
                self.assertEqual(
                    build_cases.run(
                        [
                            "--snapshot",
                            str(empty),
                            "--output",
                            str(root / "o"),
                            "--max-cases",
                            "0",
                        ]
                    ),
                    2,
                )
                self.assertEqual(
                    build_cases.run(
                        ["--snapshot", str(empty), "--output", str(root / "o")]
                    ),
                    2,
                )
            source = root / "source.db"
            connection = sqlite3.connect(source)
            connection.execute(
                "create table session (id text, parent_id text, title text)"
            )
            connection.execute(
                "create table message (id text, session_id text, seq int, type text, text text)"
            )
            connection.execute("create table part (message_id text, ordinal int)")
            connection.execute("insert into session values ('s', null, 't')")
            connection.execute("insert into message values ('m1','s',1,'user','u')")
            connection.execute(
                "insert into message values ('m2','s',2,'assistant','a')"
            )
            connection.commit()
            connection.close()
            self.assertEqual(
                build_cases.run(
                    [
                        "--snapshot",
                        str(source),
                        "--output",
                        str(root / "ok"),
                        "--exclude-session",
                        "other",
                    ]
                ),
                0,
            )


class RunBenchmarkUnitTests(unittest.TestCase):
    """Helpers of run_benchmark.py."""

    def test_load_spec_variants(self) -> None:
        """Scenario: benchmark/run/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(run_benchmark.Refusal):
                run_benchmark.load_spec(root / "none.md")
            plain = root / "plain.json"
            plain.write_text('{"benchmark_id": "b"}', encoding="utf-8")
            self.assertEqual(run_benchmark.load_spec(plain), {"benchmark_id": "b"})
            fenced = root / "fenced.md"
            fenced.write_text(
                'x\n```json\n{"benchmark_id": "b"}\n```\n', encoding="utf-8"
            )
            self.assertEqual(run_benchmark.load_spec(fenced), {"benchmark_id": "b"})
            bad = root / "bad.md"
            bad.write_text("nothing", encoding="utf-8")
            with self.assertRaises(run_benchmark.Refusal):
                run_benchmark.load_spec(bad)
            invalid = root / "invalid.md"
            invalid.write_text("```json\n{bad}\n```", encoding="utf-8")
            with self.assertRaises(run_benchmark.Refusal):
                run_benchmark.load_spec(invalid)
            array = root / "array.json"
            array.write_text("[]", encoding="utf-8")
            with self.assertRaises(run_benchmark.Refusal):
                run_benchmark.load_spec(array)

    def test_read_cases_refusals_and_success(self) -> None:
        """Scenario: benchmark/run/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pack = root / "pack"
            pack.mkdir()
            with self.assertRaises(run_benchmark.Refusal):
                run_benchmark.read_cases(pack)
            manifest = pack / "manifest.json"
            cases = pack / "cases.jsonl"
            for manifest_text, case_text in (
                ("{bad", '{"id":"c1"}\n'),
                ('{"case_count": 1}', "not-json\n"),
                ('{"case_count": 1}', "[]\n"),
                ('{"case_count": 1}', '{"id":"../x","expected":"e"}\n'),
                ('{"case_count": 1}', '{"id":"c1"}\n'),
                ('{"case_count": 2}', '{"id":"c1","expected":"e"}\n'),
                ('{"case_count": 0}', ""),
            ):
                manifest.write_text(manifest_text, encoding="utf-8")
                cases.write_text(case_text, encoding="utf-8")
                with self.assertRaises(run_benchmark.Refusal):
                    run_benchmark.read_cases(pack)
            manifest.write_text('{"case_count": 1}', encoding="utf-8")
            cases.write_text(
                '\n{"id":"c1","expected":"e","mode":"m"}\n', encoding="utf-8"
            )
            loaded = run_benchmark.read_cases(pack)
            self.assertEqual(loaded[0]["id"], "c1")

    def test_execute_case_statuses(self) -> None:
        """Scenario: benchmark/run/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            case_file = root / "case.json"
            case = {"id": "c1", "mode": "decision-point"}
            case_file.write_text("{}", encoding="utf-8")
            ok = run_benchmark.execute_case(
                [
                    sys.executable,
                    "-B",
                    "-c",
                    'import json;print(json.dumps({"answer":"yes"}))',
                ],
                case,
                case_file,
                "candidate",
                root,
                root,
                5.0,
            )
            self.assertEqual(ok["status"], "ok")
            nonzero = run_benchmark.execute_case(
                [
                    sys.executable,
                    "-B",
                    "-c",
                    "import sys;sys.stderr.write('bad');sys.exit(3)",
                ],
                case,
                case_file,
                "candidate",
                root,
                root,
                5.0,
            )
            self.assertEqual(nonzero["status"], "failed")
            malformed = run_benchmark.execute_case(
                [sys.executable, "-B", "-c", "print('not-json')"],
                case,
                case_file,
                "candidate",
                root,
                root,
                5.0,
            )
            self.assertEqual(malformed["status"], "malformed")
            no_answer = run_benchmark.execute_case(
                [sys.executable, "-B", "-c", "print('{}')"],
                case,
                case_file,
                "candidate",
                root,
                root,
                5.0,
            )
            self.assertEqual(no_answer["status"], "malformed")
            timeout = run_benchmark.execute_case(
                [sys.executable, "-B", "-c", "import time;time.sleep(2)"],
                case,
                case_file,
                "candidate",
                root,
                root,
                0.01,
            )
            self.assertEqual(timeout["status"], "timeout")
            missing = run_benchmark.execute_case(
                ["/definitely/not/a/command"],
                case,
                case_file,
                "candidate",
                root,
                root,
                5.0,
            )
            self.assertEqual(missing["status"], "adapter-error")

    def test_run_cli(self) -> None:
        """Scenario: benchmark/run/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "spec.json"
            spec.write_text('{"benchmark_id":"b"}', encoding="utf-8")
            pack = root / "pack"
            pack.mkdir()
            (pack / "manifest.json").write_text('{"case_count":1}', encoding="utf-8")
            (pack / "cases.jsonl").write_text(
                '{"id":"c1","expected":"e"}\n', encoding="utf-8"
            )
            baseline = root / "baseline"
            candidate = root / "candidate"
            baseline.mkdir()
            candidate.mkdir()
            err = io.StringIO()
            with redirect_stderr(err):
                self.assertEqual(
                    run_benchmark.run(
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
                            "",
                            "--output",
                            str(root / "o"),
                        ]
                    ),
                    2,
                )
                self.assertEqual(
                    run_benchmark.run(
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
                            "x",
                            "--output",
                            str(root / "o"),
                            "--timeout",
                            "0",
                        ]
                    ),
                    2,
                )
                self.assertEqual(
                    run_benchmark.run(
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
                            "x",
                            "--output",
                            str(root / "o"),
                        ]
                    ),
                    2,
                )
                self.assertEqual(
                    run_benchmark.run(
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
                            "x",
                            "--output",
                            str(root / "o"),
                            "--timeout",
                            "0.01",
                        ]
                    ),
                    1,
                )
            self.assertEqual(
                run_benchmark.run(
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
                        "true",
                        "--output",
                        str(root / "o2"),
                    ]
                ),
                1,
            )

    def test_run_cli_write_failure_cleans_output(self) -> None:
        """Scenario: benchmark/run/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "spec.json"
            spec.write_text('{"benchmark_id":"b"}', encoding="utf-8")
            pack = root / "pack"
            pack.mkdir()
            (pack / "manifest.json").write_text('{"case_count":1}', encoding="utf-8")
            (pack / "cases.jsonl").write_text(
                '{"id":"c1","expected":"e"}\n', encoding="utf-8"
            )
            baseline = root / "baseline"
            candidate = root / "candidate"
            baseline.mkdir()
            candidate.mkdir()
            out = root / "o"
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
                    run_benchmark.run(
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
                            "true",
                            "--output",
                            str(out),
                        ]
                    ),
                    2,
                )
            self.assertFalse(out.exists())


class ScoreBenchmarkUnitTests(unittest.TestCase):
    """Helpers of score_benchmark.py."""

    def test_load_spec_and_passed(self) -> None:
        """Scenario: benchmark/score/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(score_benchmark.Refusal):
                score_benchmark.load_spec(root / "none")
            bad = root / "bad"
            bad.write_text("x", encoding="utf-8")
            with self.assertRaises(score_benchmark.Refusal):
                score_benchmark.load_spec(bad)
            invalid = root / "invalid"
            invalid.write_text("```json\n{x}\n```", encoding="utf-8")
            with self.assertRaises(score_benchmark.Refusal):
                score_benchmark.load_spec(invalid)
            array = root / "array"
            array.write_text("[]", encoding="utf-8")
            with self.assertRaises(score_benchmark.Refusal):
                score_benchmark.load_spec(array)
            good = root / "good"
            good.write_text('{"benchmark_id":"b"}', encoding="utf-8")
            self.assertEqual(score_benchmark.load_spec(good), {"benchmark_id": "b"})
        self.assertTrue(score_benchmark.passed({"status": "ok", "answer": "x"}, "x"))
        self.assertFalse(
            score_benchmark.passed({"status": "failed", "answer": "x"}, "x")
        )
        self.assertFalse(score_benchmark.passed({"status": "ok", "answer": "y"}, "x"))

    def test_evaluate_blocked_regression_accept_inconclusive(self) -> None:
        """Scenario: benchmark/score/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            def make(
                case_source: str, held: bool, base: str, cand: str, spec_prop: list[str]
            ) -> tuple[str, list[dict[str, object]], list[str]]:
                spec = {"benchmark_id": "b", "proposal_sessions": spec_prop}
                evidence = root / f"e{make.n}"
                make.n += 1
                evidence.mkdir()
                (evidence / "run.json").write_text(
                    json.dumps(
                        {
                            "cases": [
                                {
                                    "id": "c1",
                                    "source_session": case_source,
                                    "expected": "e",
                                    "held_out": held,
                                }
                            ]
                        }
                    ),
                    encoding="utf-8",
                )
                for arm, answer in (("baseline", base), ("candidate", cand)):
                    target = evidence / "evidence" / arm / "c1.json"
                    target.parent.mkdir(parents=True)
                    if answer != "missing":
                        target.write_text(
                            json.dumps(
                                {"case_id": "c1", "status": "ok", "answer": answer}
                            ),
                            encoding="utf-8",
                        )
                return score_benchmark.evaluate(spec, evidence)

            make.n = 0
            self.assertEqual(make("s", True, "e", "e", ["p"])[0], "INCONCLUSIVE")
            self.assertEqual(make("p", True, "e", "e", ["p"])[0], "BLOCKED")
            self.assertEqual(make("s", False, "e", "e", ["p"])[0], "BLOCKED")
            self.assertEqual(make("s", True, "e", "x", ["p"])[0], "REJECT")
            self.assertEqual(make("s", True, "missing", "e", ["p"])[0], "BLOCKED")
            self.assertEqual(make("s", True, "x", "e", ["p"])[0], "ACCEPT")
            evidence = root / "badrun"
            evidence.mkdir()
            (evidence / "run.json").write_text('{"cases": []}', encoding="utf-8")
            with self.assertRaises(score_benchmark.Refusal):
                score_benchmark.evaluate({"proposal_sessions": []}, evidence)
            (evidence / "run.json").write_text('{"cases": [1]}', encoding="utf-8")
            with self.assertRaises(score_benchmark.Refusal):
                score_benchmark.evaluate({"proposal_sessions": []}, evidence)
            (evidence / "run.json").write_text(
                '{"cases": [{"id":"c","expected":"e"}]}', encoding="utf-8"
            )
            with self.assertRaises(score_benchmark.Refusal):
                score_benchmark.evaluate({"proposal_sessions": "bad"}, evidence)
            (evidence / "run.json").write_text("[]", encoding="utf-8")
            with self.assertRaises(score_benchmark.Refusal):
                score_benchmark.evaluate({"proposal_sessions": []}, evidence)

    def test_evaluate_malformed_evidence_and_report(self) -> None:
        """Scenario: benchmark/score/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            evidence = root / "evidence"
            evidence.mkdir()
            (evidence / "run.json").write_text(
                json.dumps(
                    {
                        "cases": [
                            {
                                "id": "c1",
                                "source_session": "s",
                                "expected": "e",
                                "held_out": True,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            target = evidence / "evidence" / "baseline" / "c1.json"
            target.parent.mkdir(parents=True)
            target.write_text(
                json.dumps({"case_id": "other", "status": "ok", "answer": "e"}),
                encoding="utf-8",
            )
            candidate = evidence / "evidence" / "candidate" / "c1.json"
            candidate.parent.mkdir(parents=True)
            candidate.write_text("{bad", encoding="utf-8")
            with self.assertRaises(score_benchmark.Refusal):
                score_benchmark.evaluate({"proposal_sessions": ["p"]}, evidence)
            candidate.write_text(
                json.dumps({"case_id": "c1", "status": "failed", "answer": None}),
                encoding="utf-8",
            )
            verdict, rows, reasons = score_benchmark.evaluate(
                {"proposal_sessions": ["p"]}, evidence
            )
            self.assertEqual(verdict, "BLOCKED")
            self.assertIn("status failed", " ".join(reasons))
            report = score_benchmark.report_text(
                verdict, rows, reasons, {"benchmark_id": "b"}
            )
            self.assertIn("BLOCKED", report)

    def test_run_cli(self) -> None:
        """Scenario: benchmark/score/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "spec.json"
            spec.write_text('{"benchmark_id":"b"}', encoding="utf-8")
            evidence = root / "evidence"
            evidence.mkdir()
            (evidence / "run.json").write_text("{}", encoding="utf-8")
            err = io.StringIO()
            with redirect_stderr(err):
                self.assertEqual(
                    score_benchmark.run(
                        [
                            "--spec",
                            str(spec),
                            "--evidence",
                            str(root / "missing"),
                            "--output",
                            str(root / "r.md"),
                            "--json",
                            str(root / "r.json"),
                        ]
                    ),
                    2,
                )
                self.assertEqual(
                    score_benchmark.run(
                        [
                            "--spec",
                            str(spec),
                            "--evidence",
                            str(evidence),
                            "--output",
                            str(root / "r.md"),
                            "--json",
                            str(root / "r.json"),
                        ]
                    ),
                    2,
                )
            (root / "r.md").write_text("x", encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(
                    score_benchmark.run(
                        [
                            "--spec",
                            str(spec),
                            "--evidence",
                            str(evidence),
                            "--output",
                            str(root / "r.md"),
                            "--json",
                            str(root / "r.json"),
                        ]
                    ),
                    2,
                )

    def test_run_cli_write_failure_cleans_report(self) -> None:
        """Scenario: benchmark/score/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "spec.json"
            spec.write_text('{"benchmark_id":"b"}', encoding="utf-8")
            evidence = root / "evidence"
            evidence.mkdir()
            (evidence / "run.json").write_text(
                json.dumps(
                    {
                        "cases": [
                            {
                                "id": "c1",
                                "source_session": "s",
                                "expected": "e",
                                "held_out": True,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            for arm in ("baseline", "candidate"):
                target = evidence / "evidence" / arm / "c1.json"
                target.parent.mkdir(parents=True)
                target.write_text(
                    json.dumps({"case_id": "c1", "status": "ok", "answer": "e"}),
                    encoding="utf-8",
                )
            original_open = Path.open

            def failing_open(self: Path, *args: object, **kwargs: object) -> object:
                if self.name == "r.json":
                    raise OSError("disk full")
                return original_open(self, *args, **kwargs)

            with (
                patch.object(Path, "open", failing_open),
                redirect_stderr(io.StringIO()),
            ):
                self.assertEqual(
                    score_benchmark.run(
                        [
                            "--spec",
                            str(spec),
                            "--evidence",
                            str(evidence),
                            "--output",
                            str(root / "r.md"),
                            "--json",
                            str(root / "r.json"),
                        ]
                    ),
                    2,
                )
            self.assertFalse((root / "r.md").exists())


class WorkspaceReplayUnitTests(unittest.TestCase):
    """Helpers of workspace_replay.py."""

    def test_manifest_and_source_checks(self) -> None:
        """Scenario: benchmark/replay/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(workspace_replay.Refusal):
                workspace_replay.load_manifest(root / "none")
            bad = root / "bad"
            bad.write_text("{bad", encoding="utf-8")
            with self.assertRaises(workspace_replay.Refusal):
                workspace_replay.load_manifest(bad)
            array = root / "array"
            array.write_text("[]", encoding="utf-8")
            with self.assertRaises(workspace_replay.Refusal):
                workspace_replay.load_manifest(array)
            for payload in (
                {"source_root": "x", "files": []},
                {"source_root": "x", "files": [1]},
                {"source_root": "x", "files": ["a"], "adapter": 1},
            ):
                m = root / "m.json"
                m.write_text(json.dumps(payload), encoding="utf-8")
                with self.assertRaises(workspace_replay.Refusal):
                    workspace_replay.load_manifest(m)
            m.write_text(
                json.dumps({"source_root": "/r", "files": ["a"]}), encoding="utf-8"
            )
            self.assertEqual(workspace_replay.load_manifest(m), (Path("/r"), ["a"], ""))
            source = root / "source"
            source.mkdir()
            (source / "a.txt").write_text("hi", encoding="utf-8")
            self.assertEqual(
                workspace_replay.checked_source(source, "a.txt").name, "a.txt"
            )
            for unsafe in ("/abs", "../x", "", "missing.txt"):
                with self.assertRaises(workspace_replay.Refusal):
                    workspace_replay.checked_source(source, unsafe)
            (source / "link.txt").symlink_to(source / "a.txt")
            with self.assertRaises(workspace_replay.Refusal):
                workspace_replay.checked_source(source, "link.txt")
            (source / "directory").mkdir()
            with self.assertRaises(workspace_replay.Refusal):
                workspace_replay.checked_source(source, "directory")

    def test_run_cli_success_and_refusals(self) -> None:
        """Scenario: benchmark/replay/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            source.mkdir()
            (source / "a.txt").write_text("hi", encoding="utf-8")
            manifest = root / "manifest.json"
            manifest.write_text(
                json.dumps({"source_root": str(source), "files": ["a.txt"]}),
                encoding="utf-8",
            )
            err = io.StringIO()
            with redirect_stderr(err):
                self.assertEqual(
                    workspace_replay.run(
                        [
                            "--manifest",
                            str(manifest),
                            "--output",
                            str(root / "o"),
                            "--timeout",
                            "0",
                        ]
                    ),
                    2,
                )
                self.assertEqual(
                    workspace_replay.run(
                        [
                            "--manifest",
                            str(manifest),
                            "--output",
                            str(root / "o"),
                            "--timeout",
                            "1",
                        ]
                    ),
                    0,
                )
                self.assertEqual(
                    workspace_replay.run(
                        ["--manifest", str(manifest), "--output", str(root / "o")]
                    ),
                    2,
                )
            result = json.loads((root / "o" / "result.json").read_text())
            self.assertTrue(result["cleanup_verified"])
            self.assertEqual(result["adapter"]["status"], "not-run")
            bad_root = root / "missing-root"
            manifest.write_text(
                json.dumps({"source_root": str(bad_root), "files": ["a.txt"]}),
                encoding="utf-8",
            )
            with redirect_stderr(io.StringIO()):
                self.assertEqual(
                    workspace_replay.run(
                        ["--manifest", str(manifest), "--output", str(root / "o2")]
                    ),
                    2,
                )
            manifest.write_text(
                json.dumps({"source_root": str(source), "files": ["../a.txt"]}),
                encoding="utf-8",
            )
            with redirect_stderr(io.StringIO()):
                self.assertEqual(
                    workspace_replay.run(
                        ["--manifest", str(manifest), "--output", str(root / "o3")]
                    ),
                    2,
                )

    def test_run_cli_adapter_statuses(self) -> None:
        """Scenario: benchmark/replay/unit/positive"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            source.mkdir()
            (source / "a.txt").write_text("hi", encoding="utf-8")
            manifest = root / "manifest.json"
            for index, (adapter, expected) in enumerate(
                (
                    ("true", "ok"),
                    ("false", "failed"),
                    ("sh -c 'printf changed > a.txt; touch b.txt'", "ok"),
                    ("sleep 2", "timeout"),
                    ("/no/such/adapter", "adapter-error"),
                )
            ):
                manifest.write_text(
                    json.dumps(
                        {
                            "source_root": str(source),
                            "files": ["a.txt"],
                            "adapter": adapter,
                        }
                    ),
                    encoding="utf-8",
                )
                out = root / f"o{index}"
                with redirect_stderr(io.StringIO()):
                    self.assertEqual(
                        workspace_replay.run(
                            [
                                "--manifest",
                                str(manifest),
                                "--output",
                                str(out),
                                "--timeout",
                                "0.1",
                            ]
                        ),
                        0,
                    )
                result = json.loads((out / "result.json").read_text())
                self.assertEqual(result["adapter"]["status"], expected)
                if index == 2:
                    self.assertEqual(result["changed"], ["a.txt"])
                    self.assertEqual(result["created"], ["b.txt"])

    def test_run_cli_write_failure_cleans_output(self) -> None:
        """Scenario: benchmark/replay/unit/negative"""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            source.mkdir()
            (source / "a.txt").write_text("hi", encoding="utf-8")
            manifest = root / "manifest.json"
            manifest.write_text(
                json.dumps({"source_root": str(source), "files": ["a.txt"]}),
                encoding="utf-8",
            )
            out = root / "o"
            original_open = Path.open

            def failing_open(self: Path, *args: object, **kwargs: object) -> object:
                if self.name == "result.json":
                    raise OSError("disk full")
                return original_open(self, *args, **kwargs)

            with (
                patch.object(Path, "open", failing_open),
                redirect_stderr(io.StringIO()),
            ):
                self.assertEqual(
                    workspace_replay.run(
                        ["--manifest", str(manifest), "--output", str(out)]
                    ),
                    2,
                )
            self.assertFalse(out.exists())


class BenchmarkMutationKillingTests(unittest.TestCase):
    """Boundary, refusal and formatting contracts that kill surviving mutants."""

    def setUp(self) -> None:
        """Create one temporary directory owned by the test."""
        self.temporary = tempfile.TemporaryDirectory(prefix="benchmark-kill-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def snapshot_db(self, path: Path, sessions: list[tuple[object, ...]]) -> None:
        """Create a small snapshot with sessions and messages."""
        connection = sqlite3.connect(path)
        connection.execute("create table session (id text, parent_id text, title text)")
        connection.execute(
            "create table message (id text, session_id text, seq int, type text, text text)"
        )
        connection.execute("create table part (message_id text, ordinal int)")
        for side, parent, title, messages in sessions:
            connection.execute(
                "insert into session values (?, ?, ?)", (side, parent, title)
            )
            for message_id, seq, kind, text in messages:
                connection.execute(
                    "insert into message values (?, ?, ?, ?, ?)",
                    (message_id, side, seq, kind, text),
                )
        connection.commit()
        connection.close()

    def assert_main_forwards_arguments(self, module: object) -> None:
        """Pass only the arguments after the program name to run()."""
        seen: list[list[str]] = []

        def fake_run(argv: list[str]) -> int:
            seen.append(argv)
            return 7

        with (
            patch.object(module, "run", fake_run),
            patch.object(sys, "argv", ["prog", "--one", "two"]),
        ):
            self.assertEqual(module.main(), 7)
        self.assertEqual(seen, [["--one", "two"]])

    def assert_main_guard(self, filename: str) -> None:
        """Only an equal __main__ name executes the CLI entry point."""

        def load(name: str) -> object:
            spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
            assert spec is not None and spec.loader is not None
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module

        dynamic = "x__main__"[1:]
        with patch.object(sys, "argv", ["prog"]), redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                load(dynamic)
            self.assertIsNotNone(load("A"))

    def test_main_guards_and_argument_forwarding(self) -> None:
        """Every benchmark script forwards arguments and guards __main__."""
        for module, filename in (
            (build_cases, "build_cases.py"),
            (run_benchmark, "run_benchmark.py"),
            (score_benchmark, "score_benchmark.py"),
            (workspace_replay, "workspace_replay.py"),
        ):
            self.assert_main_forwards_arguments(module)
            self.assert_main_guard(filename)

    def test_build_cases_collection_edges(self) -> None:
        """Collection honours exclusion, empty rows, kinds, titles and non-strings."""
        db = self.root / "collect.db"
        self.snapshot_db(
            db,
            [
                (
                    "s0",
                    None,
                    "Excluded",
                    [("m0", 1, "user", "u0"), ("m1", 2, "assistant", "a0")],
                ),
                (
                    "s1",
                    None,
                    "One",
                    [
                        ("m2", 1, "user", "hello"),
                        ("m3", 2, "assistant", ""),
                        ("m4", 3, "assistant", "world"),
                    ],
                ),
                (
                    "s2",
                    None,
                    "Kinds",
                    [
                        ("m5", 1, "z", "not-a-user"),
                        ("m6", 2, "assistant", "solo-after"),
                    ],
                ),
                (
                    "s3",
                    None,
                    "Less",
                    [
                        ("m7", 1, "user", "u3"),
                        ("m8", 2, "a", "less"),
                        ("m9", 3, "assistant", "done3"),
                    ],
                ),
                (
                    "s4",
                    None,
                    "Greater",
                    [
                        ("m10", 1, "user", "u4"),
                        ("m11", 2, "b", "greater"),
                        ("m12", 3, "assistant", "done4"),
                    ],
                ),
                (
                    "s5",
                    None,
                    "Dynamic",
                    [
                        ("m13", 1, "user", "u5"),
                        ("m14", 2, "assistant!"[:-1], "done5"),
                    ],
                ),
                (
                    "s6",
                    None,
                    "Solo",
                    [("m15", 1, "assistant", "alone")],
                ),
                (
                    "s7",
                    None,
                    "NullText",
                    [("m16", 1, "user", None), ("m17", 2, "assistant", "none")],
                ),
            ],
        )
        connection = build_cases.load_snapshot(db)
        try:
            cases = build_cases.collect_cases(connection, 100, 0, {"s0"})
        finally:
            connection.close()
        by_session = {case["source_session"]: case for case in cases}
        self.assertEqual(set(by_session), {"s1", "s3", "s4", "s5"})
        self.assertEqual(by_session["s1"]["title"], "One")
        self.assertEqual(by_session["s1"]["input"], "hello")
        self.assertEqual(by_session["s1"]["expected"], "world")
        self.assertEqual(by_session["s3"]["expected"], "done3")
        self.assertEqual(by_session["s4"]["expected"], "done4")
        self.assertEqual(by_session["s5"]["expected"], "done5")

    def test_build_cases_snapshot_uri_and_output_contract(self) -> None:
        """Snapshot opens as a read-only URI and output formatting is stable."""
        db = self.root / "uri.db"
        self.snapshot_db(
            db,
            [
                (
                    "s1",
                    None,
                    "One",
                    [("m1", 1, "user", "u"), ("m2", 2, "assistant", "a")],
                )
            ],
        )
        calls: list[dict[str, object]] = []
        real_connect = sqlite3.connect

        def spy_connect(*args: object, **kwargs: object) -> sqlite3.Connection:
            calls.append(dict(kwargs))
            return real_connect(*args, **kwargs)

        with patch.object(build_cases.sqlite3, "connect", spy_connect):
            connection = build_cases.load_snapshot(db)
            connection.close()
        self.assertEqual(calls[0].get("uri"), True)
        sid = "s1"
        cases = [
            {
                "source_session": sid,
                "source_message": "m1",
                "input": "i1",
                "expected": "e1",
            },
            {
                "source_session": "s0",
                "source_message": "m2",
                "input": "i2",
                "expected": "e2",
            },
            {
                "source_session": "s1 "[:-1],
                "source_message": "m3",
                "input": "i3",
                "expected": "e3",
            },
        ]
        output = self.root / "nested" / "inside" / "out"
        build_cases.write_output(output, cases, "decision-point", 7, 5, {"p"}, db)
        raw_cases = (output / "cases.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(raw_cases), 3)
        self.assertTrue(raw_cases[0].startswith('{"expected":'))
        self.assertEqual(
            [json.loads(line)["id"] for line in raw_cases],
            ["case-0001", "case-0002", "case-0003"],
        )
        manifest_text = (output / "manifest.json").read_text(encoding="utf-8")
        coverage_text = (output / "coverage.json").read_text(encoding="utf-8")
        manifest = json.loads(manifest_text)
        coverage = json.loads(coverage_text)
        self.assertEqual(
            manifest_text, json.dumps(manifest, indent=2, sort_keys=True) + "\n"
        )
        self.assertEqual(
            coverage_text, json.dumps(coverage, indent=2, sort_keys=True) + "\n"
        )
        self.assertEqual(manifest["case_count"], 3)
        self.assertEqual(manifest["held_out"], True)
        self.assertEqual(coverage["by_session"], {"s0": 1, "s1": 2})

    def test_build_cases_existing_output_race_is_refused(self) -> None:
        """An output directory created after the existence check is refused."""
        db = self.root / "race.db"
        output = self.root / "existing"
        output.mkdir()
        cases = [
            {
                "source_session": "s",
                "source_message": "m",
                "input": "i",
                "expected": "e",
            }
        ]
        original_exists = Path.exists
        state = {"first": True}

        def racing_exists(path: Path, *args: object, **kwargs: object) -> bool:
            if state["first"] and path == output:
                state["first"] = False
                return False
            return original_exists(path, *args, **kwargs)

        with patch.object(Path, "exists", racing_exists):
            with self.assertRaises(build_cases.Refusal):
                build_cases.write_output(
                    output, cases, "decision-point", 0, 1, {"p"}, db
                )

    def test_build_cases_cli_defaults_bounds_and_required(self) -> None:
        """CLI defaults, max-cases bounds and required flags follow the contract."""
        db = self.root / "many.db"
        messages = []
        for number in range(25):
            messages.append(
                (f"u{number}", number * 2 + 1, "user", f"question {number}")
            )
            messages.append(
                (f"a{number}", number * 2 + 2, "assistant", f"answer {number}")
            )
        self.snapshot_db(db, [("s", None, "Many", messages)])
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                build_cases.run(["--output", str(self.root / "missing-snapshot")])
            with self.assertRaises(SystemExit):
                build_cases.run(["--snapshot", str(db)])
        seeds: list[int] = []
        real_random = build_cases.random.Random

        def spy_random(seed: int) -> object:
            seeds.append(seed)
            return real_random(seed)

        output = self.root / "defaults"
        with patch.object(build_cases.random, "Random", spy_random):
            self.assertEqual(
                build_cases.run(["--snapshot", str(db), "--output", str(output)]), 0
            )
        self.assertEqual(seeds, [0])
        manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["max_cases"], 20)
        self.assertEqual(manifest["case_count"], 20)
        one = self.root / "one"
        self.assertEqual(
            build_cases.run(
                ["--snapshot", str(db), "--output", str(one), "--max-cases", "1"]
            ),
            0,
        )
        self.assertEqual(
            json.loads((one / "manifest.json").read_text(encoding="utf-8"))[
                "case_count"
            ],
            1,
        )
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(
                build_cases.run(
                    [
                        "--snapshot",
                        str(db),
                        "--output",
                        str(self.root / "zero"),
                        "--max-cases",
                        "0",
                    ]
                ),
                2,
            )
        self.assertIn("max-cases must be at least 1", err.getvalue())

    def benchmark_paths(self, name: str) -> tuple[Path, Path, Path, Path, Path]:
        """Create valid run-benchmark inputs."""
        base = self.root / name
        base.mkdir()
        spec = base / "spec.json"
        spec.write_text('{"benchmark_id": "b"}', encoding="utf-8")
        pack = base / "pack"
        pack.mkdir()
        (pack / "manifest.json").write_text('{"case_count": 1}', encoding="utf-8")
        (pack / "cases.jsonl").write_text(
            '{"id": "c1", "expected": "e"}\n', encoding="utf-8"
        )
        candidate = base / "candidate"
        candidate.mkdir()
        baseline = base / "baseline"
        baseline.mkdir()
        return base, spec, pack, candidate, baseline

    def test_run_benchmark_case_pack_and_execution_edges(self) -> None:
        """Case-pack refusals and adapter evidence cover boundaries."""
        _base, _spec, pack, candidate, baseline = self.benchmark_paths("run-pack")
        (pack / "cases.jsonl").unlink()
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.read_cases(pack)
        (pack / "manifest.json").write_text('{"case_count": 1}', encoding="utf-8")
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.read_cases(pack)
        (pack / "manifest.json").unlink()
        (pack / "cases.jsonl").write_text(
            '{"id": "c1", "expected": "e"}\n', encoding="utf-8"
        )
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.read_cases(pack)
        (pack / "manifest.json").write_text("[]", encoding="utf-8")
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.read_cases(pack)
        (pack / "manifest.json").write_text('{"case_count": 1}', encoding="utf-8")
        (pack / "cases.jsonl").write_text(
            '{"id": "c1", "expected": "e"}\n{"id": "c2", "expected": "e"}\n',
            encoding="utf-8",
        )
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.read_cases(pack)
        (pack / "manifest.json").write_text('{"case_count": 257}', encoding="utf-8")
        (pack / "cases.jsonl").write_text(
            "".join(
                json.dumps({"id": f"c{number}", "expected": "e"}) + "\n"
                for number in range(257)
            ),
            encoding="utf-8",
        )
        self.assertEqual(len(run_benchmark.read_cases(pack)), 257)
        case_file = self.root / "case.json"
        case_file.write_text("{}", encoding="utf-8")
        case = {"id": "c1", "mode": "decision-point"}
        failure = run_benchmark.execute_case(
            [
                sys.executable,
                "-B",
                "-c",
                "import sys;sys.stderr.write('a'*100+'b'*500);sys.exit(3)",
            ],
            case,
            case_file,
            "candidate",
            candidate,
            baseline,
            5.0,
        )
        self.assertEqual(failure["status"], "failed")
        self.assertEqual(failure["error"], "b" * 500)
        signal = run_benchmark.execute_case(
            [
                sys.executable,
                "-B",
                "-c",
                "import os,signal;os.kill(os.getpid(), signal.SIGTERM)",
            ],
            case,
            case_file,
            "candidate",
            candidate,
            baseline,
            5.0,
        )
        self.assertEqual(signal["status"], "failed")

    def test_run_benchmark_cli_edges(self) -> None:
        """CLI refusals, defaults, success, status variants and output formatting."""
        base, spec, pack, candidate, baseline = self.benchmark_paths("run-cli")
        output = base / "required"
        valid = [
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
            "--output",
            str(output),
        ]
        with redirect_stderr(io.StringIO()):
            for index in (0, 2, 4, 6, 8, 10):
                with self.assertRaises(SystemExit):
                    run_benchmark.run(valid[:index] + valid[index + 2 :])
        err = io.StringIO()
        negative = [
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
            "--output",
            str(base / "negative"),
            "--timeout",
            "-1",
        ]
        with redirect_stderr(err):
            self.assertEqual(run_benchmark.run(negative), 2)
        self.assertIn("timeout must be positive", err.getvalue())

        calls: list[float] = []
        visible_cases: list[dict[str, object]] = []

        def fake_execute(
            _adapter: list[str],
            case_item: dict[str, object],
            _case_path: Path,
            arm: str,
            _candidate_path: Path,
            _baseline_path: Path,
            timeout: float,
        ) -> dict[str, object]:
            calls.append(timeout)
            visible_cases.append(json.loads(_case_path.read_text(encoding="utf-8")))
            return {
                "case_id": case_item["id"],
                "arm": arm,
                "status": "ok",
                "answer": "e",
            }

        nested = base / "nested" / "inside" / "out"
        run_args = [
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
            "--output",
            str(nested),
        ]
        stdout = io.StringIO()
        with (
            patch.object(run_benchmark, "execute_case", fake_execute),
            redirect_stdout(stdout),
        ):
            self.assertEqual(run_benchmark.run(run_args), 0)
        self.assertEqual(calls, [30.0, 30.0])
        self.assertEqual(
            visible_cases,
            [{"id": "c1"}, {"id": "c1"}],
        )
        self.assertIn("run: 2/2 ok", stdout.getvalue())
        run_text = (nested / "run.json").read_text(encoding="utf-8")
        evidence_text = (nested / "evidence" / "baseline" / "c1.json").read_text(
            encoding="utf-8"
        )
        self.assertTrue(run_text.startswith('{\n  "benchmark_id":'))
        self.assertTrue(evidence_text.startswith('{\n  "answer":'))
        run_record = json.loads(run_text)
        self.assertIs(run_record["cases"][0]["held_out"], False)

        for index, (status, expected_code, expected_summary) in enumerate(
            (
                ("ok", 0, "run: 2/2 ok"),
                ("xok"[1:], 0, "run: 2/2 ok"),
                ("z", 1, "run: 0/2 ok"),
                ("p", 1, "run: 0/2 ok"),
                ("failed", 1, "run: 0/2 ok"),
            )
        ):

            def status_execute(
                _adapter: list[str],
                case_item: dict[str, object],
                _case_path: Path,
                arm: str,
                _candidate_path: Path,
                _baseline_path: Path,
                _timeout: float,
                chosen: str = status,
            ) -> dict[str, object]:
                return {
                    "case_id": case_item["id"],
                    "arm": arm,
                    "status": chosen,
                    "answer": "e",
                }

            stream = io.StringIO()
            target = base / f"status-{index}"
            argv = list(run_args)
            argv[-1] = str(target)
            with (
                patch.object(run_benchmark, "execute_case", status_execute),
                redirect_stdout(stream),
            ):
                self.assertEqual(run_benchmark.run(argv), expected_code)
            self.assertIn(expected_summary, stream.getvalue())

        hook_output = base / "hook"

        def hook_execute(
            _adapter: list[str],
            case_item: dict[str, object],
            _case_path: Path,
            arm: str,
            _candidate_path: Path,
            _baseline_path: Path,
            _timeout: float,
        ) -> dict[str, object]:
            (hook_output / "evidence" / arm).mkdir(parents=True)
            return {
                "case_id": case_item["id"],
                "arm": arm,
                "status": "ok",
                "answer": "e",
            }

        hook_argv = list(run_args)
        hook_argv[-1] = str(hook_output)
        with patch.object(run_benchmark, "execute_case", hook_execute):
            self.assertEqual(run_benchmark.run(hook_argv), 0)

        existing = base / "existing"
        existing.mkdir()
        original_exists = Path.exists
        state = {"first": True}

        def racing_exists(path: Path, *args: object, **kwargs: object) -> bool:
            if state["first"] and path == existing:
                state["first"] = False
                return False
            return original_exists(path, *args, **kwargs)

        race_argv = list(run_args)
        race_argv[-1] = str(existing)
        with (
            patch.object(Path, "exists", racing_exists),
            patch.object(run_benchmark, "execute_case", fake_execute),
        ):
            with self.assertRaises(OSError):
                run_benchmark.run(race_argv)

    def score_fixture(
        self, name: str, baseline: str = "e", candidate: str = "e"
    ) -> tuple[Path, Path, Path]:
        """Create valid score inputs with one passing case."""
        base = self.root / name
        base.mkdir()
        spec = base / "spec.json"
        spec.write_text(
            '{"benchmark_id": "b", "proposal_sessions": ["p"]}', encoding="utf-8"
        )
        evidence = base / "evidence"
        (evidence / "evidence" / "baseline").mkdir(parents=True)
        (evidence / "evidence" / "candidate").mkdir(parents=True)
        (evidence / "run.json").write_text(
            json.dumps(
                {
                    "cases": [
                        {
                            "id": "c1",
                            "source_session": "s",
                            "expected": "e",
                            "held_out": True,
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        for arm, answer in (("baseline", baseline), ("candidate", candidate)):
            (evidence / "evidence" / arm / "c1.json").write_text(
                json.dumps({"case_id": "c1", "status": "ok", "answer": answer}),
                encoding="utf-8",
            )
        return base, spec, evidence

    def test_score_helpers_and_evaluate_edges(self) -> None:
        """Scoring helpers and fail-closed evaluation cover all refusal boundaries."""
        fenced = self.root / "fenced"
        fenced.write_text(
            'intro\n```json\n{"benchmark_id": "f"}\n```\n', encoding="utf-8"
        )
        self.assertEqual(score_benchmark.load_spec(fenced), {"benchmark_id": "f"})
        self.assertFalse(score_benchmark.passed({"status": "z", "answer": "x"}, "x"))
        self.assertFalse(score_benchmark.passed({"status": "ok", "answer": "a"}, "z"))
        self.assertTrue(
            score_benchmark.passed({"status": "ok", "answer": "!xy"[1:]}, "xy")
        )
        report = score_benchmark.report_text(
            "BLOCKED",
            [
                {
                    "id": "c1",
                    "source_session": "s",
                    "held_out": True,
                    "baseline_passed": True,
                    "candidate_passed": False,
                }
            ],
            ["c1: deterministic regression"],
            {"benchmark_id": "b"},
        )
        self.assertIn("- c1: deterministic regression", report)
        self.assertNotIn("No blocking reasons.", report)

        def evidence_dir(
            name: str,
            run_cases: list[dict[str, object]],
            files: list[tuple[str, str, dict[str, object]]],
        ) -> Path:
            directory = self.root / name
            directory.mkdir()
            (directory / "run.json").write_text(
                json.dumps({"cases": run_cases}), encoding="utf-8"
            )
            for arm, identifier, payload in files:
                target = directory / "evidence" / arm / f"{identifier}.json"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(payload), encoding="utf-8")
            return directory

        first = evidence_dir(
            "score-first",
            [{"id": "c1", "source_session": "s", "expected": "e"}],
            [("candidate", "c1", {"case_id": "c1", "status": "ok", "answer": "e"})],
        )
        verdict, rows, reasons = score_benchmark.evaluate(
            {"proposal_sessions": ["p"]}, first
        )
        self.assertEqual(verdict, "BLOCKED")
        self.assertIs(rows[0]["held_out"], False)
        self.assertIs(rows[0]["baseline_passed"], False)
        self.assertIs(rows[0]["candidate_passed"], True)
        self.assertTrue(any("not held out" in reason for reason in reasons))

        second = evidence_dir(
            "score-held-out",
            [
                {
                    "id": "c1",
                    "source_session": "s",
                    "expected": "e",
                    "held_out": True,
                }
            ],
            [
                ("baseline", "c1", {"case_id": "c1", "status": "ok", "answer": "bad"}),
                ("candidate", "c1", {"case_id": "c1", "status": "ok", "answer": "e"}),
            ],
        )
        verdict, _, _ = score_benchmark.evaluate({"proposal_sessions": []}, second)
        self.assertEqual(verdict, "INCONCLUSIVE")

        missing_flag = evidence_dir(
            "score-missing-held-out",
            [{"id": "c1", "source_session": "s", "expected": "e"}],
            [
                ("baseline", "c1", {"case_id": "c1", "status": "ok", "answer": "bad"}),
                ("candidate", "c1", {"case_id": "c1", "status": "ok", "answer": "e"}),
            ],
        )
        verdict, _, reasons = score_benchmark.evaluate(
            {"proposal_sessions": ["p"]}, missing_flag
        )
        self.assertEqual(verdict, "BLOCKED")
        self.assertTrue(any("not held out" in reason for reason in reasons))

        improved = evidence_dir(
            "score-improved",
            [
                {
                    "id": "c1",
                    "source_session": "s",
                    "expected": "e",
                    "held_out": True,
                },
                {
                    "id": "c2",
                    "source_session": "s",
                    "expected": "e",
                    "held_out": True,
                },
            ],
            [
                ("baseline", "c1", {"case_id": "c1", "status": "ok", "answer": "e"}),
                ("baseline", "c2", {"case_id": "c2", "status": "ok", "answer": "bad"}),
                ("candidate", "c1", {"case_id": "c1", "status": "ok", "answer": "e"}),
                ("candidate", "c2", {"case_id": "c2", "status": "ok", "answer": "e"}),
            ],
        )
        verdict, _, _ = score_benchmark.evaluate({"proposal_sessions": ["p"]}, improved)
        self.assertEqual(verdict, "ACCEPT")

        third = evidence_dir(
            "score-statuses",
            [
                {
                    "id": "c1",
                    "source_session": "s",
                    "expected": "e",
                    "held_out": True,
                }
            ],
            [
                ("baseline", "c1", {"case_id": "c0", "status": "ok", "answer": "e"}),
                ("candidate", "c1", {"case_id": "c1", "status": "z", "answer": "e"}),
            ],
        )
        verdict, _, reasons = score_benchmark.evaluate(
            {"proposal_sessions": ["p"]}, third
        )
        self.assertEqual(verdict, "BLOCKED")
        self.assertTrue(any("malformed baseline" in reason for reason in reasons))
        self.assertTrue(any("status z" in reason for reason in reasons))

        big = evidence_dir(
            "score-big",
            [
                {
                    "id": f"c{number}",
                    "source_session": "s",
                    "expected": "e",
                    "held_out": True,
                }
                for number in range(257)
            ],
            [
                (
                    arm,
                    f"c{number}",
                    {"case_id": f"c{number}", "status": "ok", "answer": "e"},
                )
                for arm in ("baseline", "candidate")
                for number in range(257)
            ],
        )
        verdict, _, _ = score_benchmark.evaluate({"proposal_sessions": ["p"]}, big)
        self.assertEqual(verdict, "INCONCLUSIVE")

    def test_score_cli_edges(self) -> None:
        """CLI refusals, report formatting and success run the scoring contract."""
        base, spec, evidence = self.score_fixture("score-cli")
        valid = [
            "--spec",
            str(spec),
            "--evidence",
            str(evidence),
            "--output",
            str(base / "r.md"),
            "--json",
            str(base / "r.json"),
        ]
        with redirect_stderr(io.StringIO()):
            for index in (0, 2, 4, 6):
                with self.assertRaises(SystemExit):
                    score_benchmark.run(valid[:index] + valid[index + 2 :])
        existing_output = base / "r.md"
        existing_output.write_text("x", encoding="utf-8")
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(score_benchmark.run(valid), 2)
        self.assertIn("report output already exists", err.getvalue())
        existing_output.unlink()
        existing_json = base / "r.json"
        existing_json.write_text("x", encoding="utf-8")
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(score_benchmark.run(valid), 2)
        self.assertIn("report output already exists", err.getvalue())
        existing_json.unlink()

        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(score_benchmark.run(valid), 0)
        self.assertIn("verdict: INCONCLUSIVE", stdout.getvalue())
        report = (base / "r.md").read_text(encoding="utf-8")
        self.assertIn("| c1 | s | True | True | True |", report)
        self.assertIn("No blocking reasons.", report)
        raw_json = (base / "r.json").read_text(encoding="utf-8")
        self.assertTrue(raw_json.startswith('{\n  "baseline_passes":'))
        payload = json.loads(raw_json)
        self.assertEqual(payload["baseline_passes"], 1)
        self.assertEqual(payload["candidate_passes"], 1)

        nested = base / "nested"
        nested_args = [
            "--spec",
            str(spec),
            "--evidence",
            str(evidence),
            "--output",
            str(nested / "a" / "r.md"),
            "--json",
            str(nested / "b" / "r.json"),
        ]
        self.assertEqual(score_benchmark.run(nested_args), 0)

    def replay_fixture(
        self, name: str, files: dict[str, str] | None = None, adapter: str = ""
    ) -> tuple[Path, Path, Path]:
        """Create a valid manifest and declared source files."""
        base = self.root / name
        base.mkdir()
        source = base / "source"
        source.mkdir()
        contents = files if files is not None else {"a.txt": "hi"}
        for relative, text in contents.items():
            target = source / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        manifest = base / "manifest.json"
        manifest.write_text(
            json.dumps(
                {
                    "source_root": str(source),
                    "files": list(contents),
                    "adapter": adapter,
                }
            ),
            encoding="utf-8",
        )
        return base, source, manifest

    def test_replay_manifest_and_checked_source_edges(self) -> None:
        """Manifest ors and every source-escape comparison are enforced."""
        _base, source, manifest = self.replay_fixture("replay-manifest")
        for payload in (
            {"source_root": 1, "files": ["a.txt"]},
            {"source_root": str(source), "files": "a.txt"},
            {"source_root": str(source), "files": []},
        ):
            manifest.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(workspace_replay.Refusal):
                workspace_replay.load_manifest(manifest)
        with self.assertRaisesRegex(workspace_replay.Refusal, "unsafe manifest path"):
            workspace_replay.checked_source(source, "")
        with self.assertRaisesRegex(workspace_replay.Refusal, "unsafe manifest path"):
            workspace_replay.checked_source(source, str(source / "a.txt"))
        for root_name, outside_name in (
            ("aaa-root", "zzz-out"),
            ("zzz-root", "aaa-out"),
        ):
            holder = self.root / f"escape-{root_name}"
            holder.mkdir()
            root = holder / root_name
            root.mkdir()
            outside = holder / outside_name
            outside.mkdir()
            (outside / "a.txt").write_text("x", encoding="utf-8")
            (root / "escape").symlink_to(outside, target_is_directory=True)
            with self.assertRaisesRegex(
                workspace_replay.Refusal, "path escapes source_root"
            ):
                workspace_replay.checked_source(root, "escape/a.txt")

    def test_replay_cli_edges(self) -> None:
        """Replay CLI covers refusals, defaults, slicing, statuses and digests."""
        base, source, manifest = self.replay_fixture("replay-cli")
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                workspace_replay.run(["--output", str(base / "out")])
            with self.assertRaises(SystemExit):
                workspace_replay.run(["--manifest", str(manifest)])
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(
                workspace_replay.run(
                    [
                        "--manifest",
                        str(manifest),
                        "--output",
                        str(base / "negative"),
                        "--timeout",
                        "-1",
                    ]
                ),
                2,
            )
        self.assertIn("timeout must be positive", err.getvalue())

        nested_base, _, nested_manifest = self.replay_fixture(
            "replay-nested",
            {"deep/sub/a.txt": "hi", "deep/sub/b.txt": "there"},
            adapter="true",
        )
        captured: list[float] = []

        def fake_run(_command: list[str], **kwargs: object) -> SimpleNamespace:
            timeout = kwargs.get("timeout")
            if not isinstance(timeout, float):
                self.fail("timeout is not a float")
            captured.append(timeout)
            workdir = Path(str(kwargs["cwd"]))
            self.assertEqual(
                (workdir / "deep" / "sub" / "a.txt").read_text(encoding="utf-8"),
                "hi",
            )
            self.assertEqual(
                (workdir / "deep" / "sub" / "b.txt").read_text(encoding="utf-8"),
                "there",
            )
            return SimpleNamespace(returncode=0, stdout="", stderr="")

        nested_output = nested_base / "nested" / "a" / "out"
        with patch.object(workspace_replay.subprocess, "run", fake_run):
            self.assertEqual(
                workspace_replay.run(
                    ["--manifest", str(nested_manifest), "--output", str(nested_output)]
                ),
                0,
            )
        self.assertEqual(captured, [30.0])
        raw_result = (nested_output / "result.json").read_text(encoding="utf-8")
        self.assertTrue(raw_result.startswith('{\n  "adapter":'))

        emit = base / "emit.py"
        emit.write_text(
            "import sys\nassert open('a.txt', encoding='utf-8').read() == 'hi'\n"
            "sys.stdout.write('a'*100+'b'*2000)\nsys.stderr.write('c'*100+'d'*2000)\n",
            encoding="utf-8",
        )
        manifest.write_text(
            json.dumps(
                {
                    "source_root": str(source),
                    "files": ["a.txt"],
                    "adapter": f"{sys.executable} -B {emit}",
                }
            ),
            encoding="utf-8",
        )
        emit_output = base / "emit-out"
        self.assertEqual(
            workspace_replay.run(
                ["--manifest", str(manifest), "--output", str(emit_output)]
            ),
            0,
        )
        adapter = json.loads((emit_output / "result.json").read_text(encoding="utf-8"))[
            "adapter"
        ]
        self.assertEqual(adapter["status"], "ok")
        self.assertEqual(adapter["stdout"], "b" * 2000)
        self.assertEqual(adapter["stderr"], "d" * 2000)

        terminate = base / "terminate.py"
        terminate.write_text(
            "import os, signal\nos.kill(os.getpid(), signal.SIGTERM)\n",
            encoding="utf-8",
        )
        manifest.write_text(
            json.dumps(
                {
                    "source_root": str(source),
                    "files": ["a.txt"],
                    "adapter": f"{sys.executable} -B {terminate}",
                }
            ),
            encoding="utf-8",
        )
        signal_output = base / "signal-out"
        self.assertEqual(
            workspace_replay.run(
                ["--manifest", str(manifest), "--output", str(signal_output)]
            ),
            0,
        )
        self.assertEqual(
            json.loads((signal_output / "result.json").read_text(encoding="utf-8"))[
                "adapter"
            ]["status"],
            "failed",
        )

        break_base, break_source, break_manifest = self.replay_fixture(
            "replay-break", {"a_dir/inner.txt": "inner", "z.txt": "a"}
        )
        old_digest = hashlib.sha256(b"a").hexdigest()
        new_text = ""
        number = 0
        while True:
            candidate_text = f"new-{number}"
            if hashlib.sha256(candidate_text.encode()).hexdigest() < old_digest:
                new_text = candidate_text
                break
            number += 1
        mutate = break_base / "mutate.py"
        mutate.write_text(f"open('z.txt', 'w').write({new_text!r})\n", encoding="utf-8")
        break_manifest.write_text(
            json.dumps(
                {
                    "source_root": str(break_source),
                    "files": ["a_dir/inner.txt", "z.txt"],
                    "adapter": f"{sys.executable} -B {mutate}",
                }
            ),
            encoding="utf-8",
        )
        break_output = break_base / "out"
        self.assertEqual(
            workspace_replay.run(
                ["--manifest", str(break_manifest), "--output", str(break_output)]
            ),
            0,
        )
        result = json.loads((break_output / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["changed"], ["z.txt"])
        self.assertEqual(result["created"], [])

        unchanged_base, _, unchanged_manifest = self.replay_fixture(
            "replay-unchanged", {"a.txt": "hi"}, adapter="true"
        )
        unchanged_output = unchanged_base / "out"
        self.assertEqual(
            workspace_replay.run(
                [
                    "--manifest",
                    str(unchanged_manifest),
                    "--output",
                    str(unchanged_output),
                ]
            ),
            0,
        )
        self.assertEqual(
            json.loads((unchanged_output / "result.json").read_text(encoding="utf-8"))[
                "changed"
            ],
            [],
        )

        race_base, _, race_manifest = self.replay_fixture("replay-race")
        existing = race_base / "existing"
        existing.mkdir()
        original_exists = Path.exists
        state = {"first": True}

        def racing_exists(path: Path, *args: object, **kwargs: object) -> bool:
            if state["first"] and path == existing:
                state["first"] = False
                return False
            return original_exists(path, *args, **kwargs)

        with patch.object(Path, "exists", racing_exists):
            with self.assertRaises(OSError):
                workspace_replay.run(
                    ["--manifest", str(race_manifest), "--output", str(existing)]
                )

    def test_run_benchmark_visible_envelope_status_identity_and_guard(self) -> None:
        """Visible cases omit only expected, status compares by equality, guard uses equality."""
        base = self.root / "run-survivors"
        base.mkdir()
        spec = base / "spec.json"
        spec.write_text('{"benchmark_id": "b"}', encoding="utf-8")
        pack = base / "pack"
        pack.mkdir()
        (pack / "manifest.json").write_text('{"case_count": 1}', encoding="utf-8")
        (pack / "cases.jsonl").write_text(
            '{"a": "keep", "id": "c1", "expected": "e"}\n', encoding="utf-8"
        )
        candidate = base / "candidate"
        candidate.mkdir()
        baseline = base / "baseline"
        baseline.mkdir()
        visible: list[dict[str, object]] = []

        def fake_execute(
            _adapter: list[str],
            case_item: dict[str, object],
            case_path: Path,
            arm: str,
            _candidate: Path,
            _baseline: Path,
            _timeout: float,
        ) -> dict[str, object]:
            visible.append(json.loads(case_path.read_text(encoding="utf-8")))
            return {
                "case_id": case_item["id"],
                "arm": arm,
                "status": bytearray(b"ok").decode("utf-8"),
                "answer": "e",
            }

        stream = io.StringIO()
        with (
            patch.object(run_benchmark, "execute_case", fake_execute),
            redirect_stdout(stream),
        ):
            self.assertEqual(
                run_benchmark.run(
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
                        "true",
                        "--output",
                        str(base / "out"),
                    ]
                ),
                0,
            )
        self.assertEqual(visible, [{"a": "keep", "id": "c1"}] * 2)
        self.assertIn("run: 2/2 ok", stream.getvalue())
        source = (SCRIPTS / "run_benchmark.py").read_text(encoding="utf-8")
        target = SCRIPTS / "run_benchmark.py"
        with patch.object(sys, "argv", ["prog"]), redirect_stderr(io.StringIO()):
            exec(  # noqa: S102
                compile(source, str(target), "exec"),
                {"__name__": "A", "__file__": str(target)},
            )
            with self.assertRaises(SystemExit):
                exec(  # noqa: S102
                    compile(source, str(target), "exec"),
                    {
                        "__name__": bytearray(b"__main__").decode("utf-8"),
                        "__file__": str(target),
                    },
                )


if __name__ == "__main__":
    unittest.main()
