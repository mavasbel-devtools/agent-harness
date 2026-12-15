# Rollout and rollback control

Use when a change reaches an environment, audience or traffic stage. Require verified artifacts, authorized stage owner, monitoring access, compatible data state and a known recovery point before promotion.

## Stages
| Stage | Audience/traffic | Health signal | Proceed rule | Rollback trigger |
|---|---|---|---|---|
| {stage} | {scope} | {metric} | {threshold} | {threshold} |

## Rollback procedure
State authority, exact reversible action, data-compatibility limit, customer communication, and post-rollback verification.

## Failure rehearsal
| Stimulus | Expected safe state | Detection command | Recovery command/owner | Restoration proof |
|---|---|---|---|---|
| {bad health, missing telemetry, partial deployment or incompatible data} | {held/reverted stage} | {command/output} | {authorized action} | {command/output} |

Record backup/restore evidence and the last reversible point. Irreversible state requires an approved forward-recovery procedure or demonstrated restoration, not a fictitious rollback. Main session owns stage gates and irreversible actions; isolate rehearsal fixtures and caches under scratch.

## Required diagrams

In a plan, this control adds one stage per rollout stage to the plan diagram and draws no diagram of its own (skill `workflow-diagrams` "Plan diagram exception"). Inside a standalone design document, draw a **state** diagram of the staged rollout with measured hold, proceed, rollback and forward-recovery transitions.

Draw each diagram with skill `workflow-diagrams`. Files, links, embeds, the Diagrams table and the gate follow `AGENTS.md` section 8.4 Diagrams.

## Gate
For each stage complete `{health-command}` → exit `0`, exact metrics within the stage's numeric thresholds for its recorded observation window; `{artifact-check}` → exit `0`, exact expected version/digest; `{recovery-drill}` → exit `0`, required state/data restored and post-recovery health within thresholds. Missing telemetry or failure holds the stage. Record green/total and promotion/rollback decision; no stage advances without evidence.
