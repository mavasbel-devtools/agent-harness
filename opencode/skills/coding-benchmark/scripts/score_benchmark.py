# ruff: noqa: CPY001, INP001, EM101, EM102, TRY003, TRY301, T201, S603, S311, PLR0913, PLR0917, C901, PLR0915, PLR0912, N818, PERF401, E501, D401, B007, RUF100
# mypy: disable-error-code="misc"
"""Score benchmark evidence and emit a fail-closed verdict and report."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

FENCED = re.compile(r"```json\s*(\{.*?\})\s*```", re.DOTALL)


class Refusal(Exception):
    """The scoring inputs cannot produce a valid report."""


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


def read_json(path: Path) -> object:
    """Read one JSON file or refuse with a controlled error."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise Refusal(f"cannot read {path}: {error}") from error


def passed(evidence: dict[str, object], expected: str) -> bool:
    """A case passes only with valid evidence and an exact expected answer."""
    return evidence.get("status") == "ok" and evidence.get("answer") == expected


def evaluate(
    spec: dict[str, object], evidence_dir: Path
) -> tuple[str, list[dict[str, object]], list[str]]:
    """Return verdict, per-case rows and blocking reasons."""
    run = read_json(evidence_dir / "run.json")
    if not isinstance(run, dict) or not isinstance(run.get("cases"), list):
        raise Refusal("run.json must contain a cases list")
    cases = run["cases"]
    if not cases:
        raise Refusal("run.json contains no cases")
    proposal = spec.get("proposal_sessions", [])
    if not isinstance(proposal, list):
        raise Refusal("specification proposal_sessions must be a list")
    proposal_set = {str(item) for item in proposal}
    reasons: list[str] = []
    rows: list[dict[str, object]] = []
    baseline_passes = 0
    candidate_passes = 0
    for raw in cases:
        if not isinstance(raw, dict):
            raise Refusal("run.json case entry must be an object")
        identifier = str(raw.get("id", ""))
        expected = raw.get("expected")
        source = str(raw.get("source_session", ""))
        if not isinstance(expected, str):
            raise Refusal(f"run case {identifier} lacks string expected")
        if source in proposal_set:
            reasons.append(f"{identifier}: source session overlaps proposal sessions")
        held = bool(raw.get("held_out", False))
        if not held:
            reasons.append(f"{identifier}: case is not held out")
        row: dict[str, object] = {
            "id": identifier,
            "source_session": source,
            "held_out": held,
        }
        for arm in ("baseline", "candidate"):
            path = evidence_dir / "evidence" / arm / f"{identifier}.json"
            if not path.is_file():
                reasons.append(f"{identifier}: missing {arm} evidence")
                row[f"{arm}_passed"] = False
                continue
            item = read_json(path)
            if not isinstance(item, dict) or item.get("case_id") != identifier:
                reasons.append(f"{identifier}: malformed {arm} evidence")
                row[f"{arm}_passed"] = False
                continue
            if item.get("status") != "ok":
                reasons.append(
                    f"{identifier}: {arm} status {item.get('status', 'unknown')}"
                )
            ok = passed(item, expected)
            row[f"{arm}_passed"] = ok
            if ok:
                # pragma: no mutate  equivalent: ReplaceComparisonOperator_Eq_Is, ReplaceComparisonOperator_Eq_LtE: arm is a literal from ("baseline", "candidate"); "baseline" is the only literal equal to or <= itself
                if arm == "baseline":
                    baseline_passes += 1
                else:
                    candidate_passes += 1
        if row.get("baseline_passed") and not row.get("candidate_passed"):
            reasons.append(f"{identifier}: deterministic regression")
        rows.append(row)
    if reasons:
        regression = any("deterministic regression" in item for item in reasons)
        return ("REJECT" if regression else "BLOCKED"), rows, reasons
    # pragma: no mutate  equivalent: ReplaceComparisonOperator_Gt_NotEq: evaluate returns REJECT when candidate_passes < baseline_passes, so != equals > here
    if candidate_passes > baseline_passes and proposal_set:
        return "ACCEPT", rows, reasons
    return "INCONCLUSIVE", rows, reasons


def report_text(
    verdict: str,
    rows: list[dict[str, object]],
    reasons: list[str],
    spec: dict[str, object],
) -> str:
    """Render the human-readable benchmark report."""
    lines = [
        "# Benchmark report",
        "",
        f"- Benchmark: {spec.get('benchmark_id', '')}",
        f"- Verdict: {verdict}",
        "",
        "## Cases",
        "",
        "| Case | Source session | Held out | Baseline | Candidate |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            "| {id} | {source_session} | {held_out} | {baseline_passed} | {candidate_passed} |".format(
                **row
            )
        )
    lines.extend(["", "## Reasons", ""])
    if reasons:
        lines.extend(f"- {reason}" for reason in reasons)
    else:
        lines.append("- No blocking reasons.")
    return "\n".join(lines) + "\n"


def run(argv: list[str]) -> int:
    """Parse arguments, score and write report files exclusively."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--json", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.output.exists() or args.json.exists():
            raise Refusal("report output already exists")
        if not args.evidence.is_dir():
            raise Refusal(f"evidence directory does not exist: {args.evidence}")
        spec = load_spec(args.spec)
        verdict, rows, reasons = evaluate(spec, args.evidence)
        report = report_text(verdict, rows, reasons, spec)
        payload = {
            "schema": "benchmark-report/v1",
            "benchmark_id": spec.get("benchmark_id", ""),
            "verdict": verdict,
            "baseline_passes": sum(bool(row["baseline_passed"]) for row in rows),
            "candidate_passes": sum(bool(row["candidate_passed"]) for row in rows),
            "cases": rows,
            "reasons": reasons,
        }
        written: list[Path] = []
        try:
            for path, text in (
                (args.output, report),
                (args.json, json.dumps(payload, indent=2, sort_keys=True) + "\n"),
            ):
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("x", encoding="utf-8") as stream:
                    stream.write(text)
                written.append(path)
        except OSError as error:
            for path in written:
                path.unlink()
            raise Refusal(f"cannot write report: {error}") from error
    except Refusal as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"verdict: {verdict}")
    return 0


def main() -> int:
    """Run from the process arguments."""
    return run(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
