# Plan-change control

Use whenever approved plan content changes or implementation cannot pass without changing a requirement, scenario, design or gate. Pause the dependent step at a safe state and preserve evidence.

## Change request
| Requested change | Affected requirement | Affected scenario | Affected gate | Classification |
|---|---|---|---|---|
| <change> | <requirement> | <scenario> | <gate> | material / editorial |

## Replanning rule
Every change to approved plan content, including editorial changes, returns to the planner for review, a new sidecar and new approval (AGENTS section 3). Classification describes impact; it does not waive approval. Update the affected authoritative section and dependent artifacts rather than appending contradictory decisions. The main session handles approval and questions.

## Digest proof
| Plan path | Digest command | Verification output | Approval source |
|---|---|---|---|
| <absolute plan path> | `shasum -a 256 {plan} > {plan}.sha256`, then `shasum -a 256 -c {plan}.sha256` | exit 0; `{plan}: OK` | <version-bound decision> |

Keep the digest only in the sidecar, never in plan content. Record changed artifact paths, stale approvals, dependent steps and resumed step/progress number.

## Required diagram
Create a **state** diagram of approved → paused/change → reviewed → rebound/authorized, with rejected change returning to the last verified version. Source/SVG live in `docs/design/`; apply AGENTS section 8.4 naming, max-15/zoom links, embeds, Diagrams table and export/link/box gates.

## Gate
`<change-impact-validator>` → exit `0`, unmapped affected artifacts/steps `0`; digest verification → exit `0` and `OK`; `<approval-check>` → exit `0`, matching authorization present. Missing/stale digest, changed content or rejected approval blocks resume. Rollback is a main-session-authorized restoration of the prior owned plan/artifact version and compatible implementation state, followed by digest, gate and authorization verification; never undo unrelated edits or treat the discarded revision as approved.
