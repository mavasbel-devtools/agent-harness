---
name: coding-benchmark
description: >-
  Generate held-out benchmarks dynamically from real OpenCode session snapshots, freeze the benchmark specification,
  run baseline and candidate harness assets, and issue a fail-closed ACCEPT, REJECT, BLOCKED or INCONCLUSIVE verdict.
  Use for harness, skill, template, profile or script changes that need behavioral evidence before release. Not for
  applying a change (use `coding-planning` with the domain skill) or for retrospective proposals alone (use
  `coding-knowledge`).
---

# Dynamic benchmarks for harness changes

Turn real session evidence into a frozen benchmark that decides whether a harness change improves behavior without a
deterministic regression.

## When to use

- A retrospective proposal or candidate change alters rules, profiles, skills, templates or runtime behavior.
- A direct, non-behavioral change qualifies for the Direct lane and needs no benchmark (record the reason).
- Not for editing the OpenCode session database, replacing enterprise evaluation suites or executing uncontrolled
  production workspaces.

## Inputs

- A read-only snapshot produced by `coding-knowledge` `snapshot.py` from the same bounded window as the retrospective.
- The [benchmark method](references/benchmark-method.md), which owns the command contracts, defaults, verdict matrix,
  held-out rule, redaction rule, limits and failure handling.
- The [benchmark specification](assets/templates/designs/documents/quality/benchmark-spec.md) and
  [benchmark report](assets/templates/designs/documents/quality/benchmark-report.md).
- The proposal or candidate artifact with provenance; the baseline harness directory; the candidate harness directory.

## Steps

Follow specification-first, test-first delivery: author the benchmark specification and expected oracles before any
candidate run, draft the refusal and negative cases, freeze the digest of the specification and case pack, and only
then evaluate candidates. Never edit the frozen case pack or delete, skip or weaken a benchmark case after seeing a
result. Never read credential, env_secret or account tables; redact secret-like values and home paths.

1. **Freeze the benchmark contract.** Complete the specification template: benchmark id, proposal source sessions,
   mode (`decision-point` first; `workspace-replay` only when a case manifest is available), case cap, seed, scoring
   rule and the list of proposal sessions that must stay out of cases. Record the specification digest before running.
2. **Build the case pack.** Run `build_cases.py` on a read-only snapshot into a new scratch directory, excluding every
   proposal source session. Require `cases.jsonl`, `manifest.json` and `coverage.json`; a pre-existing output, missing
   table, zero cases or overlapping proposal session exits nonzero and preserves existing files.
3. **Run baseline and candidate.** Run `run_benchmark.py` with the frozen specification, case pack, both harness
   directories, a command adapter and a fresh output directory. Each case runs in a fresh scratch workspace with a
   bounded timeout; every timeout, nonzero exit or malformed response is recorded as non-ok evidence.
4. **Score fail-closed.** Run `score_benchmark.py`. Missing or malformed evidence, overlapping proposal sessions or a
   non-held-out case yields `BLOCKED` or `INCONCLUSIVE`; any case that baseline passed and candidate failed yields
   `REJECT`; improvement over baseline on a non-empty held-out case pack with zero regressions yields `ACCEPT`.
5. **Replay only when declared.** For `workspace-replay`, run `workspace_replay.py` with a manifest that lists the
   source root and relative files. Reject absolute paths, `..`, missing entries, symlink escapes and existing output;
   copy only declared files into fresh scratch, run the optional adapter, capture diffs/artifacts and prove cleanup.
6. **Report and hand off.** Complete the benchmark report with commands, digests, per-case evidence, verdict and
   safety checks. A `REJECT`, `BLOCKED` or `INCONCLUSIVE` verdict stops promotion; return scope or contract changes
   to planning.

The script commands, options, defaults, examples and limits are in [the benchmark method](references/benchmark-method.md).

## Gate

- Specification and case pack were frozen before evaluation; case pack has provenance and `held_out` metadata.
- Proposal source sessions are excluded from cases; secret-like values and home paths do not appear in emitted files.
- Every required evidence file exists, every case ran in fresh scratch, and cleanup is verified.
- Verdict is one of `ACCEPT`, `REJECT`, `BLOCKED`, `INCONCLUSIVE` and matches the method's verdict matrix.
- No benchmark case was deleted, skipped or weakened after results were observed.

## Stop and recovery

- Stop on missing specification, invalid snapshot tables, zero cases, existing output, adapter timeout or malformed
  evidence; never overwrite an existing output directory or edit the snapshot.
- Delete only an output directory this run created, after confirming it is under plan scratch; preserve all
  pre-existing files.
- If workspace replay cannot prove path and cleanup safety, mark workspace mode blocked and keep decision-point mode.
- Never store real credentials or unredacted session content in a retained report.

## Outputs

- The frozen benchmark specification, case pack, run evidence and JSON result in scratch or an approved path.
- The completed benchmark report with verdict, per-case outcomes, reasons and safety evidence.
- A pass/fail decision for promotion; candidate changes proceed only through the normal planning and installation flow.
