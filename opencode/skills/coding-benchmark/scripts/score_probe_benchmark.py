# ruff: noqa: CPY001, EM101, EM102, TRY003, TRY301, T201, S603, PLR0913, PLR0917, C901, PLR0915, PLR0912, N818, PERF401, E501, D401, B007, RUF100, INP001, PLR0911, S101
# mypy: disable-error-code="misc,var-annotated,arg-type,index"
"""Score contract-probe evidence with deterministic oracle checks."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CHECK_KINDS = (
    "observation_equals",
    "observation_contains_all",
    "observation_forbidden",
)


class Refusal(Exception):
    """The scoring inputs cannot produce a valid report."""


def read_json(path: Path) -> object:
    """Read one JSON document or refuse."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise Refusal(f"cannot read {path}: {error}") from error


def lookup(observations: dict[str, object], path: str) -> object:
    """Resolve a dotted observation path."""
    value: object = observations
    for part in path.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def check_passes(observations: dict[str, object], check: object) -> bool:
    """Evaluate one deterministic oracle check."""
    if not isinstance(check, dict):
        raise Refusal("oracle check must be an object")
    kind = check.get("kind")
    if kind not in CHECK_KINDS:
        raise Refusal(f"unknown oracle check kind: {kind!r}")
    path = check.get("path")
    if not isinstance(path, str) or not path:
        raise Refusal("oracle check lacks path")
    observed = lookup(observations, path)
    if kind == "observation_equals":
        expected = check.get("equals")
        # pragma: no mutate equivalent: Is_Eq: type objects compare equal only when they are the same object
        return type(observed) is type(expected) and observed == expected
    values = check.get("values")
    if (
        not isinstance(values, list)
        or not values
        or not all(isinstance(item, str) for item in values)
    ):
        raise Refusal("oracle check requires non-empty string values")
    # pragma: no mutate equivalent: Eq_LtE: the other CHECK_KINDS values sort after this string and any other kind is refused at line 46
    if kind == "observation_contains_all":
        if isinstance(observed, (str, list)):
            return all(item in observed for item in values)
        return False
    if isinstance(observed, (str, list)):
        return all(item not in observed for item in values)
    return False


def evaluate(
    spec: dict[str, object], evidence_dir: Path, case_pack: Path
) -> tuple[str, list[dict[str, object]], list[str]]:
    """Return verdict, per-case rows and blocking reasons."""
    run = read_json(evidence_dir / "run.json")
    if not isinstance(run, dict) or not isinstance(run.get("cases"), list):
        raise Refusal("run.json must contain a cases list")
    cases = run["cases"]
    if not cases:
        raise Refusal("run.json contains no cases")
    oracles = read_json(case_pack / "oracles.json")
    if not isinstance(oracles, dict):
        raise Refusal("oracles.json must be an object")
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
        source = str(raw.get("source_session", ""))
        if source in proposal_set:
            reasons.append(f"{identifier}: source session overlaps proposal sessions")
        held = bool(raw.get("held_out", False))
        if not held:
            reasons.append(f"{identifier}: case is not held out")
        checks = oracles.get(identifier)
        if not isinstance(checks, list) or not checks:
            reasons.append(f"{identifier}: missing oracle checks")
            checks = []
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
            try:
                item = read_json(path)
            except Refusal:
                reasons.append(f"{identifier}: malformed {arm} evidence")
                row[f"{arm}_passed"] = False
                continue
            if (
                not isinstance(item, dict)
                or item.get("case_id") != identifier
                or item.get("status") != "ok"
                or not isinstance(item.get("observations"), dict)
            ):
                reasons.append(f"{identifier}: malformed {arm} evidence")
                row[f"{arm}_passed"] = False
                continue
            try:
                ok = bool(checks) and all(
                    check_passes(item["observations"], check) for check in checks
                )
            except Refusal as error:
                reasons.append(f"{identifier}: malformed oracle: {error}")
                ok = False
            row[f"{arm}_passed"] = ok
            if ok:
                # pragma: no mutate equivalent: Eq_Is, Eq_LtE: arm is always the literal "baseline" or "candidate"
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
    # pragma: no mutate equivalent: Gt_NotEq: a baseline pass without a candidate pass returns REJECT before this line, so reachable counts satisfy candidate_passes >= baseline_passes
    if candidate_passes > baseline_passes:
        return "ACCEPT", rows, reasons
    return "INCONCLUSIVE", rows, reasons


def report_text(
    verdict: str,
    rows: list[dict[str, object]],
    reasons: list[str],
    spec: dict[str, object],
) -> str:
    """Render the probe benchmark report."""
    lines = [
        "# Probe benchmark report",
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
            f"| {row['id']} | {row['source_session']} | {row['held_out']} | "
            f"{row['baseline_passed']} | {row['candidate_passed']} |"
        )
    lines.extend(["", "## Reasons", ""])
    if reasons:
        lines.extend(f"- {reason}" for reason in reasons)
    else:
        lines.append("- No blocking reasons.")
    return "\n".join(lines) + "\n"


def run(argv: list[str]) -> int:
    """Score probe evidence and write reports exclusively."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--case-pack", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--json", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.output.exists() or args.json.exists():
            raise Refusal("report output already exists")
        if not args.evidence.is_dir():
            raise Refusal("evidence directory does not exist")
        spec = read_json(args.spec)
        if not isinstance(spec, dict):
            raise Refusal("specification must be a JSON object")
        verdict, rows, reasons = evaluate(spec, args.evidence, args.case_pack)
        report = report_text(verdict, rows, reasons, spec)
        payload = {
            "schema": "benchmark-probe-report/v1",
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
    print(f"probe verdict: {verdict}")
    return 0


def main() -> int:
    """Run from process arguments."""
    return run(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
