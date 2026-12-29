# ruff: noqa: CPY001, PT009, PT027, E501, D400, D415, EM101, TRY003, PLR2004, PLR0915, S603, S101, PT018, FBT001, FBT002, FBT003, SIM117, RUF100
# mypy: disable-error-code="misc,attr-defined,call-overload,no-any-return"
"""End-to-end command tests for the coding-benchmark scripts over real files."""

from __future__ import annotations

import importlib.util
import io
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "opencode/skills/coding-benchmark/scripts"
BUILD = SCRIPTS / "build_cases.py"
RUN = SCRIPTS / "run_benchmark.py"
SCORE = SCRIPTS / "score_benchmark.py"
REPLAY = SCRIPTS / "workspace_replay.py"


def load_module(name: str, filename: str) -> object:
    """Load a script module for branch coverage of helper refusals."""
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_cases = load_module("e2e_bench_build_cases", "build_cases.py")
run_benchmark = load_module("e2e_bench_run_benchmark", "run_benchmark.py")
score_benchmark = load_module("e2e_bench_score_benchmark", "score_benchmark.py")
workspace_replay = load_module("e2e_bench_workspace_replay", "workspace_replay.py")


def make_snapshot(
    path: Path,
    *,
    sessions: tuple[tuple[str, str | None, str], ...],
    messages: tuple[tuple[str, str, int, str, str], ...],
) -> None:
    """Create a minimal real snapshot database."""
    connection = sqlite3.connect(path)
    connection.execute("create table session (id text, parent_id text, title text)")
    connection.execute(
        "create table message (id text, session_id text, seq int, type text, text text)"
    )
    connection.execute("create table part (message_id text, ordinal int)")
    connection.executemany("insert into session values (?, ?, ?)", sessions)
    connection.executemany("insert into message values (?, ?, ?, ?, ?)", messages)
    connection.commit()
    connection.close()


class BenchmarkCommandTests(unittest.TestCase):
    """Run the real command lines with real files and controlled adapters."""

    def setUp(self) -> None:
        """Create one run-owned temporary directory."""
        self.temporary = tempfile.TemporaryDirectory(prefix="benchmark-e2e-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def run_cli(
        self, script: Path, *argv: str, timeout: float = 30
    ) -> subprocess.CompletedProcess[str]:
        """Run one benchmark script as a child process."""
        return subprocess.run(
            [sys.executable, "-B", str(script), *argv],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            cwd=self.root,
        )

    def build_pack(self, name: str = "pack") -> Path:
        """Build a valid pack with one held-out case."""
        source = self.root / f"{name}.db"
        make_snapshot(
            source,
            sessions=(
                ("s1", None, "One"),
                ("s2", None, "Two"),
                ("child", "s1", "Child"),
            ),
            messages=(
                ("m1", "s1", 1, "user", "hello AKIA1234567890ABCDEF /Users/alice/x"),
                ("m2", "s1", 2, "assistant", "world"),
                ("m3", "s2", 1, "user", "question"),
                ("m4", "s2", 2, "assistant", "answer"),
            ),
        )
        pack = self.root / name
        result = self.run_cli(
            BUILD,
            "--snapshot",
            str(source),
            "--output",
            str(pack),
            "--max-cases",
            "1",
            "--exclude-session",
            "s2",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return pack

    def test_build_and_redact_positive(self) -> None:
        """Scenario: benchmark/redact/e2e/positive

        Scenario: benchmark/cases/e2e/positive
        """
        pack = self.build_pack()
        text = (pack / "cases.jsonl").read_text()
        self.assertNotIn("AKIA", text)
        self.assertNotIn("/Users/alice", text)
        manifest = json.loads((pack / "manifest.json").read_text())
        self.assertTrue(manifest["held_out"])
        self.assertEqual(manifest["case_count"], 1)
        self.assertEqual(
            json.loads((pack / "coverage.json").read_text())["case_count"], 1
        )

    def test_build_refusals_negative(self) -> None:
        """Scenario: benchmark/redact/e2e/negative"""
        missing = self.run_cli(
            BUILD,
            "--snapshot",
            str(self.root / "none.db"),
            "--output",
            str(self.root / "o"),
        )
        self.assertEqual(missing.returncode, 2)
        empty = self.root / "empty.db"
        make_snapshot(empty, sessions=(), messages=())
        result = self.run_cli(
            BUILD, "--snapshot", str(empty), "--output", str(self.root / "o")
        )
        self.assertEqual(result.returncode, 2)
        pack = self.build_pack("existing")
        again = self.run_cli(
            BUILD, "--snapshot", str(self.root / "empty.db"), "--output", str(pack)
        )
        self.assertEqual(again.returncode, 2)
        self.assertTrue((pack / "manifest.json").exists())

    def test_build_negative_helpers(self) -> None:
        """Scenario: benchmark/cases/e2e/negative"""
        bad = self.root / "bad.db"
        bad.write_text("x", encoding="utf-8")
        with self.assertRaises(build_cases.Refusal):
            build_cases.load_snapshot(bad)
        db = self.root / "partial.db"
        connection = sqlite3.connect(db)
        connection.execute("create table session (id text, parent_id text)")
        connection.commit()
        connection.close()
        with self.assertRaises(build_cases.Refusal):
            build_cases.load_snapshot(db)
        out = self.root / "o-short"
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

        with patch.object(Path, "open", failing_open), redirect_stderr(io.StringIO()):
            self.assertEqual(
                build_cases.run(["--snapshot", str(db), "--output", str(out)]), 2
            )
            with self.assertRaises(build_cases.Refusal):
                build_cases.write_output(out, cases, "decision-point", 0, 1, set(), db)
        self.assertFalse(out.exists())
        invalid = self.root / "not-sqlite.db"
        invalid.write_bytes(b"not a database" * 20)
        with self.assertRaises(build_cases.Refusal):
            build_cases.load_snapshot(invalid)
        parts = self.root / "parts.db"
        connection = sqlite3.connect(parts)
        connection.execute("create table session (id text, parent_id text, title text)")
        connection.execute(
            "create table message (id text, session_id text, seq int, type text, text text)"
        )
        connection.execute(
            "create table part (message_id text, session_id text, ordinal int, type text, text text)"
        )
        connection.executemany(
            "insert into session values (?, ?, ?)",
            (("p1", None, "Parts"), ("p2", None, "Mixed")),
        )
        connection.executemany(
            "insert into message values (?, ?, ?, ?, ?)",
            (
                ("m1", "p1", 1, "user", "ask"),
                ("m2", "p1", 2, "assistant", ""),
                ("m3", "p2", 1, "system", "note"),
                ("m4", "p2", 2, "assistant", "orphan"),
                ("m5", "p2", 3, "user", "   "),
                ("m6", "p2", 4, "user", "ask2"),
                ("m7", "p2", 5, "assistant", "answer2"),
            ),
        )
        connection.execute(
            "insert into part values ('m2', 'p1', 1, 'text', 'from-part')"
        )
        connection.commit()
        loaded = build_cases.load_snapshot(parts)
        found = build_cases.collect_cases(loaded, 5, 0, set())
        loaded.close()
        self.assertEqual(len(found), 2)
        existing = self.root / "existing-out"
        existing.mkdir()
        with self.assertRaises(build_cases.Refusal):
            build_cases.write_output(existing, cases, "decision-point", 0, 1, set(), db)
        blocker = self.root / "blocker"
        blocker.write_text("x", encoding="utf-8")
        with self.assertRaises(build_cases.Refusal):
            build_cases.write_output(
                blocker / "pack", cases, "decision-point", 0, 1, set(), db
            )
        with redirect_stderr(io.StringIO()):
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

    def test_run_benchmark_accept_positive(self) -> None:
        """Scenario: benchmark/run/e2e/positive"""
        pack = self.build_pack("run-pack")
        spec = self.root / "spec.json"
        spec.write_text(
            '{"benchmark_id":"b","proposal_sessions":["s2"]}', encoding="utf-8"
        )
        baseline = self.root / "baseline"
        candidate = self.root / "candidate"
        baseline.mkdir()
        candidate.mkdir()
        adapter = self.root / "adapter.py"
        adapter.write_text(
            "import json, os, sys\n"
            "pack=json.loads(open(sys.argv[1]).read())\n"
            "assert 'expected' not in pack, pack\n"
            "answer='answer' if os.environ['BENCHMARK_CANDIDATE'].endswith('candidate') else 'wrong'\n"
            "print(json.dumps({'answer': answer}))\n",
            encoding="utf-8",
        )
        out = self.root / "evidence"
        result = self.run_cli(
            RUN,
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
            str(out),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("2/2 ok", result.stdout)
        report = self.root / "report.md"
        result_json = self.root / "report.json"
        scored = self.run_cli(
            SCORE,
            "--spec",
            str(spec),
            "--evidence",
            str(out),
            "--output",
            str(report),
            "--json",
            str(result_json),
        )
        self.assertEqual(scored.returncode, 0, scored.stderr)
        self.assertIn("verdict: INCONCLUSIVE", scored.stdout)
        self.assertIn("Benchmark report", report.read_text())
        self.assertEqual(json.loads(result_json.read_text())["verdict"], "INCONCLUSIVE")

    def test_run_benchmark_failure_negative(self) -> None:
        """Scenario: benchmark/run/e2e/negative"""
        pack = self.build_pack("fail-pack")
        spec = self.root / "spec.json"
        spec.write_text(
            '{"benchmark_id":"b","proposal_sessions":["s2"]}', encoding="utf-8"
        )
        baseline = self.root / "baseline"
        candidate = self.root / "candidate"
        baseline.mkdir()
        candidate.mkdir()
        out = self.root / "evidence"
        result = self.run_cli(
            RUN,
            "--spec",
            str(spec),
            "--case-pack",
            str(pack),
            "--candidate",
            str(candidate),
            "--baseline",
            str(baseline),
            "--adapter",
            "false",
            "--output",
            str(out),
        )
        self.assertEqual(result.returncode, 1)
        report = self.root / "report.md"
        result_json = self.root / "report.json"
        scored = self.run_cli(
            SCORE,
            "--spec",
            str(spec),
            "--evidence",
            str(out),
            "--output",
            str(report),
            "--json",
            str(result_json),
        )
        self.assertEqual(scored.returncode, 0)
        self.assertIn("verdict: BLOCKED", scored.stdout)
        existing = self.run_cli(
            SCORE,
            "--spec",
            str(spec),
            "--evidence",
            str(out),
            "--output",
            str(report),
            "--json",
            str(self.root / "other.json"),
        )
        self.assertEqual(existing.returncode, 2)

    def test_run_benchmark_refusal_helpers(self) -> None:
        """Scenario: benchmark/run/e2e/negative"""
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.load_spec(self.root / "none")
        bad = self.root / "bad.md"
        bad.write_text("x", encoding="utf-8")
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.load_spec(bad)
        pack = self.root / "pack"
        pack.mkdir()
        (pack / "manifest.json").write_text("{bad", encoding="utf-8")
        (pack / "cases.jsonl").write_text("", encoding="utf-8")
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.read_cases(pack)
        (pack / "manifest.json").write_text('{"case_count":1}', encoding="utf-8")
        (pack / "cases.jsonl").write_text("{bad}\n", encoding="utf-8")
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.read_cases(pack)
        (pack / "cases.jsonl").write_text("[]\n", encoding="utf-8")
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.read_cases(pack)
        (pack / "cases.jsonl").write_text(
            '{"id":"../x","expected":"e"}\n', encoding="utf-8"
        )
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.read_cases(pack)
        (pack / "cases.jsonl").write_text('{"id":"c1"}\n', encoding="utf-8")
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.read_cases(pack)
        (pack / "cases.jsonl").write_text(
            '{"id":"c1","expected":"e"}\n', encoding="utf-8"
        )
        loaded = run_benchmark.read_cases(pack)
        self.assertEqual(loaded[0]["id"], "c1")
        case_file = self.root / "case.json"
        case_file.write_text("{}", encoding="utf-8")
        case = {"id": "c1"}
        statuses = [
            run_benchmark.execute_case(
                [sys.executable, "-c", "print('{bad')"],
                case,
                case_file,
                "candidate",
                self.root,
                self.root,
                5,
            ),
            run_benchmark.execute_case(
                [sys.executable, "-c", "print('{}')"],
                case,
                case_file,
                "candidate",
                self.root,
                self.root,
                5,
            ),
            run_benchmark.execute_case(
                [sys.executable, "-c", "import time;time.sleep(1)"],
                case,
                case_file,
                "candidate",
                self.root,
                self.root,
                0.01,
            ),
            run_benchmark.execute_case(
                ["/no/such/adapter"],
                case,
                case_file,
                "candidate",
                self.root,
                self.root,
                5,
            ),
        ]
        self.assertEqual(
            [item["status"] for item in statuses],
            ["malformed", "malformed", "timeout", "adapter-error"],
        )
        with redirect_stderr(io.StringIO()):
            self.assertEqual(
                run_benchmark.run(
                    [
                        "--spec",
                        str(bad),
                        "--case-pack",
                        str(pack),
                        "--candidate",
                        str(self.root),
                        "--baseline",
                        str(self.root),
                        "--adapter",
                        "x",
                        "--output",
                        str(self.root / "o"),
                    ]
                ),
                2,
            )
            self.assertEqual(
                run_benchmark.run(
                    [
                        "--spec",
                        str(bad),
                        "--case-pack",
                        str(pack),
                        "--candidate",
                        str(self.root),
                        "--baseline",
                        str(self.root),
                        "--adapter",
                        "x",
                        "--output",
                        str(self.root / "o"),
                        "--timeout",
                        "0",
                    ]
                ),
                2,
            )
        original_open = Path.open

        def failing_open(self: Path, *args: object, **kwargs: object) -> object:
            if self.name == "run.json":
                raise OSError("disk full")
            return original_open(self, *args, **kwargs)

        spec = self.root / "spec.json"
        spec.write_text('{"benchmark_id":"b"}', encoding="utf-8")
        out = self.root / "cleanup"
        with patch.object(Path, "open", failing_open), redirect_stderr(io.StringIO()):
            self.assertEqual(
                run_benchmark.run(
                    [
                        "--spec",
                        str(spec),
                        "--case-pack",
                        str(pack),
                        "--candidate",
                        str(self.root),
                        "--baseline",
                        str(self.root),
                        "--adapter",
                        "true",
                        "--output",
                        str(out),
                    ]
                ),
                2,
            )
        self.assertFalse(out.exists())
        fenced_bad = self.root / "fenced-bad.md"
        fenced_bad.write_text("```json\n{x}\n```", encoding="utf-8")
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.load_spec(fenced_bad)
        array_spec = self.root / "array-spec.json"
        array_spec.write_text("[]", encoding="utf-8")
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.load_spec(array_spec)
        missing_pack = self.root / "missing-pack"
        missing_pack.mkdir()
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.read_cases(missing_pack)
        bad_manifest_pack = self.root / "bad-manifest-pack"
        bad_manifest_pack.mkdir()
        (bad_manifest_pack / "manifest.json").write_text("[]", encoding="utf-8")
        (bad_manifest_pack / "cases.jsonl").write_text("", encoding="utf-8")
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.read_cases(bad_manifest_pack)
        (bad_manifest_pack / "manifest.json").write_text(
            '{"case_count": 1}', encoding="utf-8"
        )
        (bad_manifest_pack / "cases.jsonl").write_text(
            '\n{"id":"c1","expected":"e"}\n', encoding="utf-8"
        )
        self.assertEqual(run_benchmark.read_cases(bad_manifest_pack)[0]["id"], "c1")
        (bad_manifest_pack / "manifest.json").write_text(
            '{"case_count": 2}', encoding="utf-8"
        )
        with self.assertRaises(run_benchmark.Refusal):
            run_benchmark.read_cases(bad_manifest_pack)
        (bad_manifest_pack / "manifest.json").write_text(
            '{"case_count": 1}', encoding="utf-8"
        )
        spec_ok = self.root / "run-spec.json"
        spec_ok.write_text('{"benchmark_id":"b"}', encoding="utf-8")
        dir_ok = self.root / "dir-ok"
        dir_ok.mkdir()
        existing_out = self.root / "run-existing"
        existing_out.mkdir()
        with redirect_stderr(io.StringIO()):
            self.assertEqual(
                run_benchmark.run(
                    [
                        "--spec",
                        str(spec_ok),
                        "--case-pack",
                        str(bad_manifest_pack),
                        "--candidate",
                        str(dir_ok),
                        "--baseline",
                        str(dir_ok),
                        "--adapter",
                        "true",
                        "--output",
                        str(existing_out),
                    ]
                ),
                2,
            )
            self.assertEqual(
                run_benchmark.run(
                    [
                        "--spec",
                        str(spec_ok),
                        "--case-pack",
                        str(bad_manifest_pack),
                        "--candidate",
                        str(dir_ok),
                        "--baseline",
                        str(self.root / "no-dir"),
                        "--adapter",
                        "true",
                        "--output",
                        str(self.root / "run-dir-out"),
                    ]
                ),
                2,
            )
            self.assertEqual(
                run_benchmark.run(
                    [
                        "--spec",
                        str(spec_ok),
                        "--case-pack",
                        str(bad_manifest_pack),
                        "--candidate",
                        str(dir_ok),
                        "--baseline",
                        str(dir_ok),
                        "--adapter",
                        "   ",
                        "--output",
                        str(self.root / "run-empty-adapter"),
                    ]
                ),
                2,
            )

    def test_score_positive_and_negative_helpers(self) -> None:
        """Scenario: benchmark/score/e2e/positive

        Scenario: benchmark/score/e2e/negative
        """
        with self.assertRaises(score_benchmark.Refusal):
            score_benchmark.load_spec(self.root / "none")
        bad = self.root / "bad.md"
        bad.write_text("x", encoding="utf-8")
        with self.assertRaises(score_benchmark.Refusal):
            score_benchmark.load_spec(bad)
        invalid = self.root / "invalid.md"
        invalid.write_text("```json\n{x}\n```", encoding="utf-8")
        with self.assertRaises(score_benchmark.Refusal):
            score_benchmark.load_spec(invalid)
        array = self.root / "array.json"
        array.write_text("[]", encoding="utf-8")
        with self.assertRaises(score_benchmark.Refusal):
            score_benchmark.load_spec(array)
        good = self.root / "good.json"
        good.write_text('{"benchmark_id":"b"}', encoding="utf-8")
        self.assertEqual(score_benchmark.load_spec(good), {"benchmark_id": "b"})
        evidence = self.root / "evidence"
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
        verdict, rows, reasons = score_benchmark.evaluate(
            {"proposal_sessions": ["p"]}, evidence
        )
        self.assertEqual(verdict, "INCONCLUSIVE")
        self.assertIn(
            "No blocking reasons",
            score_benchmark.report_text(verdict, rows, reasons, {"benchmark_id": "b"}),
        )
        (evidence / "run.json").write_text('{"cases": []}', encoding="utf-8")
        with self.assertRaises(score_benchmark.Refusal):
            score_benchmark.evaluate({"proposal_sessions": []}, evidence)
        (evidence / "run.json").write_text('{"cases": [1]}', encoding="utf-8")
        with self.assertRaises(score_benchmark.Refusal):
            score_benchmark.evaluate({"proposal_sessions": []}, evidence)
        (evidence / "run.json").write_text(
            '{"cases": [{"id": "c", "expected": "e"}]}', encoding="utf-8"
        )
        with self.assertRaises(score_benchmark.Refusal):
            score_benchmark.evaluate({"proposal_sessions": "bad"}, evidence)
        (evidence / "run.json").write_text('{"cases": []}', encoding="utf-8")
        with redirect_stderr(io.StringIO()):
            self.assertEqual(
                score_benchmark.run(
                    [
                        "--spec",
                        str(good),
                        "--evidence",
                        str(evidence),
                        "--output",
                        str(self.root / "r.md"),
                        "--json",
                        str(self.root / "r.json"),
                    ]
                ),
                2,
            )
        original_open = Path.open

        def failing_open(self: Path, *args: object, **kwargs: object) -> object:
            if self.name == "x.json":
                raise OSError("disk full")
            return original_open(self, *args, **kwargs)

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
        with patch.object(Path, "open", failing_open), redirect_stderr(io.StringIO()):
            self.assertEqual(
                score_benchmark.run(
                    [
                        "--spec",
                        str(good),
                        "--evidence",
                        str(evidence),
                        "--output",
                        str(self.root / "x.md"),
                        "--json",
                        str(self.root / "x.json"),
                    ]
                ),
                2,
            )
        self.assertFalse((self.root / "x.md").exists())
        with self.assertRaises(score_benchmark.Refusal):
            score_benchmark.read_json(self.root / "missing-evidence.json")
        bad_run = self.root / "bad-run"
        bad_run.mkdir()
        (bad_run / "run.json").write_text('{"cases": {}}', encoding="utf-8")
        with self.assertRaises(score_benchmark.Refusal):
            score_benchmark.evaluate({"proposal_sessions": []}, bad_run)
        (bad_run / "run.json").write_text(
            '{"cases": [{"id": "c1", "expected": 1}]}', encoding="utf-8"
        )
        with self.assertRaises(score_benchmark.Refusal):
            score_benchmark.evaluate({"proposal_sessions": []}, bad_run)
        (bad_run / "run.json").write_text(
            json.dumps(
                {
                    "cases": [
                        {
                            "id": "c1",
                            "source_session": "p",
                            "expected": "e",
                            "held_out": False,
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        verdict, rows, reasons = score_benchmark.evaluate(
            {"proposal_sessions": ["p"]}, bad_run
        )
        self.assertEqual(verdict, "BLOCKED")
        self.assertFalse(rows[0]["baseline_passed"])
        self.assertTrue(any("overlaps proposal" in reason for reason in reasons))
        self.assertTrue(any("not held out" in reason for reason in reasons))
        (bad_run / "run.json").write_text(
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
            target = bad_run / "evidence" / arm / "c1.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('{"case_id":"wrong"}', encoding="utf-8")
        verdict, rows, reasons = score_benchmark.evaluate(
            {"proposal_sessions": ["p"]}, bad_run
        )
        self.assertEqual(verdict, "BLOCKED")
        self.assertTrue(any("malformed" in reason for reason in reasons))
        (bad_run / "evidence" / "baseline" / "c1.json").write_text(
            '{"case_id":"c1","status":"ok","answer":"e"}', encoding="utf-8"
        )
        (bad_run / "evidence" / "candidate" / "c1.json").write_text(
            '{"case_id":"c1","status":"failed","answer":null}', encoding="utf-8"
        )
        verdict, rows, reasons = score_benchmark.evaluate(
            {"proposal_sessions": ["p"]}, bad_run
        )
        self.assertEqual(verdict, "REJECT")
        self.assertTrue(any("deterministic regression" in reason for reason in reasons))
        (bad_run / "evidence" / "baseline" / "c1.json").write_text(
            '{"case_id":"c1","status":"ok","answer":"wrong"}', encoding="utf-8"
        )
        (bad_run / "evidence" / "candidate" / "c1.json").write_text(
            '{"case_id":"c1","status":"ok","answer":"e"}', encoding="utf-8"
        )
        verdict, _rows, _reasons = score_benchmark.evaluate(
            {"proposal_sessions": ["p"]}, bad_run
        )
        self.assertEqual(verdict, "ACCEPT")
        with redirect_stderr(io.StringIO()):
            self.assertEqual(
                score_benchmark.run(
                    [
                        "--spec",
                        str(good),
                        "--evidence",
                        str(self.root / "no-evidence"),
                        "--output",
                        str(self.root / "no-evidence.md"),
                        "--json",
                        str(self.root / "no-evidence.json"),
                    ]
                ),
                2,
            )

    def test_workspace_replay_positive_and_negative(self) -> None:
        """Scenario: benchmark/replay/e2e/positive"""
        source = self.root / "source"
        source.mkdir()
        (source / "a.txt").write_text("hi", encoding="utf-8")
        (source / "link.txt").symlink_to(source / "a.txt")
        manifest = self.root / "manifest.json"
        manifest.write_text(
            json.dumps(
                {
                    "source_root": str(source),
                    "files": ["a.txt"],
                    "adapter": "sh -c 'printf changed > a.txt; touch b.txt'",
                }
            ),
            encoding="utf-8",
        )
        out = self.root / "replay"
        result = self.run_cli(REPLAY, "--manifest", str(manifest), "--output", str(out))
        self.assertEqual(result.returncode, 0, result.stderr)
        replay = json.loads((out / "result.json").read_text())
        self.assertTrue(replay["cleanup_verified"])
        self.assertEqual(replay["changed"], ["a.txt"])
        self.assertEqual(replay["created"], ["b.txt"])
        again = self.run_cli(REPLAY, "--manifest", str(manifest), "--output", str(out))
        self.assertEqual(again.returncode, 2)
        for unsafe in ("/abs", "../x", "", "link.txt"):
            manifest.write_text(
                json.dumps({"source_root": str(source), "files": [unsafe]}),
                encoding="utf-8",
            )
            refused = self.run_cli(
                REPLAY,
                "--manifest",
                str(manifest),
                "--output",
                str(self.root / "bad-out"),
            )
            self.assertEqual(refused.returncode, 2)
        (source / "dir").mkdir()
        manifest.write_text(
            json.dumps({"source_root": str(source), "files": ["dir"]}), encoding="utf-8"
        )
        self.assertEqual(
            self.run_cli(
                REPLAY,
                "--manifest",
                str(manifest),
                "--output",
                str(self.root / "bad-out"),
            ).returncode,
            2,
        )
        with self.assertRaises(workspace_replay.Refusal):
            workspace_replay.load_manifest(self.root / "none")
        bad_manifest = self.root / "bad.json"
        bad_manifest.write_text("{bad", encoding="utf-8")
        with self.assertRaises(workspace_replay.Refusal):
            workspace_replay.load_manifest(bad_manifest)
        bad_manifest.write_text("[]", encoding="utf-8")
        with self.assertRaises(workspace_replay.Refusal):
            workspace_replay.load_manifest(bad_manifest)
        for payload in (
            {"source_root": "x", "files": []},
            {"source_root": "x", "files": [1]},
            {"source_root": "x", "files": ["a"], "adapter": 1},
        ):
            bad_manifest.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(workspace_replay.Refusal):
                workspace_replay.load_manifest(bad_manifest)
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("secret", encoding="utf-8")
        (source / "linkdir").symlink_to(outside)
        manifest.write_text(
            json.dumps({"source_root": str(source), "files": ["linkdir/secret.txt"]}),
            encoding="utf-8",
        )
        self.assertEqual(
            self.run_cli(
                REPLAY,
                "--manifest",
                str(manifest),
                "--output",
                str(self.root / "escape-out"),
            ).returncode,
            2,
        )
        manifest.write_text(
            json.dumps({"source_root": str(self.root / "no-root"), "files": ["a.txt"]}),
            encoding="utf-8",
        )
        self.assertEqual(
            self.run_cli(
                REPLAY,
                "--manifest",
                str(manifest),
                "--output",
                str(self.root / "no-root-out"),
            ).returncode,
            2,
        )
        manifest.write_text(
            json.dumps(
                {
                    "source_root": str(source),
                    "files": ["a.txt"],
                    "adapter": "mkdir created-dir",
                }
            ),
            encoding="utf-8",
        )
        self.assertEqual(
            self.run_cli(
                REPLAY,
                "--manifest",
                str(manifest),
                "--output",
                str(self.root / "dir-out"),
            ).returncode,
            0,
        )

    def test_workspace_replay_adapter_statuses(self) -> None:
        """Scenario: benchmark/replay/e2e/negative"""
        source = self.root / "source"
        source.mkdir()
        (source / "a.txt").write_text("hi", encoding="utf-8")
        manifest = self.root / "manifest.json"
        for index, (adapter, expected) in enumerate(
            (
                ("false", "failed"),
                ("sleep 1", "timeout"),
                ("/no/such/adapter", "adapter-error"),
            )
        ):
            manifest.write_text(
                json.dumps(
                    {"source_root": str(source), "files": ["a.txt"], "adapter": adapter}
                ),
                encoding="utf-8",
            )
            out = self.root / f"replay-{index}"
            result = self.run_cli(
                REPLAY,
                "--manifest",
                str(manifest),
                "--output",
                str(out),
                "--timeout",
                "0.05",
            )
            self.assertEqual(result.returncode, 0)
            self.assertEqual(
                json.loads((out / "result.json").read_text())["adapter"]["status"],
                expected,
            )
        with redirect_stderr(io.StringIO()):
            self.assertEqual(
                workspace_replay.run(
                    [
                        "--manifest",
                        str(manifest),
                        "--output",
                        str(self.root / "o"),
                        "--timeout",
                        "0",
                    ]
                ),
                2,
            )
        original_open = Path.open

        def failing_open(self: Path, *args: object, **kwargs: object) -> object:
            if self.name == "result.json":
                raise OSError("disk full")
            return original_open(self, *args, **kwargs)

        manifest.write_text(
            json.dumps({"source_root": str(source), "files": ["a.txt"]}),
            encoding="utf-8",
        )
        out = self.root / "cleanup"
        with patch.object(Path, "open", failing_open), redirect_stderr(io.StringIO()):
            self.assertEqual(
                workspace_replay.run(
                    ["--manifest", str(manifest), "--output", str(out)]
                ),
                2,
            )
        self.assertFalse(out.exists())

        def failing_after_create(self: Path, *args: object, **kwargs: object) -> object:
            if self.name == "result.json":
                original_open(self, "x", encoding="utf-8").close()
                raise OSError("disk full")
            return original_open(self, *args, **kwargs)

        out = self.root / "cleanup-created"
        with (
            patch.object(Path, "open", failing_after_create),
            redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(
                workspace_replay.run(
                    ["--manifest", str(manifest), "--output", str(out)]
                ),
                2,
            )
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
