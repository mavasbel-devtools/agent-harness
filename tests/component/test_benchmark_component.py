# ruff: noqa: CPY001, PT009, PT027, E501, D400, D415, EM101, TRY003, PLR2004, S603, S101, PT018, FBT001, FBT002, FBT003, SIM117, RUF100
# mypy: disable-error-code="misc,attr-defined,call-overload,no-any-return"
"""Component scenarios for the coding-benchmark scripts with isolated files."""

from __future__ import annotations

import importlib.util
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "opencode/skills/coding-benchmark/scripts"


def load_module(name: str, filename: str) -> object:
    """Load one benchmark script as a module."""
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_cases = load_module("component_bench_build_cases", "build_cases.py")
run_benchmark = load_module("component_bench_run_benchmark", "run_benchmark.py")
score_benchmark = load_module("component_bench_score_benchmark", "score_benchmark.py")
workspace_replay = load_module(
    "component_bench_workspace_replay", "workspace_replay.py"
)


def snapshot(path: Path, include_case: bool = True) -> None:
    """Create a snapshot fixture with or without one decision point."""
    connection = sqlite3.connect(path)
    connection.execute("create table session (id text, parent_id text, title text)")
    connection.execute(
        "create table message (id text, session_id text, seq int, type text, text text)"
    )
    connection.execute("create table part (message_id text, ordinal int)")
    if include_case:
        connection.execute("insert into session values ('s1', null, 'T')")
        connection.execute(
            "insert into message values ('m1','s1',1,'user','AKIA1234567890ABCDEF')"
        )
        connection.execute("insert into message values ('m2','s1',2,'assistant','ok')")
    connection.commit()
    connection.close()


class BenchmarkComponentTests(unittest.TestCase):
    """Use cases over real temporary files and controlled adapters."""

    def setUp(self) -> None:
        """Create a temporary directory owned by the test."""
        self.temporary = tempfile.TemporaryDirectory(prefix="benchmark-component-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def test_redact_positive(self) -> None:
        """Scenario: benchmark/redact/component/positive"""
        self.assertEqual(build_cases.redact("x /home/alice/y"), "x <redacted>/y")

    def test_redact_negative(self) -> None:
        """Scenario: benchmark/redact/component/negative"""
        self.assertEqual(len(build_cases.redact("y" * 3000)), 2000)

    def test_cases_positive(self) -> None:
        """Scenario: benchmark/cases/component/positive"""
        source = self.root / "snapshot.db"
        snapshot(source)
        out = self.root / "pack"
        self.assertEqual(
            build_cases.run(
                [
                    "--snapshot",
                    str(source),
                    "--output",
                    str(out),
                    "--exclude-session",
                    "p",
                ]
            ),
            0,
        )
        self.assertEqual(len((out / "cases.jsonl").read_text().splitlines()), 1)

    def test_cases_negative(self) -> None:
        """Scenario: benchmark/cases/component/negative"""
        source = self.root / "snapshot.db"
        snapshot(source, include_case=False)
        self.assertEqual(
            build_cases.run(
                ["--snapshot", str(source), "--output", str(self.root / "pack")]
            ),
            2,
        )

    def pack(self) -> Path:
        """Build one small pack for run and score scenarios."""
        source = self.root / "snapshot.db"
        snapshot(source)
        out = self.root / "pack"
        self.assertEqual(
            build_cases.run(
                [
                    "--snapshot",
                    str(source),
                    "--output",
                    str(out),
                    "--exclude-session",
                    "p",
                ]
            ),
            0,
        )
        return out

    def test_run_positive(self) -> None:
        """Scenario: benchmark/run/component/positive"""
        pack = self.pack()
        spec = self.root / "spec.json"
        spec.write_text('{"benchmark_id":"b"}', encoding="utf-8")
        out = self.root / "evidence"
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
            1,
        )
        self.assertTrue((out / "run.json").exists())

    def test_run_negative(self) -> None:
        """Scenario: benchmark/run/component/negative"""
        pack = self.pack()
        spec = self.root / "spec.json"
        spec.write_text('{"benchmark_id":"b"}', encoding="utf-8")
        self.assertEqual(
            run_benchmark.run(
                [
                    "--spec",
                    str(spec),
                    "--case-pack",
                    str(pack),
                    "--candidate",
                    str(self.root / "missing"),
                    "--baseline",
                    str(self.root),
                    "--adapter",
                    "true",
                    "--output",
                    str(self.root / "e"),
                ]
            ),
            2,
        )

    def test_score_positive(self) -> None:
        """Scenario: benchmark/score/component/positive"""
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
            path = evidence / "evidence" / arm / "c1.json"
            path.parent.mkdir(parents=True)
            path.write_text(
                json.dumps({"case_id": "c1", "status": "ok", "answer": "e"}),
                encoding="utf-8",
            )
        verdict, _, _ = score_benchmark.evaluate({"proposal_sessions": ["p"]}, evidence)
        self.assertEqual(verdict, "INCONCLUSIVE")

    def test_score_negative(self) -> None:
        """Scenario: benchmark/score/component/negative"""
        evidence = self.root / "evidence"
        evidence.mkdir()
        (evidence / "run.json").write_text(
            json.dumps(
                {
                    "cases": [
                        {
                            "id": "c1",
                            "source_session": "p",
                            "expected": "e",
                            "held_out": True,
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        verdict, _, reasons = score_benchmark.evaluate(
            {"proposal_sessions": ["p"]}, evidence
        )
        self.assertEqual(verdict, "BLOCKED")
        self.assertTrue(reasons)

    def test_replay_positive(self) -> None:
        """Scenario: benchmark/replay/component/positive"""
        source = self.root / "source"
        source.mkdir()
        (source / "a.txt").write_text("a", encoding="utf-8")
        manifest = self.root / "manifest.json"
        manifest.write_text(
            json.dumps({"source_root": str(source), "files": ["a.txt"]}),
            encoding="utf-8",
        )
        self.assertEqual(
            workspace_replay.run(
                ["--manifest", str(manifest), "--output", str(self.root / "out")]
            ),
            0,
        )

    def test_replay_negative(self) -> None:
        """Scenario: benchmark/replay/component/negative"""
        source = self.root / "source"
        source.mkdir()
        manifest = self.root / "manifest.json"
        manifest.write_text(
            json.dumps({"source_root": str(source), "files": ["../escape"]}),
            encoding="utf-8",
        )
        self.assertEqual(
            workspace_replay.run(
                ["--manifest", str(manifest), "--output", str(self.root / "out")]
            ),
            2,
        )


if __name__ == "__main__":
    unittest.main()
