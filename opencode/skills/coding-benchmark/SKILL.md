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

1. **Freeze the proposal and choose the lane.** Record proposal id, class, target artifacts, proposal source
   sessions, lane and acceptance gates in a `benchmark-proposal/v1` JSON document. Route `contract-probe` for
   deterministic script, schema, ordering and CLI changes; `decision-point` for rules, profiles, skills and template
   behavior (requires a configured answer adapter, otherwise the lane is `BLOCKED`); `workspace-replay` for
   filesystem changes; `direct` only for a non-behavioral change with a recorded `direct_reason`. Freeze the
   specification: benchmark id, proposal sessions, case cap, seed, scoring rule and excluded sessions.
2. **Build the case pack for the lane.** `contract-probe` runs `build_probes.py` on the probe configuration into a new
   scratch directory; visible cases carry only the input and hidden oracles stay in `oracles.json`. `decision-point`
   runs `build_cases.py` on a read-only snapshot, excluding every proposal source session. Require the lane's
   manifest, cases and coverage files; a pre-existing output, missing table, zero cases or overlapping proposal
   session exits nonzero and preserves existing files.
3. **Run baseline and candidate.** Run `run_probe_benchmark.py` for `contract-probe` or `run_benchmark.py` for
   `decision-point` with the frozen specification, case pack, both harness directories, a command adapter and a fresh
   output directory. Each case runs in a fresh scratch workspace with a bounded timeout; every timeout, nonzero exit
   or malformed response is recorded as non-ok evidence. The adapter never receives expected answers or oracles.
4. **Score fail-closed.** Run `score_probe_benchmark.py` for `contract-probe` or `score_benchmark.py` for
   `decision-point`. Missing or malformed evidence, overlapping proposal sessions or a non-held-out case yields
   `BLOCKED`; any case that baseline passed and candidate failed yields `REJECT`; improvement over baseline on a
   non-empty held-out case pack with zero regressions yields `ACCEPT`.
5. **Run the proposal gate.** For a `contract-probe` or `direct` proposal, run `proposal_gate.py` with the proposal,
   candidate and baseline directories, a fresh output directory and repeatable `--gate` commands. It runs the
   lane, executes the gate commands, writes `decision.json` and exits 0 only when the verdict is `ACCEPT` or `DIRECT`
   and every gate exits 0; otherwise it exits 1 and records `integration: block`. `decision-point` and
   `workspace-replay` report `BLOCKED` in this gate until a configured adapter exists.
6. **Run at least three disposable agent-session attempts.** Give a fresh copy of the candidate harness to a fresh,
   disposable copy of a held-out benchmark session workspace with the agent. Never run in the source session or modify
   the source snapshot. Run the real agent in the copied session, execute every proposal gate command, and record one
   `benchmark-session-attempt/v1` evidence file per attempt. Each attempt is independent and starts from a new copy.
   Require at least three valid attempts and every gate exiting 0 in all three; fewer than three valid attempts or any
   failed gate blocks integration. A failed attempt is never reused or repaired in place.
7. **Replay only when declared.** For `workspace-replay`, run `workspace_replay.py` with a manifest that lists the
   source root and relative files. Reject absolute paths, `..`, missing entries, symlink escapes and existing output;
   copy only declared files into fresh scratch, run the optional adapter, capture diffs/artifacts and prove cleanup.
8. **Report and hand off.** Complete the benchmark report with commands, digests, per-case evidence, attempt evidence,
   verdict and safety checks. A `REJECT`, `BLOCKED` or `INCONCLUSIVE` verdict, fewer than three valid attempts, any
   attempt gate failure, or `integration: block`, stops promotion; return scope or contract changes to planning.

The script commands, options, defaults, examples and limits are in [the benchmark method](references/benchmark-method.md).

## Gate

- Specification and case pack were frozen before evaluation; case pack has provenance and `held_out` metadata.
- Proposal source sessions are excluded from cases; secret-like values and home paths do not appear in emitted files.
- Every required evidence file exists, every case ran in fresh scratch, and cleanup is verified.
- At least three valid disposable agent-session attempts exist; every gate passed in all three; the source session and snapshot were never modified.
- Verdict is one of `ACCEPT`, `REJECT`, `BLOCKED`, `INCONCLUSIVE` and matches the method's verdict matrix.
- No benchmark case was deleted, skipped or weakened after results were observed.

## Stop and recovery

- Stop on missing specification, invalid snapshot tables, zero cases, existing output, adapter timeout, malformed
  evidence, fewer than three valid agent-session attempts or any attempt gate failure; never overwrite an existing output directory or edit the snapshot.
- Delete only an output directory this run created, after confirming it is under plan scratch; preserve all
  pre-existing files.
- If workspace replay cannot prove path and cleanup safety, mark workspace mode blocked and keep decision-point mode.
- Never store real credentials or unredacted session content in a retained report.

## Outputs

- The frozen benchmark specification, case pack, run evidence and JSON result in scratch or an approved path.
- At least three `benchmark-session-attempt/v1` evidence records for disposable agent-session attempts.
- The completed benchmark report with verdict, per-case outcomes, attempt outcomes, reasons and safety evidence.
- A pass/fail decision for promotion; candidate changes proceed only through the normal planning and installation flow.
