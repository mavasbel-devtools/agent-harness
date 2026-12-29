# ruff: noqa: CPY001, INP001, EM101, EM102, TRY003, TRY301, T201, S603, S311, PLR0913, PLR0917, C901, PLR0915, PLR0912, N818, PERF401, E501, D401, B007, RUF100, PLR0911, S101
# mypy: disable-error-code="misc,var-annotated,arg-type,index"
"""Run one retrospective proposal through benchmark and gates to a decision."""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ADAPTER = SCRIPT_DIR.parent / "adapters" / "contract_probe.py"
ID = re.compile(r"^[A-Za-z0-9_-]+$")
CLASSES = ("keep", "improve", "cut", "create")
LANES = ("direct", "contract-probe", "decision-point", "workspace-replay")
BENCHMARK_VERDICTS = ("ACCEPT", "REJECT", "BLOCKED", "INCONCLUSIVE")
OUTPUT_LIMIT = 2000


class Refusal(Exception):
    """The proposal cannot enter the benchmark gate safely."""


def read_json(path: Path, label: str) -> dict[str, object]:
    """Read one JSON object or refuse."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise Refusal(f"cannot read {label}: {error}") from error
    if not isinstance(value, dict):
        raise Refusal(f"{label} must be a JSON object")
    return value


def text_list(value: object, label: str) -> list[str]:
    """Return a list of non-empty strings or refuse."""
    if not isinstance(value, list) or not all(
        isinstance(item, str) and item for item in value
    ):
        raise Refusal(f"{label} must be a list of non-empty strings")
    return list(value)


def resolve(base: Path, value: object, label: str) -> Path:
    """Resolve a proposal file path relative to the proposal document."""
    if not isinstance(value, str) or not value:
        raise Refusal(f"{label} must be a path string")
    path = Path(value)
    return path if path.is_absolute() else base / path


def load_proposal(path: Path) -> dict[str, object]:
    """Read and validate one proposal document."""
    proposal = read_json(path, "proposal")
    if proposal.get("schema") != "benchmark-proposal/v1":
        raise Refusal("unsupported proposal schema")
    identifier = proposal.get("proposal_id")
    if not isinstance(identifier, str) or not ID.fullmatch(identifier):
        raise Refusal(f"unsafe proposal id: {identifier!r}")
    if proposal.get("class") not in CLASSES:
        raise Refusal("proposal class is invalid")
    lane = proposal.get("lane")
    if lane not in LANES:
        raise Refusal(f"unsupported proposal lane: {lane!r}")
    sessions = text_list(proposal.get("proposal_sessions"), "proposal_sessions")
    if lane != "direct" and not sessions:
        raise Refusal("benchmarked proposal requires proposal_sessions")
    if not text_list(proposal.get("target_artifacts"), "target_artifacts"):
        raise Refusal("target_artifacts must not be empty")
    base = path.resolve().parent
    resolved: dict[str, object] = dict(proposal)
    resolved["lane"] = lane
    resolved["proposal_sessions"] = sessions
    if lane == "direct":
        reason = proposal.get("direct_reason")
        if not isinstance(reason, str) or not reason.strip():
            raise Refusal("direct lane requires direct_reason")
    # pragma: no mutate  equivalent: Eq_LtE: among the four allowed lane values only "contract-probe" is <= "contract-probe"
    if lane == "contract-probe":
        probe_config = resolve(base, proposal.get("probe_config"), "probe_config")
        spec_path = resolve(base, proposal.get("spec"), "spec")
        if not probe_config.is_file():
            raise Refusal("probe_config file does not exist")
        if not spec_path.is_file():
            raise Refusal("spec file does not exist")
        resolved["probe_config"] = probe_config
        resolved["spec"] = spec_path
    return resolved


def prepare_probe(
    proposal: dict[str, object], output: Path
) -> tuple[dict[str, object], Path]:
    """Bind proposal sessions into one frozen probe config and validate the spec."""
    config = read_json(proposal["probe_config"], "probe configuration")
    if config.get("schema") != "benchmark-probe-config/v1":
        raise Refusal("unsupported probe configuration schema")
    benchmark_id = config.get("benchmark_id")
    if not isinstance(benchmark_id, str) or not benchmark_id:
        raise Refusal("probe configuration lacks benchmark_id")
    sessions = text_list(proposal.get("proposal_sessions"), "proposal_sessions")
    existing = config.get("proposal_sessions", [])
    if existing and existing != sessions:
        raise Refusal("probe configuration proposal_sessions disagree with proposal")
    config["proposal_sessions"] = list(sessions)
    spec = read_json(Path(str(proposal["spec"])), "specification")
    if spec.get("proposal_sessions") != sessions:
        raise Refusal("specification proposal_sessions disagree with proposal")
    if spec.get("benchmark_id") != benchmark_id:
        raise Refusal("specification benchmark_id disagrees with probe configuration")
    path = output / "probe-config.json"
    with path.open("x", encoding="utf-8") as stream:
        json.dump(config, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return config, path


def call_script(name: str, argv: list[str]) -> subprocess.CompletedProcess[str]:
    """Run one sibling benchmark script and capture its result."""
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT_DIR / name), *argv],
        capture_output=True,
        text=True,
        check=False,
    )


def run_benchmark_lane(
    proposal: dict[str, object], output: Path, timeout: float
) -> tuple[str, list[str]]:
    """Build, run and score the contract-probe lane."""
    _config, config_path = prepare_probe(proposal, output)
    pack = output / "pack"
    built = call_script(
        "build_probes.py", ["--config", str(config_path), "--output", str(pack)]
    )
    if built.returncode != 0:
        return "BLOCKED", [
            f"build_probes failed: {built.stderr.strip()[-OUTPUT_LIMIT:]}"
        ]
    evidence = output / "evidence"
    ran = call_script(
        "run_probe_benchmark.py",
        [
            "--spec",
            str(proposal["spec"]),
            "--case-pack",
            str(pack),
            "--candidate",
            str(proposal["candidate"]),
            "--baseline",
            str(proposal["baseline"]),
            "--adapter",
            f"{sys.executable} -B {ADAPTER}",
            "--output",
            str(evidence),
            "--timeout",
            str(timeout),
        ],
    )
    if not evidence.is_dir():
        return "BLOCKED", [
            f"run_probe_benchmark failed: {ran.stderr.strip()[-OUTPUT_LIMIT:]}"
        ]
    report = output / "report.md"
    payload = output / "report.json"
    scored = call_script(
        "score_probe_benchmark.py",
        [
            "--spec",
            str(proposal["spec"]),
            "--case-pack",
            str(pack),
            "--evidence",
            str(evidence),
            "--output",
            str(report),
            "--json",
            str(payload),
        ],
    )
    if scored.returncode != 0 or not payload.is_file():
        return "BLOCKED", [
            f"score_probe_benchmark failed: {scored.stderr.strip()[-OUTPUT_LIMIT:]}"
        ]
    result = read_json(payload, "probe report")
    verdict = result.get("verdict")
    if verdict not in BENCHMARK_VERDICTS:
        return "BLOCKED", [f"invalid benchmark verdict: {verdict!r}"]
    reasons = result.get("reasons", [])
    return str(verdict), [str(reason) for reason in reasons] if isinstance(
        reasons, list
    ) else []


def run_gate(command: str, timeout: float) -> dict[str, object]:
    """Run one shell-free gate command and record its result."""
    try:
        result = subprocess.run(
            shlex.split(command),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"command": command, "ok": False, "exit_code": 124, "output": "timeout"}
    except OSError as error:
        return {
            "command": command,
            "ok": False,
            "exit_code": 127,
            "output": str(error)[-OUTPUT_LIMIT:],
        }
    return {
        "command": command,
        "ok": result.returncode == 0,
        "exit_code": result.returncode,
        "output": (result.stdout + result.stderr)[-OUTPUT_LIMIT:],
    }


def write_json(path: Path, payload: dict[str, object]) -> None:
    """Write one decision file exclusively."""
    try:
        with path.open("x", encoding="utf-8") as stream:
            json.dump(payload, stream, indent=2, sort_keys=True)
            stream.write("\n")
    except OSError as error:
        raise Refusal(f"cannot write decision: {error}") from error


def run(argv: list[str]) -> int:
    """Evaluate one proposal and emit an integration decision."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proposal", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--gate", action="append", required=True)
    parser.add_argument("--timeout", type=float, default=900.0)
    args = parser.parse_args(argv)
    try:
        if args.timeout <= 0:
            raise Refusal("timeout must be positive")
        if args.output.exists():
            raise Refusal(f"output already exists: {args.output}")
        proposal = load_proposal(args.proposal)
        for label, directory in (
            ("candidate", args.candidate),
            ("baseline", args.baseline),
        ):
            if not directory.is_dir():
                raise Refusal(f"{label} directory does not exist: {directory}")
        proposal["candidate"] = args.candidate
        proposal["baseline"] = args.baseline
        for gate in args.gate:
            if not shlex.split(gate):
                raise Refusal("gate command is empty")
        args.output.mkdir(parents=True, exist_ok=False)
        lane = str(proposal["lane"])
        reasons: list[str] = []
        gates: list[dict[str, object]] = []
        # pragma: no mutate  equivalent: Eq_LtE: every allowed lane other than "contract-probe" sorts after it
        if lane == "contract-probe":
            verdict, reasons = run_benchmark_lane(proposal, args.output, args.timeout)
        elif lane == "direct":
            verdict = "DIRECT"
        else:
            verdict = "BLOCKED"
            reasons = [f"{lane} lane needs a configured adapter and is not enabled"]
        if verdict in ("ACCEPT", "DIRECT"):
            for gate in args.gate:
                gates.append(run_gate(gate, args.timeout))
            failed = [item for item in gates if not item["ok"]]
            if failed:
                reasons.append(f"{len(failed)} gate command(s) failed")
        else:
            reasons.append(f"benchmark verdict is {verdict}")
        integration = "allow" if not reasons and gates else "block"
        decision = {
            "schema": "benchmark-decision/v1",
            "proposal_id": proposal["proposal_id"],
            "lane": lane,
            "benchmark_verdict": verdict,
            "gates": gates,
            "integration": integration,
            "reasons": reasons,
        }
        write_json(args.output / "decision.json", decision)
    except Refusal as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"decision: {integration}")
    # pragma: no mutate  equivalent: Eq_Is, Eq_LtE: integration is one of the two literals "allow" and "block"; only "allow" equals or sorts before "allow"
    return 0 if integration == "allow" else 1


def main() -> int:
    """Run from process arguments."""
    return run(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
