# ruff: noqa: CPY001, EM101, EM102, TRY003, TRY301, T201, S603, PLR0913, PLR0917, C901, PLR0915, PLR0912, N818, PERF401, E501, D401, B007, RUF100, INP001, PLR0911, S101
# mypy: disable-error-code="misc,var-annotated,arg-type,index"
"""Run a contract-probe benchmark without exposing oracle checks to the adapter."""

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

CASE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


class Refusal(Exception):
    """The probe run contract cannot be satisfied."""


def read_json(path: Path) -> object:
    """Read one JSON document or refuse."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise Refusal(f"cannot read {path}: {error}") from error


def read_cases(case_pack: Path) -> dict[str, object]:
    """Read and validate the visible probe pack."""
    manifest = read_json(case_pack / "manifest.json")
    if (
        not isinstance(manifest, dict)
        or manifest.get("schema") != "benchmark-probe-pack/v1"
    ):
        raise Refusal("unsupported probe pack schema")
    count = manifest.get("case_count")
    if not isinstance(count, int) or count < 1:
        raise Refusal("manifest must carry a positive integer case_count")
    try:
        text = (case_pack / "cases.jsonl").read_text(encoding="utf-8")
    except OSError as error:
        raise Refusal(f"cannot read cases.jsonl: {error}") from error
    cases: list[dict[str, object]] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            case = json.loads(line)
        except json.JSONDecodeError as error:
            raise Refusal(f"invalid case JSON: {error}") from error
        if not isinstance(case, dict):
            raise Refusal("each case must be an object")
        identifier = case.get("id")
        if not isinstance(identifier, str) or not CASE_ID.fullmatch(identifier):
            raise Refusal(f"unsafe case id: {identifier!r}")
        if case.get("lane") != "contract-probe":
            raise Refusal("probe pack contains non-probe case")
        if not isinstance(case.get("input"), dict):
            raise Refusal("case input must be an object")
        cases.append(case)
    if len(cases) != count:
        raise Refusal("manifest case_count does not match cases")
    return manifest


def invoke_adapter(
    adapter: list[str],
    case: dict[str, object],
    arm: str,
    arm_dir: Path,
    candidate: Path,
    baseline: Path,
    timeout: float,
    workspace: Path,
) -> dict[str, object]:
    """Run one arm with a visible envelope in a fresh workspace."""
    visible = {
        "schema": "benchmark-case/v2",
        "id": case["id"],
        "lane": "contract-probe",
        "input": case["input"],
        "timeout_seconds": timeout,
    }
    workspace.parent.mkdir(parents=True, exist_ok=True)
    case_path = workspace.parent / "visible-case.json"
    result_path = workspace.parent / "adapter-result.json"
    case_path.write_text(json.dumps(visible, sort_keys=True), encoding="utf-8")
    environment = dict(
        os.environ,
        BENCHMARK_ARM=arm,
        BENCHMARK_ARM_DIR=str(arm_dir),
        BENCHMARK_CANDIDATE=str(candidate),
        BENCHMARK_BASELINE=str(baseline),
        BENCHMARK_CASE_ID=str(case["id"]),
        BENCHMARK_LANE="contract-probe",
    )
    command = [
        *adapter,
        "--case",
        str(case_path),
        "--result",
        str(result_path),
        "--workspace",
        str(workspace),
    ]
    try:
        completed = subprocess.run(
            command,
            env=environment,
            capture_output=True,
            text=True,
            timeout=timeout + 5,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"case_id": case["id"], "arm": arm, "status": "timeout"}
    except OSError as error:
        return {
            "case_id": case["id"],
            "arm": arm,
            "status": "adapter-error",
            "error": str(error),
        }
    if completed.returncode != 0:
        return {
            "case_id": case["id"],
            "arm": arm,
            "status": "failed",
            "exit_status": completed.returncode,
            "error": completed.stderr[-TEXT_LIMIT:],
        }
    if not result_path.is_file():
        return {"case_id": case["id"], "arm": arm, "status": "malformed"}
    try:
        result = json.loads(result_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"case_id": case["id"], "arm": arm, "status": "malformed"}
    if not isinstance(result, dict) or result.get("case_id") != case["id"]:
        return {"case_id": case["id"], "arm": arm, "status": "malformed"}
    return result


TEXT_LIMIT = 2000


def run(argv: list[str]) -> int:
    """Execute every case and arm, writing evidence exclusively."""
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
            raise Refusal("output already exists")
        spec = read_json(args.spec)
        if not isinstance(spec, dict):
            raise Refusal("specification must be a JSON object")
        read_cases(args.case_pack)
        for label, path in (("candidate", args.candidate), ("baseline", args.baseline)):
            if not path.is_dir():
                raise Refusal(f"{label} directory does not exist: {path}")
        adapter = shlex.split(args.adapter)
        if not adapter:
            raise Refusal("adapter command is empty")
        manifest = read_cases(args.case_pack)
        cases = [
            json.loads(line)
            for line in (args.case_pack / "cases.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip()
        ]
        proposal = spec.get("proposal_sessions", [])
        if not isinstance(proposal, list):
            raise Refusal("proposal_sessions must be a list")
        meta: list[dict[str, object]] = []
        statuses: list[dict[str, object]] = []
        args.output.mkdir(parents=True, exist_ok=False)
        try:
            for case in cases:
                source = str(case.get("source_session", ""))
                meta.append(
                    {
                        "id": case["id"],
                        "source_session": source,
                        "held_out": bool(manifest.get("held_out", False)),
                    }
                )
                for arm, directory in (
                    ("baseline", args.baseline),
                    ("candidate", args.candidate),
                ):
                    with tempfile.TemporaryDirectory(prefix="probe-case-") as scratch:
                        root = Path(scratch)
                        workspace = root / "workspace"
                        evidence = invoke_adapter(
                            adapter,
                            case,
                            arm,
                            directory,
                            args.candidate,
                            args.baseline,
                            args.timeout,
                            workspace,
                        )
                    target = args.output / "evidence" / arm / f"{case['id']}.json"
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open("x", encoding="utf-8") as stream:
                        json.dump(evidence, stream, indent=2, sort_keys=True)
                        stream.write("\n")
                    statuses.append(evidence)
            record = {
                "schema": "benchmark-probe-evidence/v1",
                "benchmark_id": spec.get("benchmark_id", ""),
                "case_count": len(cases),
                "cases": meta,
                "statuses": statuses,
                "complete": all(item.get("status") == "ok" for item in statuses),
            }
            with (args.output / "run.json").open("x", encoding="utf-8") as stream:
                json.dump(record, stream, indent=2, sort_keys=True)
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
    ok = sum(1 for item in statuses if item.get("status") == "ok")
    print(f"probe run: {ok}/{len(statuses)} ok")
    return 0 if record["complete"] else 1


def main() -> int:
    """Run from process arguments."""
    return run(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
