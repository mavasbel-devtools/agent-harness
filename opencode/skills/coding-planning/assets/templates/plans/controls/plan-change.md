# Plan-change control

Plan structure: ordered stages 1..N (max 7), each a complete testable increment of one or more steps. This template adds no stage.

Use whenever approved plan content changes or implementation cannot pass without changing a requirement, scenario, design or gate. Apply the change online in the active session; do not stop or ask the user to switch to `coding-planner`. Pause the dependent step at a safe state and preserve evidence.

## Change request
| Requested change | Affected requirement | Affected scenario | Affected gate | Classification |
|---|---|---|---|---|
| {change} | {requirement} | {scenario} | {gate} | material / editorial |

## Replanning rule
1. Every change to approved plan content, editorial ones included, follows `AGENTS.md` section 3.2 Approval binds one version and is made online in the active session: no profile switch is required. An active `coding-builder` may edit the affected plan and design artifacts for the amendment, then resume the plan's worktree.
2. Pause the dependent step at a safe state and record the change request row. The classification describes the impact; it never waives approval.
3. Update the affected authoritative section and its dependent artifacts. Never append a contradicting decision and never weaken a gate to make it pass.
4. Rebind and verify the digest in the same session, record the user's new approval source (Plannotator decision or explicit user approval in the session record), then resume the failed step with its progress number. A subagent escalates the amendment to its launcher.
5. Main handles the approval and the user questions.

## Digest proof
| Plan path | Digest command | Verification output | Approval source |
|---|---|---|---|
| {absolute plan path} | `shasum -a 256 {plan} > {plan}.sha256`, then `shasum -a 256 -c {plan}.sha256` | exit 0; `{plan}: OK` | {version-bound decision} |

Record changed artifact paths, stale approvals, dependent steps and resumed step/progress number.

## Required diagrams

In a plan, the plan-change steps run inside the stage that owns them; they add no stage of their own and draw no diagram (skill `coding-diagrams` "Plan diagram exception"). Inside a standalone design document, draw a **state** diagram: approved → paused for change → amended online / reviewed → rebound and authorized; a rejected change returns to the last verified version.

Draw each diagram with skill `coding-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Gate
`{change-impact-validator}` → exit `0`, unmapped affected artifacts/steps `0`; digest verification → exit `0` and `OK`; `{approval-check}` → exit `0`, matching authorization present. Missing/stale digest, changed content or rejected approval blocks resume. Rollback is a main-session-authorized restoration of the prior owned plan/artifact version and compatible implementation state, followed by digest, gate and authorization verification; never undo unrelated edits or treat the discarded revision as approved.
