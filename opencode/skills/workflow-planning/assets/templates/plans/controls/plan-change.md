# Plan-change control

Use whenever approved plan content changes or implementation cannot pass without changing a requirement, scenario, design or gate. Pause the dependent step at a safe state and preserve evidence.

## Change request
| Requested change | Affected requirement | Affected scenario | Affected gate | Classification |
|---|---|---|---|---|
| {change} | {requirement} | {scenario} | {gate} | material / editorial |

## Replanning rule
1. Every change to approved plan content, editorial ones included, follows `AGENTS.md` section 3.2 Approval binds one version: it returns to `workflow-planner` for review and a new approval.
2. The classification describes the impact; it never waives approval.
3. Update the affected authoritative section and its dependent artifacts. Never append a contradicting decision.
4. Main handles the approval and the user questions.

## Digest proof
| Plan path | Digest command | Verification output | Approval source |
|---|---|---|---|
| {absolute plan path} | `shasum -a 256 {plan} > {plan}.sha256`, then `shasum -a 256 -c {plan}.sha256` | exit 0; `{plan}: OK` | {version-bound decision} |

Record changed artifact paths, stale approvals, dependent steps and resumed step/progress number.

## Required diagrams

In a plan, this control adds the stage **plan change** to the plan diagram and draws no diagram of its own (skill `workflow-diagrams` "Plan diagram exception"). Inside a standalone design document, draw a **state** diagram: approved → paused for change → reviewed → rebound and authorized; a rejected change returns to the last verified version.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Gate
`{change-impact-validator}` → exit `0`, unmapped affected artifacts/steps `0`; digest verification → exit `0` and `OK`; `{approval-check}` → exit `0`, matching authorization present. Missing/stale digest, changed content or rejected approval blocks resume. Rollback is a main-session-authorized restoration of the prior owned plan/artifact version and compatible implementation state, followed by digest, gate and authorization verification; never undo unrelated edits or treat the discarded revision as approved.
