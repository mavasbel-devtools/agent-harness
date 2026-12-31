# Benchmark method

Use this reference for exact benchmark commands, options, defaults, limits, verdicts and safety rules. The skill
`coding-benchmark` owns when to apply it; the scripts live under `../scripts/`.

## Prerequisites

- Python 3.10+ standard library; no third-party dependency.
- A read-only snapshot produced by `coding-knowledge` `snapshot.py` in the same bounded window as the retrospective.
- A frozen [benchmark specification](../assets/templates/designs/documents/quality/benchmark-spec.md) with a JSON
  object or fenced `json` block, proposal sessions, mode, case cap and seed.
- Baseline and candidate harness directories; an adapter command for evaluation. The adapter receives the case JSON
  path as its last argument and environment variables `BENCHMARK_CANDIDATE`, `BENCHMARK_BASELINE`,
  `BENCHMARK_CASE_ID` and `BENCHMARK_MODE`, and prints a JSON object with string `answer` on stdout.

## Limits and safety

- Case text is bounded to 2000 characters; evidence captures at most 2000 characters of adapter output.
- Default runner/replay timeout is 30 seconds; non-positive timeout is refused.
- Every output directory or report path must not exist; scripts create exclusively and leave existing files untouched.
- Inputs are read-only; each case runs in a fresh temporary scratch workspace.
- Never read `credential`, `env_secret` or `account` tables. Emitted cases redact secret patterns and home paths.
- Workspace replay accepts only relative file paths under `source_root`; absolute paths, `..`, symlinks, missing
  files and escapes are refused. Cleanup is verified before success.
- Agent-session attempts run only in fresh disposable copies of a held-out session workspace under scratch; the
  source session, snapshot and candidate harness directory stay read-only. At least three independent attempts are
  required and no attempt may reuse another attempt's copy.

## Commands

Run from the repository root; replace `{...}` placeholders with absolute paths.

### 1. Snapshot

```sh
python3 -B opencode/skills/coding-knowledge/scripts/snapshot.py \
  --out {snapshot.db} --source {opencode.db} --days 7
```

### 2. Build cases

```sh
python3 -B opencode/skills/coding-benchmark/scripts/build_cases.py \
  --snapshot {snapshot.db} --output {case-pack} \
  --mode decision-point --max-cases 20 --seed 0 \
  --exclude-session {proposal-session-id}
```

| Option | Default | Meaning |
|---|---|---|
| `--snapshot` | required | Read-only snapshot SQLite path |
| `--output` | required | New case-pack directory; must not exist |
| `--mode` | `decision-point` | `decision-point` or `workspace-replay` |
| `--max-cases` | `20` | Positive case cap |
| `--seed` | `0` | Deterministic shuffle seed |
| `--exclude-session` | none | Repeatable excluded proposal session id; presence sets `held_out: true` |

Outputs: `cases.jsonl`, `manifest.json`, `coverage.json`. Exit 0 prints `cases: N`; refusal prints `error: ...` on
stderr and exits 2.

### 3. Run baseline and candidate

```sh
python3 -B opencode/skills/coding-benchmark/scripts/run_benchmark.py \
  --spec {benchmark-spec.json or .md} --case-pack {case-pack} \
  --candidate {candidate-opencode-dir} --baseline {baseline-opencode-dir} \
  --adapter "{adapter command}" --output {evidence-dir} --timeout 30
```

| Option | Default | Meaning |
|---|---|---|
| `--adapter` | required | Shell-free command prefix split with `shlex.split` |
| `--timeout` | `30.0` | Seconds per case arm |
| `--output` | required | New evidence directory; must not exist |

Outputs: `run.json` and `evidence/{baseline,candidate}/{case-id}.json`. Exit 0 only when every arm is `ok`; incomplete
evidence exits 1; invalid inputs exit 2.

### 4. Score

```sh
python3 -B opencode/skills/coding-benchmark/scripts/score_benchmark.py \
  --spec {benchmark-spec} --evidence {evidence-dir} \
  --output {report.md} --json {report.json}
```

Outputs both report files exclusively. Exit 0 prints `verdict: {VERDICT}`; refusal exits 2.

### 5. Workspace replay

Manifest JSON: `{"source_root": "{absolute-dir}", "files": ["relative/a.txt"], "adapter": "{optional command}"}`.

```sh
python3 -B opencode/skills/coding-benchmark/scripts/workspace_replay.py \
  --manifest {manifest.json} --output {replay-dir} --timeout 30
```

Writes `{replay-dir}/result.json` with copied files, adapter status/output, changed and created files and
`cleanup_verified`. Exit 0 prints a summary; unsafe paths, missing sources, symlinks or existing output exit 2.

### 6. Contract-probe lane

Use `contract-probe` for deterministic script, schema, ordering and CLI contract changes. It separates visible case
inputs from oracle checks: the adapter never receives oracle checks or expected values.

```sh
python3 -B opencode/skills/coding-benchmark/scripts/build_probes.py \
  --config {probe-config.json} --output {probe-pack}

python3 -B opencode/skills/coding-benchmark/scripts/run_probe_benchmark.py \
  --spec {spec.json} --case-pack {probe-pack} \
  --candidate {candidate-opencode-dir} --baseline {baseline-opencode-dir} \
  --adapter "python3 -B opencode/skills/coding-benchmark/adapters/contract_probe.py" \
  --output {evidence-dir} --timeout 30

python3 -B opencode/skills/coding-benchmark/scripts/score_probe_benchmark.py \
  --spec {spec.json} --case-pack {probe-pack} --evidence {evidence-dir} \
  --output {report.md} --json {report.json}
```

The visible case contains `{"schema":"benchmark-case/v2","id":"case-0001","lane":"contract-probe","input":{},"timeout_seconds":30}`.
The adapter materializes declared base64 fixture files in a fresh workspace, replaces `{arm}` in argv with the arm
directory, runs the argv list without a shell, captures `exit_code`, bounded `stdout`/`stderr`, and named read-only
SQLite query rows. Oracle checks are `observation_equals`, `observation_contains_all` and `observation_forbidden`.
The pack writes `manifest.json`, `cases.jsonl` and `oracles.json` exclusively; an existing output exits 2.

### 7. Proposal gate

Use `proposal_gate.py` to run one proposal from its frozen document to an integration decision. The proposal JSON
schema is `benchmark-proposal/v1` and requires `proposal_id`, `class` (`keep`, `improve`, `cut`, `create`), `lane`,
`target_artifacts`, `proposal_sessions`, and for `contract-probe` the `probe_config` and `spec` paths. `direct`
requires a non-empty `direct_reason`.

| Lane | When to use | Gate behaviour |
|---|---|---|
| `contract-probe` | Script, schema, ordering or CLI contract change | Builds the pack, runs baseline and candidate with the built-in adapter, scores, runs gate commands |
| `direct` | Non-behavioral change with a recorded reason | Skips the benchmark, runs gate commands |
| `decision-point` | Rule, profile, skill or template behavior | Returns `BLOCKED` until a configured answer adapter exists |
| `workspace-replay` | Filesystem change with a declared manifest | Returns `BLOCKED` in the gate until a configured adapter exists |

```sh
python3 -B opencode/skills/coding-benchmark/scripts/proposal_gate.py \
  --proposal {proposal.json} --candidate {candidate-opencode-dir} \
  --baseline {baseline-opencode-dir} --output {decision-dir} \
  --gate "{gate command 1}" --gate "{gate command 2}" --timeout 900
```

The gate writes a frozen probe configuration whose `proposal_sessions` come from the proposal, and requires the
proposal, probe configuration and specification to agree on `proposal_sessions` and on `benchmark_id`; a disagreement
is refused. It writes `{decision-dir}/decision.json` with
`schema: benchmark-decision/v1`, `benchmark_verdict`, `gates`, `reasons` and `integration` (`allow` or `block`), and
exits 0 only for `integration: allow`, 1 for `block`, and 2 for refusal. Gate commands are shell-free argument lists
split with `shlex.split`; any non-zero exit, timeout or missing command blocks integration. Existing outputs are
refused, never overwritten.

### 8. Disposable agent-session attempts

After the proposal gate and before promotion, give a fresh copy of the candidate harness to a fresh, disposable copy
of a held-out benchmark session workspace with the agent. A held-out session is any session that is not listed in
`proposal_sessions`. Never run the agent in the source session or modify the source snapshot. For each attempt:

1. Create a new scratch directory, copy the held-out session workspace into it, and copy the candidate harness into
   the disposable session's harness location. Record the source session id and candidate harness digest.
2. Run the real agent in the copied session, then execute every proposal gate command in that copied session's
   workspace without modifying the frozen specification or case pack.
3. Write `attempt-{n}.json` exclusively under `{decision-dir}/attempts/` with schema
   `benchmark-session-attempt/v1`, `attempt` (`1`, `2` or `3`), `session_id`, `harness_digest`, `disposable_copy`
   (the scratch path), `gates` (`command`, `exit_code`, `ok` for each gate), `agent_exit_code` and
   `cleanup_verified`. Delete only the scratch copy this attempt created after recording cleanup evidence.

Run at least three valid attempts. An attempt is valid only when its evidence file is present and well formed, the
agent ran in its own fresh disposable copy, every gate command exited 0, and cleanup is verified. Every gate must
exit 0 in all three attempts; a failed attempt is never reused, repaired in place or dropped from the record.

| Attempt condition | Effect |
|---|---|
| Fewer than three valid attempts | `BLOCKED`; integration `block` |
| Any attempt gate exits nonzero or agent run fails | `REJECT`; integration `block` |
| Three valid attempts, all gates exit 0 in each | Proposal may proceed to integration |

## Verdicts

| Condition | Verdict |
|---|---|
| Missing/malformed case evidence, proposal-session overlap, non-held-out cases | `BLOCKED` |
| Fewer than three valid disposable agent-session attempts | `BLOCKED` |
| Any deterministic regression (baseline pass, candidate fail) | `REJECT` |
| More candidate passes than baseline with non-empty held-out cases and zero regressions | `ACCEPT` |
| Valid evidence with no regression and no improvement | `INCONCLUSIVE` |

## Failure handling

Stop on any nonzero exit, fewer than three valid disposable agent-session attempts, any attempt gate failure or
non-`ACCEPT` verdict when promoting a candidate. Preserve raw evidence, return scope or contract defects to planning,
and delete only outputs created by the run after verifying ownership under scratch.
Never edit a frozen case pack, specification or report evidence to force an accept.
