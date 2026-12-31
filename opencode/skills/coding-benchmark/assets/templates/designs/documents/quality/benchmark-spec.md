# Benchmark specification

Freeze this specification before creating any candidate or seeing any result. Changing it requires a new review and
new digests. The machine-readable JSON block is the contract consumed by the benchmark scripts.

## Identity and provenance

| Benchmark attribute | Frozen value |
|---|---|
| Benchmark id | {stable-id} |
| Proposal authority | {absolute document path and section} |
| Snapshot digest | {SHA-256 of the read-only snapshot} |
| Mode | {decision-point or workspace-replay} |
| Lane | {contract-probe, decision-point, workspace-replay or direct} |
| Proposal id | {proposal id} |
| Case cap | {integer >= 1} |
| Seed | {integer} |
| Frozen at | {ISO-8601 timestamp} |

### Diagram and storage

Create a **sequence** diagram of snapshot, case-pack freeze, baseline and candidate run, score and verdict when the
benchmark spans awaited calls between these stages; otherwise a **flowchart** of the verdict decision is sufficient.
Draw each diagram with skill `coding-diagrams`. Keep each diagram source `.drawio` beside its `.svg` export, embed the
export once in this document, list it in the Diagrams table, and run the diagram gate in `AGENTS.md` section 8.4 Diagrams.

## Proposal and lane contract

Record the proposal authority in a `benchmark-proposal/v1` JSON document before building cases. The proposal fields
are `proposal_id`, `class` (`keep`, `improve`, `cut` or `create`), `lane`, `target_artifacts`, `proposal_sessions`,
`probe_config` and `spec` for `contract-probe`, `direct_reason` for `direct`, and the acceptance gate commands.

| Lane | Use when | Required case contract |
|---|---|---|
| `contract-probe` | Deterministic script, schema, ordering or CLI contract | Probe configuration and hidden oracle checks |
| `decision-point` | Rule, profile, skill or template behavior | Configured answer adapter; otherwise `BLOCKED` |
| `workspace-replay` | Filesystem change with a declared file manifest | Manifest and optional adapter |
| `direct` | Non-behavioral change | Recorded `direct_reason`; no case pack |

`proposal_gate.py` requires the proposal, probe configuration and specification to agree on `proposal_sessions` and
`benchmark_id`. The proposal gate treats `decision-point` and `workspace-replay` as `BLOCKED` until a configured
adapter exists.

## Contract-probe pack

A `contract-probe` configuration uses schema `benchmark-probe-config/v1` and lists cases with `id`, `source_session`,
`input` (`files_b64` and `command`) and `oracle` (`checks`). The builder writes `manifest.json`, `cases.jsonl` and
`oracles.json`. Each visible case carries only `schema` (`benchmark-case/v2`), `id`, `lane` (`contract-probe`), `input`
and `timeout_seconds`; expected answers and `observation_equals`, `observation_contains_all` and
`observation_forbidden` checks stay in `oracles.json` and are never sent to the adapter. The adapter receives the
visible case only, materializes the declared files in a fresh workspace and returns `exit_code`, `stdout`, `stderr`
and declared SQLite query rows.

## Held-out rule

List every proposal source session that must be excluded from the case pack:

| Proposal source session | Reason | Excluded from cases |
|---|---|---|
| {session-id} | {proposal evidence} | yes |

Require at least one excluded proposal session and at least one case; cases from non-excluded sessions carry
`held_out: true`. A case source overlapping a proposal session blocks the verdict.

## Disposable agent-session attempts

| Attempt rule | Frozen value |
|---|---|
| Held-out session source | {session-id not in `proposal_sessions`} |
| Disposable copies | At least `3` fresh independent copies under scratch |
| Harness copy | Fresh copy of the candidate harness per attempt |
| Gate commands | {same proposal gate commands per attempt} |
| Pass rule | Every gate exits `0` in all `3` valid attempts |
| Isolation rule | Source session, snapshot and candidate directory stay read-only |

Each attempt records `benchmark-session-attempt/v1` evidence with attempt number, session id, harness digest,
disposable copy path, gate exit codes, agent exit code and cleanup verification. Fewer than three valid attempts
yields `BLOCKED`; any failed attempt gate blocks integration.

## Expected oracle and scoring

| Field | Rule |
|---|---|
| Expected answer | {exact expected outcome or rubric authority} |
| Pass rule | {exact-match or approved independent oracle} |
| Improvement rule | candidate passes more held-out cases than baseline with zero regressions |
| Regression rule | any case baseline passed that candidate failed yields `REJECT` |

## Verdict matrix

| Evidence state | Verdict |
|---|---|
| Missing or malformed evidence, overlap, non-held-out cases | `BLOCKED` |
| Deterministic regression | `REJECT` |
| Clean improvement with held-out cases | `ACCEPT` |
| No regression and no improvement | `INCONCLUSIVE` |
| `direct` lane with recorded `direct_reason` and all gates exit 0 | `DIRECT`; integration `allow` |
| Any other proposal-gate verdict or any gate command exits nonzero | integration `block` |

## Machine-readable contract

```json
{
  "benchmark_id": "{stable-id}",
  "proposal_sessions": ["{session-id}"],
  "mode": "decision-point",
  "session_attempts": 3,
  "case_cap": 20,
  "seed": 0
}
```

## Freeze gate

| Check | Command | Expected result |
|---|---|---|
| Digest recorded | `shasum -a 256 {spec path}` | exit 0; SHA-256 printed before any run |
| Case pack provenance | {case-pack check command} | exit 0; proposal sessions absent; `held_out` true |
| Redaction | {secret and home-path scan command} | exit 0; matches 0 |
| Proposal gate contract | {proposal and probe path digest command} | exit 0; proposal, probe configuration and specification agree on `proposal_sessions` and `benchmark_id` |
