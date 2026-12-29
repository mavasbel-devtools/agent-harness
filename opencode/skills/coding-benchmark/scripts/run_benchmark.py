# ruff: noqa: CPY001, INP001, EM101, EM102, TRY003, TRY301, T201, S603, S311, PLR0913, PLR0917, C901, PLR0915, PLR0912, N818, PERF401, E501, D401, B007, RUF100
# mypy: disable-error-code="misc"
"""Run a frozen benchmark case pack against baseline and candidate harnesses."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

CASE_ID = re.compile(r"^[A-Za-z0-9_-]+$")
FENCED = re.compile(r"```json\s*(\{.*?\})\s*```", re.DOTALL)


class Refusal(Exception):
    """The benchmark cannot start or finish without violating its contract."""


def load_spec(path: Path) -> dict[str, object]:
    """Read a JSON benchmark specification or its fenced JSON block."""
    if not path.is_file():
        raise Refusal(f"specification does not exist: {path}")
    text = path.read_text(encoding="utf-8")
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        match = FENCED.search(text)
        if not match:
            raise Refusal(f"specification has no JSON object: {path}") from None
        try:
            value = json.loads(match.group(1))
        except json.JSONDecodeError as error:
            raise Refusal(f"invalid specification JSON: {error}") from error
    if not isinstance(value, dict):
        raise Refusal("specification must be a JSON object")
    return value


def read_cases(case_pack: Path) -> list[dict[str, object]]:
    """Read and validate the frozen case-pack contract."""
    manifest_path = case_pack / "manifest.json"
    cases_path = case_pack / "cases.jsonl"
    if not manifest_path.is_file() or not cases_path.is_file():
        raise Refusal("case pack lacks manifest.json or cases.jsonl")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise Refusal(f"invalid manifest JSON: {error}") from error
    if not isinstance(manifest, dict) or not isinstance(
        manifest.get("case_count"), int
    ):
        raise Refusal("manifest must carry an integer case_count")
    cases = []
    for line in cases_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            case = json.loads(line)
        except json.JSONDecodeError as error:
            raise Refusal(f"invalid case JSON: {error}") from error
        if not isinstance(case, dict):
            raise Refusal("each case must be a JSON object")
        identifier = case.get("id")
        if not isinstance(identifier, str) or not CASE_ID.fullmatch(identifier):
            raise Refusal(f"unsafe case id: {identifier!r}")
        if not isinstance(case.get("expected"), str):
            raise Refusal(f"case {identifier} lacks a string expected answer")
        cases.append(case)
    if len(cases) != manifest["case_count"] or not cases:
        raise Refusal("manifest case_count does not match non-empty cases")
    return cases


def execute_case(
    adapter: list[str],
    case: dict[str, object],
    case_path: Path,
    arm: str,
    candidate: Path,
    baseline: Path,
    timeout: float,
) -> dict[str, object]:
    """Run one arm in a fresh scratch workspace and return its evidence."""
    environment = dict(
        os.environ,
        BENCHMARK_CANDIDATE=str(candidate),
        BENCHMARK_BASELINE=str(baseline),
        BENCHMARK_CASE_ID=str(case["id"]),
        BENCHMARK_MODE=str(case.get("mode", "decision-point")),
    )
    try:
        result = subprocess.run(
            [*adapter, str(case_path)],
            cwd=case_path.parent,
            env=environment,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"case_id": case["id"], "arm": arm, "status": "timeout", "answer": None}
    except OSError as error:
        return {
            "case_id": case["id"],
            "arm": arm,
            "status": "adapter-error",
            "answer": None,
            "error": str(error),
        }
    evidence: dict[str, object] = {
        "case_id": case["id"],
        "arm": arm,
        "status": "failed",
        "exit_status": result.returncode,
        "answer": None,
    }
    if result.returncode != 0:
        evidence["error"] = result.stderr[-500:]
        return evidence
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError:
        evidence["status"] = "malformed"
        evidence["error"] = "adapter stdout is not JSON"
        return evidence
    if not isinstance(payload, dict) or not isinstance(payload.get("answer"), str):
        evidence["status"] = "malformed"
        evidence["error"] = "adapter JSON lacks string answer"
        return evidence
    evidence["status"] = "ok"
    evidence["answer"] = payload["answer"]
    return evidence


def run(argv: list[str]) -> int:
    """Parse arguments, execute all arms and write exclusive evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--case-pack", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--timeout", type=float, default=30.0)
    args = parser.parse_args(argv)
    try:
        if args.timeout <= 0:
            raise Refusal("timeout must be positive")
        if args.output.exists():
            raise Refusal(f"output already exists: {args.output}")
        spec = load_spec(args.spec)
        cases = read_cases(args.case_pack)
        for label, path in (
            ("candidate", args.candidate),
            ("baseline", args.baseline),
        ):
            if not path.is_dir():
                raise Refusal(f"{label} directory does not exist: {path}")
        adapter = shlex.split(args.adapter)
        if not adapter:
            raise Refusal("adapter command is empty")
        args.output.mkdir(parents=True, exist_ok=False)
        try:
            statuses: list[dict[str, object]] = []
            meta: list[dict[str, object]] = []
            for case in cases:
                meta.append(
                    {
                        "id": case["id"],
                        "source_session": case.get("source_session", ""),
                        "expected": case["expected"],
                        "held_out": bool(case.get("held_out", False)),
                    }
                )
                for arm, directory in (
                    ("baseline", args.baseline),
                    ("candidate", args.candidate),
                ):
                    with tempfile.TemporaryDirectory(
                        prefix="benchmark-case-"
                    ) as scratch:
                        case_path = Path(scratch) / "case.json"
                        visible = {
                            key: value
                            for key, value in case.items()
                            if key != "expected"
                        }
                        case_path.write_text(json.dumps(visible), encoding="utf-8")
                        evidence = execute_case(
                            adapter,
                            case,
                            case_path,
                            arm,
                            args.candidate,
                            args.baseline,
                            args.timeout,
                        )
                    target = args.output / "evidence" / arm / f"{case['id']}.json"
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open("x", encoding="utf-8") as stream:
                        json.dump(evidence, stream, indent=2, sort_keys=True)
                        stream.write("\n")
                    statuses.append(evidence)
            run_record = {
                "schema": "benchmark-evidence/v1",
                "benchmark_id": spec.get("benchmark_id", ""),
                "case_count": len(cases),
                "cases": meta,
                "statuses": statuses,
                "complete": all(item["status"] == "ok" for item in statuses),
            }
            with (args.output / "run.json").open("x", encoding="utf-8") as stream:
                json.dump(run_record, stream, indent=2, sort_keys=True)
                stream.write("\n")
        except (OSError, ValueError) as error:
            for path in sorted(args.output.rglob("*"), reverse=True):
                if path.is_dir():
                    path.rmdir()
                else:
                    path.unlink()
            args.output.rmdir()
            raise Refusal(f"cannot write evidence: {error}") from error
    except Refusal as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    ok = sum(1 for item in statuses if item["status"] == "ok")
    print(f"run: {ok}/{len(statuses)} ok")
    return 0 if run_record["complete"] else 1


def main() -> int:
    """Run from the process arguments."""
    return run(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
