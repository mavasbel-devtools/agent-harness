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
| Case cap | {integer >= 1} |
| Seed | {integer} |
| Frozen at | {ISO-8601 timestamp} |

### Diagram and storage

Create a **sequence** diagram of snapshot, case-pack freeze, baseline and candidate run, score and verdict when the
benchmark spans awaited calls between these stages; otherwise a **flowchart** of the verdict decision is sufficient.
Draw each diagram with skill `coding-diagrams`. Keep each diagram source `.drawio` beside its `.svg` export, embed the
export once in this document, list it in the Diagrams table, and run the diagram gate in `AGENTS.md` section 8.4 Diagrams.

## Held-out rule

List every proposal source session that must be excluded from the case pack:

| Proposal source session | Reason | Excluded from cases |
|---|---|---|
| {session-id} | {proposal evidence} | yes |

Require at least one excluded proposal session and at least one case; cases from non-excluded sessions carry
`held_out: true`. A case source overlapping a proposal session blocks the verdict.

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

## Machine-readable contract

```json
{
  "benchmark_id": "{stable-id}",
  "proposal_sessions": ["{session-id}"],
  "mode": "decision-point",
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
